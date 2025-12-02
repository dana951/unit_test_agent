"""Unit Test Manager agent that orchestrates unit test generation."""

from agents import Agent, Runner, trace, gen_trace_id
from typing import Any
from .prompts import (
    MANAGER_AGENT_SYSTEM_PROMPT,
    IMPORT_PATH_AGENT_SYSTEM_PROMPT,
    UNIT_TEST_AGENT_SYSTEM_PROMPT
)
from .models import FileImportList
from .tools import build_project_structure_text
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
            model="gpt-4o-mini"
        )
        unit_test_tool = unit_test_agent.as_tool()
        
        # 2. Create import path agent with build_project_structure_text as its tool
        import_path_agent = Agent(
            name="Import Path Resolver",
            instructions=IMPORT_PATH_AGENT_SYSTEM_PROMPT,
            model="gpt-4o-mini",
            output_type=FileImportList,
            tools=[build_project_structure_text]
        )
        import_path_tool = import_path_agent.as_tool()
        
        # 3. Create manager agent with agent tools
        self._manager_agent = Agent(
            name="Unit Test Manager",
            instructions=MANAGER_AGENT_SYSTEM_PROMPT,
            model="gpt-4o-mini",
            tools=[unit_test_tool, import_path_tool]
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
            result = await Runner.run(self._manager_agent, prompt)
            self.logger.debug(f'[Unit Test Manager] Completed Runner.run')
            return result.final_output

