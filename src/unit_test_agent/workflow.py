"""Workflow orchestration for unit test generation."""

from typing import List, Optional

from .agents.unit_test_manager import UnitTestManager
from .logger import get_logger
from .agents import build_manager_agent_user_prompt, reset_memory
from .utils import create_unit_test_image, remove_docker_image, pritty_print


class Workflow:
    """Orchestrates the unit test generation workflow by using a manager agent."""
    
    def __init__(self, root_path: str, file_paths: List[str], output_dir: str):
        """Initialize the workflow with the unit test manager."""
        self.manager = UnitTestManager()
        self.root_path: str = root_path
        self.file_paths: List[str] = file_paths
        self.output_dir: str = output_dir
        self.logger = get_logger(__name__)
        self.is_ready: bool = False
        self.message: Optional[str] = None
        self.base_image_id: Optional[str] = None
        self.unit_test_image_id: Optional[str] = None
        self.base_image_name: Optional[str] = None
        self.unit_test_image_name: Optional[str] = None


    def __enter__(self):
        pritty_print(" ⚙️  WORKFLOW SETUP START")
        result = create_unit_test_image(self.root_path)
        self.message = result.get("message")
        self.base_image_id = result.get("base_image_id")
        self.unit_test_image_id = result.get("unit_test_image_id")
        self.unit_test_image_name = result.get("unit_test_image_name")
        self.base_image_name = result.get("base_image_name")

        if result.get("status") == "success":
            self.logger.info("[MEMORY] Resetting State for Code Review and Test Run Attempts")
            reset_memory()
            self.is_ready = True
            setup_message = " ⚙️  WORKFLOW SETUP END"
        else:
            setup_message = " ⚙️  WORKFLOW SETUP FAILED"

        self.logger.info(f"[WORKFLOW SETUP] setup details: {result}")
        pritty_print(setup_message)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        pritty_print(" ⚙️  WORKFLOW TEARDOWN START")
        self._clean_up()
        pritty_print(" ⚙️  WORKFLOW TEARDOWN END")

    def _clean_up(self):
        for image in [self.unit_test_image_name, self.base_image_name]:
            if image:
                remove_docker_image(image)

    async def run_workflow(self) -> dict:
        """
        Run the complete workflow to generate unit tests.
        
        Returns:
            Dictionary with results for each file and token usage information
        """
        pritty_print(f" 🤖  UNIT TEST WORKFLOW START for {len(self.file_paths)} file(s)")
        
        # Build user prompt with all necessary information
        manager_user_prompt = build_manager_agent_user_prompt(self.root_path, self.output_dir, self.file_paths, self.unit_test_image_id)
        
        # Execute manager agent
        result, usage_info = await self.manager.run(manager_user_prompt, "UNIT_TEST_WORKFLOW")
        
        pritty_print(" 🤖  UNIT TEST WORKFLOW END")
        
        # Return result with usage information attached
        return {
            'result': result,
            'usage': usage_info
        }
