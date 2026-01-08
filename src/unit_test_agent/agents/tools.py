"""Utility functions for AI agents."""


import base64
import os
import json
import uuid
from pathlib import Path
from textwrap import dedent

from agents import (function_tool,
                    tool_input_guardrail,
                    ToolInputGuardrailData, 
                    ToolGuardrailFunctionOutput)
from docker.errors import DockerException

from ..utils import build_project_tree, pritty_print, to_pretty_json

from ..logger import get_logger
from .memory import (code_review_state_management,
                     test_run_state_management,
                     get_max_test_runs,
                     get_max_consecutive_code_reviews)
from ..services.docker_client import DockerClient
logger = get_logger(__name__)


WORKING_DIR = "/workspace"


@function_tool
def read_file_content(file_path: str) -> dict[str, str]:
    """
    Given a file path, this tool returns a dictionary containing the "file_content" which is the content of the given file path 
    and the "file_path" which is the given file path itself.

    Args:
        file_path: the path to the file to read the content of
    Returns:
        A dictionary containing the following keys:
        - file_content: The content of the file. If the file content cannot be read, return an empty string for the file_content.
        - file_path: The path to the file in which the file content is read from.

    """
    try:
        logger.info(f"🛠️ [TOOL: read_file_content] Reading file content from {file_path}")
        with open(file_path, 'rt') as file:
            file_content = file.read()
            logger.info(f"🛠️ [TOOL: read_file_content] File content read successfully from {file_path}")
            return {"file_content": f"""```python\n{file_content}\n```""",
                    "file_path": file_path}
    except Exception as e:
        logger.error(f"🛠️ [TOOL: read_file_content] Error reading file content: from {file_path}. Error: {str(e)}, error_type: {type(e).__name__}")
        return {"file_content": "",
                "file_path": file_path} # empty string means file content cannot be read


# Example - https://github.com/openai/openai-agents-python/blob/main/examples/basic/tool_guardrails.py
@tool_input_guardrail
def abort_status_guardrail(data: ToolInputGuardrailData) -> ToolGuardrailFunctionOutput:
    """
    Prevent writing files with ABORTED status.
    Rejects the tool call but allows workflow to continue.
    """
    try:
        args = json.loads(data.context.tool_arguments)
    except json.JSONDecodeError:
        feedback = "Invalid JSON arguments"
        output_info={"tool_args": data.context.tool_arguments}
        logger.info(f"🛠️ [TOOL GUARDRAIL] message: {feedback}, output_info: {output_info}")
        return ToolGuardrailFunctionOutput.reject_content(
            message=feedback,
            output_info=output_info
        )

    file_path = args.get("file_path")
    file_content = args.get("file_content")
    agent_name = data.agent.name

    # Reject missing content
    if not file_content:
        feedback = "Invalid input: file_content is required and cannot be empty"
        output_info={"file_path": file_path}
        logger.info(f"🛠️ [TOOL GUARDRAIL] agent_name: {agent_name}, message: {feedback}, output_info: {output_info}")
        return ToolGuardrailFunctionOutput.reject_content(
            message=feedback,
            output_info=output_info
        )

    # Reject forbidden ABORTED/N/A content
    if str(file_content).strip().upper() == "N/A":
        feedback = (
            f"CRITICAL: Attempted to write ABORTED test file. This is strictly forbidden."
        )
        output_info={"file_path": file_path}
        logger.info(f"🛠️ [TOOL GUARDRAIL] agent_name: {agent_name}, message: {feedback}, output_info: {output_info}")
        return ToolGuardrailFunctionOutput.reject_content(
            message=feedback,
            output_info=output_info
        )

    # Allow all other content
    logger.info(f"🛠️ [TOOL GUARDRAIL] agent_name: {agent_name}, message: Input validated for {file_path}")
    return ToolGuardrailFunctionOutput(output_info="Input validated")


