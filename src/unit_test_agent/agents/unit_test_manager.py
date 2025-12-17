"""Unit Test Manager agent that orchestrates unit test generation."""

from textwrap import dedent
import os

from openai import AsyncOpenAI
from agents import Agent, Runner, trace, gen_trace_id, handoff, RunContextWrapper, OpenAIChatCompletionsModel
from agents.handoffs import HandoffInputData
from agents.extensions import handoff_filters
from typing import Any
from .prompts import (
    MANAGER_AGENT_SYSTEM_PROMPT,
    IMPORT_PATH_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_AGENT_SYSTEM_PROMPT,
    FILE_SYSTEM_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_ANALYZER_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_CODE_REVIEWER_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_RUNNER_AGENT_SYSTEM_PROMPT
)
from .models import (FileImportList,
                     UnitTestResult,
                     FileSystemResult,
                     UnitTestRunnerReport,
                     UnitTestGenerationResults,
                     UnitTestAnalysisReport,
                     UnitTestCodeReviewerReport)
from .tools import (build_project_structure_tree, 
                    is_directory_exists,
                    create_directory,
                    read_file_content,
                    write_file_content,
                    run_unit_test,
                    create_docker_image,
                    remove_docker_image,
                    is_test_run_max_attempts_reached,
                    is_code_review_max_attempts_reached)
from ..logger import get_logger


