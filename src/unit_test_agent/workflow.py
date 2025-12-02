"""Workflow orchestration for unit test generation."""

from typing import List
from .agents.unit_test_manager import UnitTestManager
from .logger import get_logger

logger = get_logger(__name__)


class Workflow:
    """Orchestrates the unit test generation workflow using a manager agent."""
    
    def __init__(self):
        """Initialize the workflow with the unit test manager."""
        logger.info("Initializing Workflow...")
        self.manager = UnitTestManager()
        logger.info("Workflow initialization complete")
    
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
        user_prompt = f"""Generate unit tests for the following Python files.

**Project Root:** {root_path}
**Output Directory (where test files will be created):** {output_dir}

**Files to generate tests for:**
{chr(10).join(f"- {path}" for path in file_paths)}

Please:
1. Build the project structure to understand the codebase
2. Determine the correct import paths for each file
3. Generate comprehensive unit tests for each file

Work through all files systematically and ensure all tests are generated."""
        
        # Execute manager agent
        result = await self.manager.run(user_prompt, "UNIT_TEST_WORKFLOW")
        
        logger.info("Workflow completed")
        return result
