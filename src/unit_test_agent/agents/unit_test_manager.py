"""Unit Test Manager agent that orchestrates unit test generation."""

import os
from textwrap import dedent

from openai import AsyncOpenAI
from agents import (Agent, Runner, trace, gen_trace_id, handoff,
                    RunContextWrapper, OpenAIChatCompletionsModel, ModelSettings)

from agents.handoffs import HandoffInputData
from agents.extensions import handoff_filters
from typing import Any
from .prompts import (
    MANAGER_AGENT_SYSTEM_PROMPT,
    IMPORT_PATH_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_ANALYZER_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_CODE_REVIEWER_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_RUNNER_AGENT_SYSTEM_PROMPT
)
from .models import (FileImportList,
                     UnitTestResult,
                     UnitTestRunnerReport,
                     UnitTestGenerationResults,
                     UnitTestAnalysisReport,
                     UnitTestCodeReviewerReport)
from .tools import (build_project_structure_tree,
                    read_file_content,
                    write_file_content,
                    run_unit_test,
                    is_code_review_allowed,
                    is_test_run_allowed,
                    get_code_review_status,
                    get_test_run_status)
from .tokenizer import Tokenizer
from ..logger import get_logger
from ..utils import set_openai_api_key_if_needed

DEFAULT_MAX_TURNS = 15