@function_tool
def write_file_content(file_path: str, file_content: str) -> dict[str, str]:
    """
    Writes the given file content to the given file path

    Args:
        file_path: Path to the file.
        file_content: Content to write to the file.

    Returns:
        A dictionary with 'message' and 'status' (success/error).
    """
    path = Path(file_path).resolve()

    try:
        path.parent.mkdir(parents=False, exist_ok=True)

        logger.info(f"🛠️ [TOOL: write_file_content] Writing file '{path.name}' content to {file_path}")
        logger.info(f"🛠️ [TOOL: write_file_content] File '{path.name}' content:\n\n{file_content}\n\n")

        with open(path, 'wt', encoding='utf-8') as file:
            file.write(file_content)

        logger.info(f"🛠️ [TOOL: write_file_content] File '{path.name}' content written to {file_path}, status: success")
        return {
            "message": f"File content written to {file_path}",
            "status": "success"
        }

    except OSError as e:
        error_msg = f"Failed to write file '{path.name}' content to {file_path}, Reason: {str(e)}, error_type: {type(e).__name__}"
        logger.error(f"🛠️ [TOOL: write_file_content] {error_msg}")
        return {
            "message": error_msg,
            "status": "error"
        }

# Add tool input guardrail to the write_file_content tool (For FunctionTool)
write_file_content.tool_input_guardrails = [abort_status_guardrail]


def abort_if_wrong_test_run_tool_call_order(test_file_name: str, tool_name: str, unique_test_run_id: str) -> dict[str, str]:
    """Abort if wrong tool call order detected during the test run process
    Args:
        test_file_name: The name of the test file.
        tool_name: The name of the tool.
        unique_test_run_id: The unique test run id.
    Returns:
        A dictionary containing the following keys:
        - test_file: The name of the test file.
        - status: The status of the test run.
        - message: The message returned.
    """
    # Note - Not checking if Code Review Approved, because if we got here with correct 
    # 'unique_test_run_id', then Code Review must be Approved because all the relevant checks was done before by the is_test_run_allowed tool
    # which checked and generated the 'unique_test_run_id'

    if test_file_name not in test_run_state_management:
        log_message = f"🛠️ [TOOL: {tool_name}] Blocking Test Run, Wrong LLM behavior. "\
            f"Wrong Tool Call Order for test file '{test_file_name}'. [Notifing Status 'Aborted' to the LLM]"
        logger.warning(f"{log_message}")
        
        res = {
            "test_file": test_file_name,
            "status": "ABORTED",
            "message": "Wrong Tool Call Order, ABORTING the test run process."
        }

        return res

    # Verify if Wrong LLM behaviour
    # If So, we just report, Do not update the test run state management
    state_managed_unique_test_run_id = test_run_state_management[test_file_name]['unique_test_run_id']
    if state_managed_unique_test_run_id != unique_test_run_id:
        log_message = f"🛠️ [TOOL: {tool_name}] Blocking Test Run, Wrong LLM behavior. "\
            f"'{tool_name}' tool called with wrong unique test run id. "\
            f"Expected unique test run id: '{state_managed_unique_test_run_id}' "\
                f"but got '{unique_test_run_id}' for test file '{test_file_name}'. [Notifing Status 'Aborted' to the LLM]"
        logger.warning(f"{log_message}")

        res = {
            "test_file": test_file_name,
            "status": "ABORTED",
            "message": f"'{tool_name}' tool called with wrong unique test run id, ABORTING the test run process."
        }
        return res
    
    # Check if for this unique test run id, the test was already executed
    is_tool_already_called = test_run_state_management[test_file_name][f'is_{tool_name}_tool_called']
    if is_tool_already_called:
        log_message = f"🛠️ [TOOL: {tool_name}] Blocking Test Run, Wrong LLM behavior. "\
            f"'{tool_name}' tool called more than once for the same unique test run id. "\
            f"Unique test run id: '{unique_test_run_id}' for test file '{test_file_name}'. [Notifing Status 'Aborted' to the LLM]"
        logger.warning(f"{log_message}")
        res = {
            "test_file": test_file_name,
            "status": "ABORTED",
            "message": f"'{tool_name}' tool called more than ONCE, ABORTING the test run process."
        }
        return res


