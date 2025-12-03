"""Workflow orchestration for unit test generation."""

from typing import List

from .agents.unit_test_manager import UnitTestManager
from .logger import get_logger
from .agents.prompts import build_manager_agent_user_prompt


logger = get_logger(__name__)


class Workflow:
    """Orchestrates the unit test generation workflow using a manager agent."""
    
    def __init__(self):
        """Initialize the workflow with the unit test manager."""
        logger.debug("Initializing Workflow...")
        self.manager = UnitTestManager()
        logger.debug("Workflow initialization complete")
    
    async def run_workflow(
        self,
        file_paths: List[str],
        root_path: str,
        output_dir: str
    ) -> dict:
        """
        Run the complete workflow to generate unit tests.
        
        Args:
            file_paths: List of file paths to generate tests for
            root_path: Root directory of the project
            output_dir: Directory where test files will be created
        
        Returns:
            Dictionary with results for each file
        """
        logger.info(f"Starting workflow for {len(file_paths)} file(s)")
        
        # Build user prompt with all necessary information
        manager_user_prompt = build_manager_agent_user_prompt(root_path, output_dir, file_paths)
        
        # Execute manager agent
        result = await self.manager.run(manager_user_prompt, "UNIT_TEST_WORKFLOW")
        
        logger.info("Workflow completed")
        return result