class UnitTestManager:
    """Manager agent that orchestrates unit test generation using specialized agents as tools."""

    def __init__(self):
        """Initialize the manager with specialized agents and tools."""
        self.logger = get_logger(__name__)
        self.handoff_message_data = dict[str, Any]()
        self.tokenizer = Tokenizer()
        
        # Set OPENAI_API_KEY if any configuration uses OpenAI provider
        set_openai_api_key_if_needed()

        # Get Unit Test Generator configuration
        unit_test_provider = os.getenv("UNIT_TEST_GENERATOR_PROVIDER")
        unit_test_model = os.getenv("UNIT_TEST_GENERATOR_MODEL")
        unit_test_api_key = os.getenv("UNIT_TEST_GENERATOR_API_KEY")
        unit_test_base_url = os.getenv("UNIT_TEST_GENERATOR_BASE_URL")
        self.model_unit_test = self._get_model(
            provider=unit_test_provider,
            model=unit_test_model,
            api_key=unit_test_api_key,
            base_url=unit_test_base_url
        )
        
        # Get Code Reviewer configuration
        code_review_provider = os.getenv("CODE_REVIEWER_PROVIDER")
        code_review_model = os.getenv("CODE_REVIEWER_MODEL")
        code_review_api_key = os.getenv("CODE_REVIEWER_API_KEY")
        code_review_base_url = os.getenv("CODE_REVIEWER_BASE_URL")
        self.model_code_review = self._get_model(
            provider=code_review_provider,
            model=code_review_model,
            api_key=code_review_api_key,
            base_url=code_review_base_url
        )
        
        # Get Supporting Agents configuration (optional - fallback to unit test generator if not set)
        supporting_agents_provider = os.getenv("SUPPORTING_AGENTS_PROVIDER")
        if supporting_agents_provider:
            supporting_agents_model = os.getenv("SUPPORTING_AGENTS_MODEL")
            supporting_agents_api_key = os.getenv("SUPPORTING_AGENTS_API_KEY")
            supporting_agents_base_url = os.getenv("SUPPORTING_AGENTS_BASE_URL")
            self.model_supporting = self._get_model(
                provider=supporting_agents_provider,
                model=supporting_agents_model,
                api_key=supporting_agents_api_key,
                base_url=supporting_agents_base_url
            )
        else:
            # Fallback to unit test generator configuration
            self.model_supporting = self.model_unit_test
        self.logger.info(f"[Unit Test Manager] Unit Test Agent Module: '{self.model_unit_test}', "\
                         f"Code Reviewer Module: '{self.model_code_review}', "\
                         f"Supporting Agents Module: '{self.model_supporting}'")

        # Configure model settings to disable parallel tool calls
        model_settings = ModelSettings(
            # Set this parameter to False to ensure serial tool execution
            parallel_tool_calls=False
        )

        # 1. Create import path agent and convert to tool
        import_path_agent = Agent(
            name="Import Path Resolver",
            instructions=IMPORT_PATH_AGENT_SYSTEM_PROMPT,
            model=self.model_supporting,
            output_type=FileImportList,
            tools=[build_project_structure_tree],
            hooks=self.tokenizer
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
            model=self.model_supporting,
            tools=[is_test_run_allowed, get_test_run_status, run_unit_test],
            output_type=UnitTestRunnerReport,
            model_settings=model_settings,
            hooks=self.tokenizer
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
            tools=[is_code_review_allowed, get_code_review_status],
            output_type=UnitTestCodeReviewerReport,
            model_settings=model_settings,
            hooks=self.tokenizer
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
            output_type=UnitTestResult,
            model_settings=model_settings,
            hooks=self.tokenizer
        )

        unit_test_tool = \
            unit_test_agent.as_tool(
                tool_name="Unit_Test_Generator", \
                tool_description="Generates unit tests for a given Python file\
                     and in case failures are detected in the generated unit tests run results,\
                     then FIXES the failed generated unit tests")

        # 5. Create unit test analyzer agent and Use as handoff agent
        unit_test_analyzer_agent = Agent(
            name="Unit Test Analyzer",
            instructions=UNIT_TEST_ANALYZER_AGENT_SYSTEM_PROMPT,
            model=self.model_supporting,
            tools=[write_file_content],
            handoff_description="After the unit test generation process is complete for all the python files,\
                 the Unit Test Analyzer analyzes the unit test results for ALL the python files and save the unit test files\
                 to the output directory if unit test files were generated successfully",
            output_type=UnitTestAnalysisReport,
            model_settings=model_settings,
            hooks=self.tokenizer
        )

        # 6. Create unit test manager agent with agent tools and handoff agent
        self._manager_agent = Agent(
            name="Unit Test Manager",
            instructions=MANAGER_AGENT_SYSTEM_PROMPT,
            model=self.model_supporting,
            tools=[read_file_content, import_path_tool, unit_test_tool],
            handoffs=[handoff(agent=unit_test_analyzer_agent,\
                              input_type=UnitTestGenerationResults,\
                              on_handoff=self._on_handoff,\
                              input_filter=self._handoff_input_filter,\
                              tool_name_override="Unit_Test_Analyzer",\
                              tool_description_override="Analyzes the unit test generation results\
                                for ALL the python files and save the unit test files to the output directory\
                                    if unit test files were generated successfully")],
            hooks=self.tokenizer
        )

   
    async def _on_handoff(self, ctx: RunContextWrapper[None], input_data: UnitTestGenerationResults):
        
        self.logger.debug(f"[Unit Test Manager] _on_handoff Hook method called...")

        self.logger.debug(f"[Unit Test Manager] _on_handoff Hook method 'unit_test_generation_results' is: "\
                f"\n{input_data.unit_test_generation_results}")

        self.logger.debug(f"[Unit Test Manager] _on_handoff Hook method 'output_directory' is: "\
                f"\n{input_data.output_directory}")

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
        self.logger.debug(f"[Unit Test Manager] After remove_all_tools from the HandoffInputData handoff_message_data: {handoff_message_data}")
        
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

        self.logger.debug(f"[Unit Test Manager] new history to send to the hanoff Analyzer agent:\n\n {history}")
       

        return HandoffInputData(
            input_history=history,
            pre_handoff_items=tuple(handoff_message_data.pre_handoff_items),
            new_items=tuple(handoff_message_data.new_items),
        )


    def _get_model(self, provider: str, model: str, api_key: str, base_url: str | None) -> str | OpenAIChatCompletionsModel:
        """Get the corresponding model from the provider.
        
        Args:
            provider: Provider name (e.g., "openai")
            model: Model identifier
            api_key: API key for the provider
            base_url: Base URL (required for non-OpenAI providers only)
        
        Returns:
            Model string for OpenAI, or OpenAIChatCompletionsModel for other providers
        """        
        provider_lower = provider.lower()
        
        # OpenAI uses the model string directly
        # OPENAI_API_KEY should already be set by set_openai_api_key_if_needed() during initialization
        if provider_lower == "openai":
            return model

        # Other providers need base_url and api_key        
        client = AsyncOpenAI(base_url=base_url, api_key=api_key)
        return OpenAIChatCompletionsModel(model=model, openai_client=client)

    async def run(self, prompt: str, trace_name: str) -> tuple[Any, dict]:
        """
        Execute the manager agent with the given prompt.
        
        Args:
            prompt: The user prompt to send to the manager agent
            trace_name: Name for the trace
        
        Returns:
            Tuple of (result, usage_info) where:
            - result: The result from the agent execution
            - usage_info: Dictionary containing token usage information
        """
        trace_id = gen_trace_id()
        self.logger.info(f'[Unit Test Manager] trace: https://platform.openai.com/logs/trace?trace_id={trace_id}')

        with trace(trace_name, trace_id=trace_id):
            max_turns = int(os.getenv("MAX_TURNS", DEFAULT_MAX_TURNS))

            # Reset the tokenizer for this run
            self.tokenizer.usage_reset()
            self.logger.debug(f'[Unit Test Manager] Starting Runner.run with trace_name={trace_name}, max_turns={max_turns}')
            result = await Runner.run(self._manager_agent, prompt, max_turns=max_turns)
            self.logger.debug(f'[Unit Test Manager] Completed Runner.run')

            # Log detailed per-request usage for visibility into every LLM call
            self.tokenizer.log_tokens_per_request_usage()
            aggregated_token_usage_info = self.tokenizer.get_aggregated_token_usage_info()

            return result.final_output, aggregated_token_usage_info