@function_tool
def run_unit_test(
    unique_test_run_id: str,
    unit_test_file_name: str,
    unit_test_file_content: str,
    image_id: str,
) -> dict[str, str]:
    """
    Run a unit test file by creating a container from the provided image id, 
    create a test file in the container from the the provided test file name
    with the provided test file content, and run pytest.

    Args:
        unique_test_run_id: The unique test run id.
        unit_test_file_name: The name of the unit test file (e.g., "test_example.py")
        unit_test_file_content: The content of the unit test file
        image_id: The ID of the docker image to run the container from
    Returns:
        A dictionary containing the following keys:
        - message: The message of the unit test run operation.
        - status: The status of the unit test run operation.
        - unit_test_file_path: The path to the unit test file.
        - returncode: The return code of the unit test run operation.
        - command: The command used to run the unit test file.
        - output: The output of the unit test run operation. Here are the pytest unit test run results.
    """

    abort_if_wrong_test_run_tool_call_order(test_file_name=unit_test_file_name,\
                                            tool_name="run_unit_test",\
                                            unique_test_run_id=unique_test_run_id)
    # "Marking" this tool as called once
    test_run_state_management[unit_test_file_name]['is_run_unit_test_tool_called'] = True

    container_name = f"unit_test_runner_{uuid.uuid4().hex[:8]}"
    test_file_path = f"{WORKING_DIR}/{unit_test_file_name}"

    # Encode file content in base64 to safely pass through command line
    encoded_content = base64.b64encode(unit_test_file_content.encode('utf-8')).decode('ascii')
    logs_str = None

    run_command = (
        f"echo {encoded_content} | base64 -d > {unit_test_file_name} && "
        f"uv run pytest {unit_test_file_name}"
    )

    logger.info(f"🛠️ [TOOL: run_unit_test] Running unit test file '{unit_test_file_name}' from image ID:'{image_id}'")
    logger.info(f"🛠️ [TOOL: run_unit_test] Running pytest command: {run_command}")

    with DockerClient() as dc:
        try:
            container = dc.run_container(
                image=image_id,
                container_name=container_name,
                command=["sh", "-c", run_command],
                remove=False,
                detach=True,
                working_dir=WORKING_DIR,
                network_disabled=True
            )
            # Wait for the container to finish and get the exit code
            # wait() returns a dict, typically {'StatusCode': <int>}
            wait_result = container.wait()
            exit_code = wait_result.get('StatusCode')

            # Get the container logs
            logs_bytes = container.logs()
            logs_str = logs_bytes.decode('utf-8')

            dc.remove_container(container.id, force=True)
            logger.info(f"🛠️ [TOOL: run_unit_test] Unit test execution in container '{container.name}' [image id: {image_id}] finished with exit code: {exit_code}")
            # ToDo - make this debug level
            logger.info(f"🛠️ [TOOL: run_unit_test] Container '{container.name}' [image id: {image_id}] logs:\n{logs_str}")
            return {
                "status": "success" if exit_code == 0 else "error",
                "message": "Unit test execution finished",
                "unit_test_file_path": test_file_path,
                "returncode": exit_code,
                "command": run_command,
                "output": logs_str
            }

        except DockerException as e:
            error_msg = f"Failed to run unit test. Reason:: {str(e)}"
            logger.error(f"🛠️ [TOOL: run_unit_test] {error_msg}")
            return {
                "status": "error",
                "message": error_msg,
                "unit_test_file_path": test_file_path,
                "returncode": None,
                "command": run_command,
                "output": logs_str if logs_str else ""
            }



