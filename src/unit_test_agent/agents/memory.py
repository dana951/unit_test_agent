# Very Simple and Naive state management 
# To track consecutive code review iterations after each unit test code change (up to MAX_CONSECUTIVE_CODE_REVIEWS)
# And to track test run attempts (each attempt performed only after code review approval) (up to MAX_TEST_RUNS)
import os
import json

from ..logger import get_logger
from ..utils import pritty_print

logger = get_logger(__name__)

MAX_TEST_RUNS = int(os.getenv("MAX_TEST_RUNS", "3"))
MAX_CONSECUTIVE_CODE_REVIEWS = int(os.getenv("MAX_CONSECUTIVE_CODE_REVIEWS", "3"))

code_review_state_management = {}
test_run_state_management = {}


def reset_memory():
    """
    Reset the memory of the code review and test run attempts.
    """
    global code_review_state_management
    global test_run_state_management
    pritty_print(f"Memory: Resetting State for Code Review and Test Run Attempts")
    # ToDo - Debug level
    logger.info(f"Memory: Code Review State Before Reset: \n"\
         f"{json.dumps(code_review_state_management, indent=2)}")
    logger.info(f"Memory: Test Run State Before Reset: \n"\
         f"{json.dumps(test_run_state_management, indent=2)}")
    code_review_state_management = {}
    test_run_state_management = {}
    logger.info(f"Memory: Code Review State After Reset: {code_review_state_management}")
    logger.info(f"Memory: Test Run State After Reset: {test_run_state_management}")