class UnitTestManager:
    """Manager agent that orchestrates unit test generation using specialized agents as tools."""

    def __init__(self):
        """Initialize the manager with specialized agents and tools."""
        self.logger = get_logger(__name__)
        self.handoff_message_data = dict[str, Any]()
        self.model_unit_test = self._get_model(os.getenv("UNIT_TEST_PROVIDER"))
        self.model_code_review = self._get_model(os.getenv("CODE_REVIEW_PROVIDER"))


        # 1. Create import path agent and convert to tool
        import_path_agent = Agent(
            name="Import Path Resolver",
            instructions=IMPORT_PATH_AGENT_SYSTEM_PROMPT,
            model=self.model_unit_test,
            output_type=FileImportList,
            tools=[build_project_structure_tree]
        )
        import_path_tool = \
            import_path_agent.as_tool(\
                tool_name="Import_Path_Resolver", \
                tool_description="Get ALL the python files to generate unit tests for and For Each python file path determine\
                     the import path to use in the corresponding unit test file")
        
        
        # 2. Create unit test runner agent and convert to tool
        unit_test_runner_agent = Agent(
            name="Unit Test Runner",
            instructions=UNIT_TEST_RUNNER_AGENT_SYSTEM_PROMPT,
            model=self.model_unit_test,
            tools=[is_test_run_max_attempts_reached, run_unit_test],
            output_type=UnitTestRunnerReport
        )
        unit_test_runner_tool = \
            unit_test_runner_agent.as_tool(
                tool_name="Unit_Test_Runner", \
                tool_description="Runs a given Python unit test file and returns the results")

        # 3. Create unit test code reviewer agent and convert to tool
        unit_test_code_reviewer_agent = Agent(
            name="Unit Test Code Reviewer",
            instructions=UNIT_TEST_CODE_REVIEWER_AGENT_SYSTEM_PROMPT,
            model=self.model_code_review,
            tools=[is_code_review_max_attempts_reached],
            output_type=UnitTestCodeReviewerReport
        )

        unit_test_code_reviewer_tool = \
            unit_test_code_reviewer_agent.as_tool(
                tool_name="Unit_Test_Code_Reviewer", \
                tool_description="Reviews the code of a given Python unit test file and returns the results")

        # 4. Create unit test generator agent and convert to tool
        unit_test_agent = Agent(
            name="Unit Test Generator",
            instructions=UNIT_TEST_AGENT_SYSTEM_PROMPT,
            model=self.model_unit_test,
            tools=[unit_test_code_reviewer_tool, unit_test_runner_tool],
            output_type=UnitTestResult
        )

        unit_test_tool = \
            unit_test_agent.as_tool(
                tool_name="Unit_Test_Generator", \
                tool_description="Generates unit tests for a given Python file\
                     and in case failures are detected in the generated unit tests run results,\
                     then FIXES the failed generated unit tests")

        # 5. Create file system manager agent and convert to tool
        file_system_agent = Agent(
            name="File System Manager",
            instructions=FILE_SYSTEM_AGENT_SYSTEM_PROMPT,
            model=self.model_unit_test,
            output_type=FileSystemResult,
            tools=[is_directory_exists,\
                    create_directory,\
                    write_file_content]
        )

        file_system_tool = \
            file_system_agent.as_tool(\
                tool_name="File_System_Manager", \
                tool_description="Manages the Output Directory (where test files will be created)")

        # 6. Create unit test analyzer agent and Use as handoff agent
        unit_test_analyzer_agent = Agent(
            name="Unit Test Analyzer",
            instructions=UNIT_TEST_ANALYZER_AGENT_SYSTEM_PROMPT,
            model=self.model_unit_test,
            tools=[file_system_tool],
            handoff_description="After the unit test generation process is complete for all the python files,\
                 the Unit Test Analyzer analyzes the unit test results for ALL the python files and save the unit test files\
                 to the output directory if unit test files were generated successfully",
            output_type=UnitTestAnalysisReport
        )

        
        # 7. Create unit test manager agent with agent tools and handoff agent
        self._manager_agent = Agent(
            name="Unit Test Manager",
            instructions=MANAGER_AGENT_SYSTEM_PROMPT,
            model=self.model_unit_test,
            tools=[create_docker_image, read_file_content, remove_docker_image, import_path_tool, unit_test_tool],
            handoffs=[handoff(agent=unit_test_analyzer_agent,\
                              input_type=UnitTestGenerationResults,\
                              on_handoff=self._on_handoff,\
                              input_filter=self._handoff_input_filter,\
                              tool_name_override="Unit_Test_Analyzer",\
                              tool_description_override="Analyzes the unit test generation results\
                                for ALL the python files and save the unit test files to the output directory\
                                    if unit test files were generated successfully")]
        )

   
    async def _on_handoff(self, ctx: RunContextWrapper[None], input_data: UnitTestGenerationResults):
        
        self.logger.info(f"_on_handoff Hook method called...")

        self.logger.info(f"_on_handoff Hook method 'unit_test_generation_results' is:\
                \n{input_data.unit_test_generation_results}")

        self.logger.info(f"_on_handoff Hook method 'output_directory' is:\
                \n{input_data.output_directory}")

        self.handoff_message_data["unit_test_generation_results"] = [item.model_dump_json(indent=2)\
             for item in input_data.unit_test_generation_results]
        self.handoff_message_data["output_directory"] = input_data.output_directory


 
    def _handoff_input_filter(self, handoff_message_data: HandoffInputData) -> HandoffInputData:
        """
            Example from openai agents python github repository - (I commented for now the GPT-5 check)
            https://github.com/openai/openai-agents-python/blob/main/examples/handoffs/message_filter.py

            How the agents SDK works:
            - handoff function -> The "input_type" argument of the handoff function -> input_type=UnitTestGenerationResults -> 
              Forces the Manager Agent to generate a Schema strictly adhering to the UnitTestGenerationResults schema 
              when calling the Analyzer tool (eventually handoff is a tool call the manager is doing to the Analyzer agent, 
              this tool call will be in the tool_call history of the Manager agent,
              BUT we need to somehow extract it to actually send this schema to the Analyzer agent in the "user prompt")
            - _on_handoff(..., input_data: ...) --> this is a Hook method (Validation & Extraction) -> 
              Called first. 
              The SDK validates the Manager's input_data against the UnitTestGenerationResults schema, 
              and then calls this hook. 
              We use this hook to extract the structured UnitTestGenerationResults data and store it 
              as instance attributes (self.handoff_message_data).
            - _handoff_input_filter(...) -> LLM History Filter (Injection) -> 
              Called second. 
              This method manipulates the message history that the Analyzer Agent will see.
              We bypass the need to parse the raw tool_call history by retrieving the clean,
              instance-stored data from self.handoff_message_data and injecting it directly 
              into the Analyzer Agent's user message prompt.
        """
        # ToDo - check this, Commented for now the GPT-5 check
        
        # from agents.extensions import is_gpt_5_default
        # if is_gpt_5_default():
        #     print("gpt-5 is enabled, so we're not filtering the input history")
        #     # when using gpt-5, removing some of the items could break things, so we do this filtering only for other models
        #     return HandoffInputData(
        #         input_history=handoff_message_data.input_history,
        #         pre_handoff_items=tuple(handoff_message_data.pre_handoff_items),
        #         new_items=tuple(handoff_message_data.new_items),
        #     )

        # First, we'll remove any tool-related messages from the message history
        handoff_message_data = handoff_filters.remove_all_tools(handoff_message_data)
        self.logger.debug(f"After remove_all_tools from the HandoffInputData handoff_message_data: {handoff_message_data}")
        
        new_instructions = dedent(f"""
        Analyze the unit tests generation results for ALL the python files 
        and create a unit test analysis report which contains the unit test analysis results 
        for ALL the python files.

        ## Unit Test Generation Results:
        ```json
        {self.handoff_message_data['unit_test_generation_results']}
        ```

        ## Output Directory:
        ```text
        {self.handoff_message_data['output_directory']}
        ```
        """)

        # Replace the entire history with this single new user message
        history = [
            {"role": "user", "content": new_instructions}
        ]

        self.logger.info(f"new history to send to the hanoff Analyzer agent:\n\n {history}")
       
       

        return HandoffInputData(
            input_history=history,
            pre_handoff_items=tuple(handoff_message_data.pre_handoff_items),
            new_items=tuple(handoff_message_data.new_items),
        )


    def _get_model(self, provider_name: str) -> str | OpenAIChatCompletionsModel:
        """Get the corresponding model from the provider."""

        provider_upper = provider_name.upper()
        model = os.getenv(f"{provider_upper}_MODEL")

        # OpenAI uses the model string directly
        if provider_name.lower() == "openai":
            return model

        # Other providers need base_url and api_key
        base_url = os.getenv(f"{provider_upper}_BASE_URL")
        api_key = os.getenv(f"{provider_upper}_API_KEY")

        client = AsyncOpenAI(base_url=base_url, api_key=api_key)
        return OpenAIChatCompletionsModel(model=model, openai_client=client)


    async def run(self, prompt: str, trace_name: str) -> Any:
        """
        Execute the manager agent with the given prompt.
        
        Args:
            prompt: The user prompt to send to the manager agent
            trace_name: Name for the trace
        
        Returns:
            The result from the agent execution
        """
        trace_id = gen_trace_id()
        self.logger.info(f'[Unit Test Manager] trace: https://platform.openai.com/logs/trace?trace_id={trace_id}')

        with trace(trace_name, trace_id=trace_id):
            self.logger.debug(f'[Unit Test Manager] Starting Runner.run with trace_name={trace_name}')
            result = await Runner.run(self._manager_agent, prompt, max_turns=11)
            self.logger.debug(f'[Unit Test Manager] Completed Runner.run')
            return result.final_output