@function_tool
def is_code_review_allowed(test_file_name: str) -> dict[str, bool]:
    """Check if Code Review is allowed for a given test file.
    Args:
        test_file_name: The name of the test file.
    Returns:
        A dictionary containing the following keys:
        - test_file: The name of the test file.
        - is_code_review_allowed: Whether the code review is allowed.
        - message: The message returned by the is code review allowed operation.
        - unique_code_review_id: The unique code review id.
    """

    # Allowed at least one code review attempt
    max_code_review_consecutive_attempts_allowed = max(1, get_max_consecutive_code_reviews())
    # Initializing The code Review State Management for the given test file, 
    # at least one code review attempt is allowed
    # For a Single Code Review attempt - 
    # We lock when Code review Starts and Release the lock when Code review is finished
    # Unique code review id is used to identify a Single code review attempt from start to finish (By Once Code Review Agent)
    # i.e Code review Allowed --> Agent Perform the code review --> Get final status For the code Review (based on code review outcom and number of attemts)
    if test_file_name not in code_review_state_management:
        code_review_state_management[test_file_name] = {
            'code_review_consecutive_attempts': 0,
            'is_get_code_review_status_tool_called': False 
        }
        pritty_print(f"🛠️ [TOOL: is_code_review_allowed] New Code Review Consecutive Attempt Cycle initialized "\
         f"for test file '{test_file_name}' (max allowed: {max_code_review_consecutive_attempts_allowed})")

    is_locked = code_review_state_management[test_file_name].get('is_locked')
    if is_locked:
        res = {
            "test_file": test_file_name,
            "is_code_review_allowed": False,
            "message": "Code review NOT ALLOWED. Code review Already in Progress.",
            "unique_code_review_id": "Not Applicable"
        }
        logger.warning(f"🛠️ [TOOL: is_code_review_allowed] Blocking Code review, Wrong LLM behavior. "\
             f"Code review Already in Progress for test file '{test_file_name}'. [Notifing Gracefully to the LLM]")
        return res
    
    # Update the code review state management for the given test file for the next code review attempt
    code_review_state_management[test_file_name]['code_review_consecutive_attempts'] += 1
    code_review_consecutive_attempts = code_review_state_management[test_file_name]['code_review_consecutive_attempts']
    code_review_state_management[test_file_name]['code_review_remaining_attempts'] = f'{code_review_consecutive_attempts}/{max_code_review_consecutive_attempts_allowed}'
    code_review_remaining_attempts = code_review_state_management[test_file_name]['code_review_remaining_attempts']
    code_review_state_management[test_file_name]['is_get_code_review_status_tool_called'] = False
    
    if code_review_consecutive_attempts <= max_code_review_consecutive_attempts_allowed:
        # acquire lock and set new unique code review id
        code_review_state_management[test_file_name]['code_review_progress_status'] = "IN_PROGRESS"
        code_review_state_management[test_file_name]['is_code_review_allowed'] = True
        code_review_state_management[test_file_name]['message'] = "Code review ALLOWED"
        code_review_state_management[test_file_name]['unique_code_review_id'] = uuid.uuid4().hex[:12]
        code_review_state_management[test_file_name]['is_locked'] = True
        log_message = f"🛠️ [TOOL: is_code_review_allowed] Starting Code Review Attempt {code_review_remaining_attempts} "\
            f"for test file '{test_file_name}'. [Acquiring state Lock]"      
    else:
        code_review_state_management[test_file_name]['code_review_progress_status'] = "EXCEEDED_MAX_ALLOWED"
        code_review_state_management[test_file_name]['is_code_review_allowed'] = False
        code_review_state_management[test_file_name]['message'] = "Code review NOT ALLOWED. EXCEEDED MAX ALLOWED code review attempts."
        code_review_state_management[test_file_name]['unique_code_review_id'] = "Not Applicable"
        code_review_state_management[test_file_name]['is_locked'] = False
        log_message = f"🛠️ [TOOL: is_code_review_allowed] Code review NOT ALLOWED. EXCEEDED MAX ALLOWED attempts: "\
            f"'{code_review_remaining_attempts}' for test file '{test_file_name}'. [Notifing Gracefully to the LLM]"
    
    logger.info(f"{log_message}\n"
                f"{to_pretty_json(code_review_state_management[test_file_name])}")

    # Return the Code Review Agent Only what it needs to know
    res = {
        "test_file": test_file_name,
        "is_code_review_allowed": code_review_state_management[test_file_name]['is_code_review_allowed'],
        "message": code_review_state_management[test_file_name]['message'],
        "unique_code_review_id": code_review_state_management[test_file_name]['unique_code_review_id']
    }
    return res



