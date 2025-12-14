"""Unit Test Manager agent that orchestrates unit test generation."""

from agents import Agent, Runner, trace, gen_trace_id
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
                    create_docker_image,              # TODO: Remove docker image in the teardown phase
                    is_test_run_max_attempts_reached,
                    is_code_review_max_attempts_reached)
from ..logger import get_logger


class UnitTestManager:
    """Manager agent that orchestrates unit test generation using specialized agents as tools."""
    
    def __init__(self):
        """Initialize the manager with specialized agents and tools."""
        self.logger = get_logger(__name__)
        

        # 1. Create import path agent and convert to tool
        import_path_agent = Agent(
            name="Import Path Resolver",
            instructions=IMPORT_PATH_AGENT_SYSTEM_PROMPT,
            model="gpt-4o-mini",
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
            model="gpt-4o-mini",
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
            model="gpt-4o-mini",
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
            model="gpt-4o-mini",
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
            model="gpt-4o-mini",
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
            model="gpt-4o-mini",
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
            model="gpt-4o-mini",
            tools=[create_docker_image, read_file_content, import_path_tool, unit_test_tool],
            handoffs=[unit_test_analyzer_agent],
            output_type=UnitTestGenerationResults

        )
    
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
            result = await Runner.run(self._manager_agent, prompt, max_turns=10)
            self.logger.debug(f'[Unit Test Manager] Completed Runner.run')
            return result.final_output

