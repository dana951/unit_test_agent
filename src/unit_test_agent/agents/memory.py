# Very Simple and Naive state management 
# To track consecutive code review iterations after each unit test code change (up to MAX_CONSECUTIVE_CODE_REVIEWS)
# And to track test run attempts (each attempt performed only after code review approval) (up to MAX_TEST_RUNS)
import os

from ..logger import get_logger
from ..utils import pritty_print, to_pretty_json

logger = get_logger(__name__)

code_review_state_management = {}
test_run_state_management = {}


def get_max_test_runs() -> int:
    """
    Get MAX_TEST_RUNS from environment variable.
    Reads from os.getenv() each time to ensure latest value after load_dotenv().
    """
    return int(os.getenv("MAX_TEST_RUNS", "3"))


def get_max_consecutive_code_reviews() -> int:
    """
    Get MAX_CONSECUTIVE_CODE_REVIEWS from environment variable.
    Reads from os.getenv() each time to ensure latest value after load_dotenv().
    """
    return int(os.getenv("MAX_CONSECUTIVE_CODE_REVIEWS", "3"))


def reset_memory():
    """
    Reset the memory of the code review and test run attempts and reload environment variables.
    This is called at the start of each workflow run to ensure fresh state and updated configuration.
    """
    logger.info(f"[MEMORY] Configuration - MAX_TEST_RUNS={get_max_test_runs()}, "\
        f"MAX_CONSECUTIVE_CODE_REVIEWS={get_max_consecutive_code_reviews()}")
    
    # Log state before reset (shows state from previous workflow if any)
    logger.info(f"[MEMORY] Code Review State Before Reset: \n"
                f"{to_pretty_json(code_review_state_management)}")
    logger.info(f"[MEMORY] Test Run State Before Reset: \n"
                f"{to_pretty_json(test_run_state_management)}")
    
    # Clear the dictionaries in place (modifies existing objects, keeps all references in sync)
    code_review_state_management.clear()
    test_run_state_management.clear()
    
    logger.info(f"[MEMORY] Code Review State After Reset: \n"
                f"{to_pretty_json(code_review_state_management)}")
    logger.info(f"[MEMORY] Test Run State After Reset: \n"
                f"{to_pretty_json(test_run_state_management)}")