@function_tool
def is_test_run_allowed(test_file_name: str) -> dict[str, bool]:
    """Check if Test Run is allowed for a given test file.
    Args:
        test_file_name: The name of the test file.
    Returns:
        A dictionary containing the following keys:
        - test_file: The name of the test file.
        - is_test_run_allowed: Whether the test run is allowed.
        - message: The message returned by the is test run allowed operation.
    """

    # Allowed at least one test run
    max_test_runs_allowed = max(1, get_max_test_runs())

    # Verify Code Review Approved vefore run tests
    if test_file_name not in code_review_state_management:
        log_message = f"🛠️ [TOOL: is_test_run_allowed] Blocking Test run, Wrong LLM behavior. "\
            f"Test run Requested before Code Review Approved. [Notifing Gracefully to the LLM]"
        logger.warning(f"{log_message}")
        res = {
            "test_file": test_file_name,
            "is_test_run_allowed": False,
            "message": "Test run NOT ALLOWED"
        }
        return res

    code_review_progress_status = code_review_state_management[test_file_name]['code_review_progress_status']
    if code_review_progress_status != 'APPROVED':
        log_message = f"🛠️ [TOOL: is_test_run_allowed] Blocking Test run, Wrong LLM behavior. "\
            f"Test run Requested before Code Review Approved. [Notifing Gracefully to the LLM]"
        logger.warning(f"{log_message}")
        res = {
            "test_file": test_file_name,
            "is_test_run_allowed": False,
            "message": "Test Run NOT ALLOWED"
        }
        return res

    # Initialize the test run state management for the given test file
    # and Resetting the code review state management for the given test file
    # Because in case this test run will fail but not the last attempt allowed then 
    # Another Code review cycle of consecutive attempts will be allowed
    # i.e Allowing X test runs and in case test run fail, 
    # allow Y consecutive code review attemts to fix the failed test
    if test_file_name not in test_run_state_management:
        test_run_state_management[test_file_name] = {
            'test_runs_attempts': 0,
            'is_run_unit_test_tool_called': False, # Flag to check if the run_unit_test tool was called to avoid running the unit test more than once
            'is_get_test_run_status_tool_called': False # Flag to check if the get_test_run_status tool was called to avoid getting the test run status more than once
        }
        pritty_print(f"🛠️ [TOOL: is_test_run_allowed] New Test Run Attempt Cycle initialized for test file '{test_file_name}' (max allowed: {max_test_runs_allowed})")
        logger.info(f"🛠️ [TOOL: is_test_run_allowed] Resetting code review state for test file '{test_file_name}'")
        code_review_state_management.pop(test_file_name)

    is_locked = test_run_state_management[test_file_name].get('is_locked')
    if is_locked:
        res = {
            "test_file": test_file_name,
            "is_test_run_allowed": False,
            "message": "Test Run NOT ALLOWED. Test Run Already in Progress.",
            "unique_test_run_id": "Not Applicable"
        }
        logger.warning(f"🛠️ [TOOL: is_test_run_allowed] Blocking Test run, Wrong LLM behavior. "\
            f"Test run Already in Progress for test file '{test_file_name}'. [Notifing Gracefully to the LLM]")
        return res
    
    # Update the test run state management for the given test file for the next test run attempt
    test_run_state_management[test_file_name]['test_runs_attempts'] += 1
    test_runs_attempts = test_run_state_management[test_file_name]['test_runs_attempts']
    test_run_state_management[test_file_name]['test_runs_remaining_attempts'] = f'{test_runs_attempts}/{max_test_runs_allowed}'
    test_runs_remaining_attempts = test_run_state_management[test_file_name]['test_runs_remaining_attempts']
    
    if test_runs_attempts <= max_test_runs_allowed:
        # acquire lock and set new unique test run id
        test_run_state_management[test_file_name]['test_run_progress_status'] = "IN_PROGRESS"
        test_run_state_management[test_file_name]['is_test_run_allowed'] = True
        test_run_state_management[test_file_name]['message'] = "Test Run ALLOWED"
        test_run_state_management[test_file_name]['unique_test_run_id'] = uuid.uuid4().hex[:12]
        test_run_state_management[test_file_name]['is_locked'] = True
        log_message = f"🛠️ [TOOL: is_test_run_allowed] Starting Test run Attempt {test_runs_remaining_attempts} for test file '{test_file_name}'"      
    else:
        test_run_state_management[test_file_name]['test_run_progress_status'] = "EXCEEDED_MAX_ALLOWED"
        test_run_state_management[test_file_name]['is_test_run_allowed'] = False
        test_run_state_management[test_file_name]['message'] = "Test Run NOT ALLOWED"
        test_run_state_management[test_file_name]['unique_test_run_id'] = "Not Applicable"
        test_run_state_management[test_file_name]['is_locked'] = False
        log_message = f"🛠️ [TOOL: is_test_run_allowed] Blocking Test run, Wrong LLM behavior. "\
            f"Test run NOT ALLOWED. EXCEEDED MAX ALLOWED attempts: '{test_runs_remaining_attempts}' for test file '{test_file_name}'. [Notifing Gracefully to the LLM]"
    
    logger.info(f"{log_message}\n"
                f"{to_pretty_json(test_run_state_management[test_file_name])}")

    # Return the Test Runner Agent Only what it needs to know
    res = {
        "test_file": test_file_name,
        "is_test_run_allowed": test_run_state_management[test_file_name]['is_test_run_allowed'],
        "message": test_run_state_management[test_file_name]['message'],
        "unique_test_run_id": test_run_state_management[test_file_name]['unique_test_run_id']
    }
    return res



