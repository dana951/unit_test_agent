"""Utility functions for AI agents."""


import base64
import json
import os
import uuid
from textwrap import dedent
from pathlib import Path

from agents import function_tool
from docker.errors import DockerException

from ..utils import build_project_tree

from ..logger import get_logger
from .memory import (code_review_max_attempts_dict,
                    test_run_max_attempts_dict,
                    max_code_review_attempts,
                    max_test_run_attempts)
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
        logger.info(f"[READ_FILE_CONTENT TOOL] Reading file content from {file_path}")
        with open(file_path, 'rt') as file:
            file_content = file.read()
            logger.info(f"[READ_FILE_CONTENT TOOL] File content read successfully from {file_path}")
            return {"file_content": dedent(f"""```python\n{file_content}\n```"""),
                    "file_path": file_path}
    except Exception as e:
        logger.error(f"[READ_FILE_CONTENT TOOL] Error reading file content: from {file_path}. Error: {str(e)}, error_type: {type(e).__name__}")
        return {"file_content": "",
                "file_path": file_path} # empty string means file content cannot be read


@function_tool
def write_file_content(file_path: str, file_content: str) -> None:
    """
    Write the content of a file.

    Args:
        file_path: Path to the file
        file_content: Content to write to the file
    """
    # ToDo - in order To save tool call to check if output_dir exist and if not create it,
    # Currently put this logic here (i.e in the write_file_content tool, exist_ok=True)
    output_dir = Path(file_path).parent.resolve()
    if not output_dir.exists():
        try:
            output_dir.mkdir(parents=False, exist_ok=True)
        except OSError as e:
            logger.error(f"Error creating output directory {output_dir}: {e}")
            return {"message": f"Error: Failed to write file content to {file_path}", "status": "error"}

    logger.info(f"[WRITE_FILE_CONTENT TOOL] Writing file content to {file_path}")
    logger.info(f"[WRITE_FILE_CONTENT TOOL] File content:\n\n{file_content}\n\n")

    with open(file_path, 'wt') as file:
        file.write(file_content)

    logger.info(f"[WRITE_FILE_CONTENT TOOL] File content written to {file_path}, status: success")
    return {"message": f"File content written to {file_path}", "status": "success"}


@function_tool
def is_code_review_max_attempts_reached(unit_test_file_name: str) -> dict[str, str | int | bool]:
    """
    Check if the maximum number of code review attempts has been reached.
    """
    max_allowed_code_review_attempts = int(os.getenv("MAX_ALLOWED_CODE_REVIEW_ATTEMPTS", max_code_review_attempts))
    num_code_review_attempts = code_review_max_attempts_dict.setdefault(unit_test_file_name, 0) + 1
    code_review_max_attempts_dict[unit_test_file_name] = num_code_review_attempts
    if num_code_review_attempts > max_allowed_code_review_attempts:
        res = {"is_code_review_max_attempts_reached": True, "num_code_review_attempts": num_code_review_attempts, 
        "max_allowed_code_review_attempts": max_allowed_code_review_attempts,
        "unit_test_file_name": unit_test_file_name,
        "message": f"Maximum number of code review attempts REACHED for unit test file {unit_test_file_name}"}
        logger.info(f"[CODE REVIEWER MAX ATTEMPTS TOOL] MAX ATTEMPTS **REACHED**:\n{json.dumps(res, indent=2)}")
    else:
        res = {"is_code_review_max_attempts_reached": False, "num_code_review_attempts": num_code_review_attempts, 
        "max_allowed_code_review_attempts": max_allowed_code_review_attempts,
        "unit_test_file_name": unit_test_file_name,
        "message": f"Maximum number of code review attempts NOT REACHED for unit test file {unit_test_file_name}"}
        logger.info(f"[CODE REVIEWER MAX ATTEMPTS TOOL] MAX ATTEMPTS **NOT REACHED**:\n{json.dumps(res, indent=2)}")
    return res


@function_tool
def is_test_run_max_attempts_reached(unit_test_file_name: str) -> dict[str, str | int | bool]:
    """
    Check if the maximum number of test runs attempts has been reached.
    """
    max_allowed_test_run_attempts = int(os.getenv("MAX_ALLOWED_TEST_RUN_ATTEMPTS", max_test_run_attempts))
    num_test_run_attempts = test_run_max_attempts_dict.setdefault(unit_test_file_name, 0) + 1
    test_run_max_attempts_dict[unit_test_file_name] = num_test_run_attempts
    if num_test_run_attempts > max_allowed_test_run_attempts:
        res = {"is_test_run_max_attempts_reached": True, "num_test_run_attempts": num_test_run_attempts, 
        "max_allowed_test_run_attempts": max_allowed_test_run_attempts,
        "unit_test_file_name": unit_test_file_name,
        "message": f"Maximum number of test runs attempts REACHED for unit test file {unit_test_file_name}"}
        logger.info(f"[UNIT TEST RUNNER MAX ATTEMPTS TOOL] MAX ATTEMPTS **REACHED**:\n{json.dumps(res, indent=2)}")
    else:
        res = {"is_test_run_max_attempts_reached": False, "num_test_run_attempts": num_test_run_attempts, 
        "max_allowed_test_run_attempts": max_allowed_test_run_attempts,
        "unit_test_file_name": unit_test_file_name,
        "message": f"Maximum number of test runs attempts NOT REACHED for unit test file {unit_test_file_name}"}
        logger.info(f"[UNIT TEST RUNNER MAX ATTEMPTS TOOL] MAX ATTEMPTS **NOT REACHED**:\n{json.dumps(res, indent=2)}")
    return res
  

@function_tool
def run_unit_test(
    unit_test_file_name: str,
    unit_test_file_content: str,
    image_id: str,
) -> dict[str, str]:
    """
    Run a unit test file by creating a container from the provided image id, 
    create a test file in the container from the the provided test file name
    with the provided test file content, and run pytest.

    Args:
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
    container_name = f"unit_test_runner_{uuid.uuid4().hex[:8]}"
    test_file_path = f"{WORKING_DIR}/{unit_test_file_name}"

    # Encode file content in base64 to safely pass through command line
    encoded_content = base64.b64encode(unit_test_file_content.encode('utf-8')).decode('ascii')
    logs_str = None

    run_command = (
        f"echo {encoded_content} | base64 -d > {unit_test_file_name} && "
        f"uv run pytest {unit_test_file_name}"
    )

    logger.info(f"[UNIT TEST RUNNER] Running unit test file '{unit_test_file_name}' from image ID:'{image_id}'")
    logger.info(f"[UNIT TEST RUNNER] Running pytestcommand: {run_command}")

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
            logger.info(f"[UNIT TEST RUNNER] Unit test execution finished with exit code: {exit_code}")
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
            logger.error(f"[UNIT TEST RUNNER] {error_msg}")
            return {
                "status": "error",
                "message": error_msg,
                "unit_test_file_path": test_file_path,
                "returncode": None,
                "command": run_command,
                "output": logs_str if logs_str else ""
            }


# make utility function a function tool
build_project_structure_tree = function_tool(build_project_tree)
