"""Unit Test Manager agent that orchestrates unit test generation."""

from agents import Agent, Runner, trace, gen_trace_id
from typing import Any
from .prompts import (
    MANAGER_AGENT_SYSTEM_PROMPT,
    IMPORT_PATH_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_AGENT_SYSTEM_PROMPT,
    FILE_SYSTEM_AGENT_SYSTEM_PROMPT,
    DOCKER_CONTAINER_MANAGER_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_RUNNER_AGENT_SYSTEM_PROMPT
)
from .models import FileImportList, UnitTestResult, FileSystemResult, DockerContainerResult, UnitTestRunnerReport
from .tools import (build_project_structure_tree, 
                    is_directory_exists,
                    create_directory,
                    is_file_in_directory,
                    read_file_content,
                    write_file_content,
                    run_docker_container,
                    remove_docker_container,
                    run_unit_test)
from ..logger import get_logger


class UnitTestManager:
    """Manager agent that orchestrates unit test generation using specialized agents as tools."""
    
    def __init__(self):
        """Initialize the manager with specialized agents and tools."""
        self.logger = get_logger(__name__)
        
        # 1. Create unit test agent and convert to tool
        unit_test_agent = Agent(
            name="Unit Test Generator",
            instructions=UNIT_TEST_AGENT_SYSTEM_PROMPT,
            model="gpt-4o-mini",
            tools=[read_file_content],
            output_type=UnitTestResult
        )
        unit_test_tool = \
            unit_test_agent.as_tool(
                tool_name="Unit_Test_Generator", \
                tool_description="Generates unit tests for a given Python file\
                     and in case failures are detected in the generated unit tests run results,\
                     then FIXES the failed generated unit tests")
        
        # 2. Create import path agent and convert to tool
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
        
        # 3. Create file system agent and convert to tool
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

        # 4. Create docker container manager agent and convert to tool
        docker_container_agent = Agent(
            name="Docker Container Manager",
            instructions=DOCKER_CONTAINER_MANAGER_AGENT_SYSTEM_PROMPT,
            model="gpt-4o-mini",
            tools=[run_docker_container,\
                remove_docker_container],
            output_type=DockerContainerResult
        )
        docker_container_tool = \
            docker_container_agent.as_tool(
                tool_name="Docker_Container_Manager", \
                tool_description="Manages the docker container used to run the generated unit tests")

        # 5. Create unit test agent and convert to tool
        unit_test_runner_agent = Agent(
            name="Unit Test Runner",
            instructions=UNIT_TEST_RUNNER_AGENT_SYSTEM_PROMPT,
            model="gpt-4o-mini",
            tools=[read_file_content, run_unit_test],
            output_type=UnitTestRunnerReport
        )
        unit_test_runner_tool = \
            unit_test_runner_agent.as_tool(
                tool_name="Unit_Test_Runner", \
                tool_description="Runs a given Python unit test file and returns the results")
        
        # 6. Create manager agent with agent tools
        self._manager_agent = Agent(
            name="Unit Test Manager",
            instructions=MANAGER_AGENT_SYSTEM_PROMPT,
            model="gpt-4o-mini",
            tools=[unit_test_tool, import_path_tool, docker_container_tool, file_system_tool, unit_test_runner_tool]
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
            result = await Runner.run(self._manager_agent, prompt, max_turns=3)
            self.logger.debug(f'[Unit Test Manager] Completed Runner.run')
            return result.final_output