@function_tool
def get_code_review_status(test_file_name: str, is_issues_found: bool, unique_code_review_id: str) -> dict[str, str]:
    """Get the correct status of the code review AFTER the code review has finished for a given test file

    Args:
        test_file_name: The name of the test file.
        is_issues_found: Whether code review issues were found
        unique_code_review_id: The unique code review id.
    Returns:
        A dictionary containing the following keys:
        - test_file: The name of the test file.
        - status: The status of the code review.
        - message: The message returned by the get code review status operation.
    """
    # Verify if Wrong LLM behaviour, called this tool before code review was allowed
    # Or some other wrong tool order bahaviour
    if test_file_name not in code_review_state_management:
        log_message = f"🛠️ [TOOL: get_code_review_status] Blocking Code review, Wrong LLM behavior. \
        Wrong Tool Call Order for test file '{test_file_name}'. [Notifing Status 'Aborted' to the LLM]"
        logger.warning(f"{log_message}")
        
        res = {
            "test_file": test_file_name,
            "status": "ABORTED",
            "message": "Wrong Tool Call Order, ABORTING the code review process."
        }

        return res
    
    # Verify if Wrong LLM behaviour
    # If So, we just report, Do not update the code review state management
    state_managed_unique_code_review_id = code_review_state_management[test_file_name]['unique_code_review_id']
    if state_managed_unique_code_review_id != unique_code_review_id:
        log_message = f"🛠️ [TOOL: get_code_review_status] Blocking Code review, Wrong LLM behavior. " \
            f"'get_code_review_status' tool called with wrong unique code review id. " \
            f"Expected unique code review id: '{state_managed_unique_code_review_id}' "\
                f"but got '{unique_code_review_id}' for test file '{test_file_name}'. [Notifing Status 'Aborted' to the LLM]"
        logger.warning(f"{log_message}")

        res = {
            "test_file": test_file_name,
            "status": "ABORTED",
            "message": "get_code_review_status' tool called with wrong unique code review id, ABORTING the code review process."
        }
        return res

    # Check if this tool was already called for this unique code review id
    is_get_code_review_status_tool_called = code_review_state_management[test_file_name]['is_get_code_review_status_tool_called']
    if is_get_code_review_status_tool_called:
        log_message = f"🛠️ [TOOL: get_code_review_status] Blocking Code review, Wrong LLM behavior. "\
            f"'get_code_review_status' tool called more than once for the same unique code review id. "\
            f"Unique code review id: '{unique_code_review_id}' for test file '{test_file_name}'. [Notifing Status 'Aborted' to the LLM]"
        logger.warning(f"{log_message}")
        res = {
            "test_file": test_file_name,
            "status": "ABORTED",
            "message": "get_code_review_status' tool called more than ONCE, ABORTING the code review process."
        }
        return res
    
    code_review_state_management[test_file_name]['is_get_code_review_status_tool_called'] = True
    code_review_consecutive_attempts = code_review_state_management[test_file_name]['code_review_consecutive_attempts']
    code_review_remaining_attempts = code_review_state_management[test_file_name]['code_review_remaining_attempts']

    max_code_review_consecutive_attempts_allowed = max(1, get_max_consecutive_code_reviews())

    if code_review_consecutive_attempts < max_code_review_consecutive_attempts_allowed:
        status = "NOT_APPROVED" if is_issues_found else "APPROVED"
    elif code_review_consecutive_attempts == max_code_review_consecutive_attempts_allowed:
        # last attempt
        status = "ABORTED" if is_issues_found else "APPROVED"
        # if Wrong LLM behavior
    else:
        status = "ABORTED"

    message = f"The Code Review Status is '{status}'"
    log_message = f"🛠️ [TOOL: get_code_review_status] Finished Code Review {code_review_remaining_attempts} attempt "\
     f"for test file '{test_file_name}'. Status: '{status}' [Release state Lock]"

    # Update the status in the code review state management and Release the lock
    code_review_state_management[test_file_name]['code_review_progress_status'] = status
    code_review_state_management[test_file_name]['is_locked'] = False
    code_review_state_management[test_file_name]['message'] = message

    logger.info(f"{log_message}\n"
                f"{to_pretty_json(code_review_state_management[test_file_name])}")
    
    res = {
        "test_file": test_file_name,
        "status": status,
        "message": message
    }
    return res


@function_tool
def get_test_run_status(test_file_name: str, returncode: int, unique_test_run_id: str) -> dict[str, str]:
    """Get the correct status of the test run AFTER the test run has finished for a given test file
    Args:
        test_file_name: The name of the test file.
        returncode: The return code of the run_unit_test operation.
        unique_test_run_id: The unique test run id.
    Returns:
        A dictionary containing the following keys:
        - test_file: The name of the test file.
        - status: The status of the test run.
        - message: The message returned by the get test run status operation.
    """
    # Note - Not checking if Code Review Approved, because if we got here with correct 
    # 'unique_test_run_id', then Code Review must be Approved because all the relevant checks was done before by the is_test_run_allowed tool
    # which checked and generated the 'unique_test_run_id'

    # Commented this because Move this Logic to the abort_if_wrong_test_run_tool_call_order function
    # if test_file_name not in test_run_state_management:
    #     log_message = f"🛠️ [TOOL: get_test_run_status] Blocking Test Run, Wrong LLM behavior. \
    #     Wrong Tool Call Order for test file '{test_file_name}'."
    #     logger.warning(f"{log_message}")
        
    #     res = {
    #         "test_file": test_file_name,
    #         "status": "ABORTED",
    #         "message": "Wrong Tool Call Order, ABORTING the test run process."
    #     }

    #     return res

    # # Verify if Wrong LLM behaviour
    # # If So, we just report, Do not update the test run state management
    # state_managed_unique_test_run_id = test_run_state_management[test_file_name]['unique_test_run_id']
    # if state_managed_unique_test_run_id != unique_test_run_id:
    #     log_message = f"🛠️ [TOOL: get_test_run_status] Blocking Test Run, Wrong LLM behavior. \
    #     'get_test_run_status' tool called with wrong unique test run id.\
    #         Expected unique test run id: '{state_managed_unique_test_run_id}' but got '{unique_test_run_id}' for test file '{test_file_name}'."
    #     logger.warning(f"{log_message}")

    #     res = {
    #         "test_file": test_file_name,
    #         "status": "ABORTED",
    #         "message": "get_test_run_status' tool called with wrong unique test run id, ABORTING the test run process."
    #     }
    #     return res

    abort_if_wrong_test_run_tool_call_order(test_file_name=test_file_name,\
                                            tool_name="get_test_run_status",\
                                            unique_test_run_id=unique_test_run_id)

    # "Marking" this tool as called once
    test_run_state_management[test_file_name]['is_get_test_run_status_tool_called'] = True

    test_runs_attempts = test_run_state_management[test_file_name]['test_runs_attempts']
    test_runs_remaining_attempts = test_run_state_management[test_file_name]['test_runs_remaining_attempts']

    max_test_runs_allowed = max(1, get_max_test_runs())

    if test_runs_attempts < max_test_runs_allowed:
        status = "FAILED" if returncode != 0 else "PASSED"
    elif test_runs_attempts == max_test_runs_allowed:
        # last attempt
        status = "ABORTED" if returncode != 0 else "PASSED"
        # if Wrong LLM behavior
    else:
        status = "ABORTED"

    message = f"The Test Run Status is '{status}'"

    log_message = f"Finished Test Run {test_runs_remaining_attempts} attempt for test file '{test_file_name}'. Status: '{status}' [Release state Lock]"

    # Update the status in the code review state management and Release the lock
    test_run_state_management[test_file_name]['test_run_progress_status'] = status
    test_run_state_management[test_file_name]['is_locked'] = False
    test_run_state_management[test_file_name]['message'] = message

    logger.info(f"{log_message}\n"
                f"{to_pretty_json(test_run_state_management[test_file_name])}")
    
    res = {
        "test_file": test_file_name,
        "status": status,
        "message": message
    }
    return res


@function_tool
def build_project_structure_tree(root_path: str) -> dict | None:
    """Build a nested dictionary representing the python project tree structure

    Args:
        root_path: Root directory of the python project (python Project Root Path)
    Returns:
        A nested dictionary representing the python project tree structure
    """
    logger.info(f"🛠️ [TOOL: build_project_structure_tree] Building project structure tree for root path: '{root_path}'")
    return build_project_tree(root_path)

    