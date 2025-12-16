"""Utility functions for AI agents."""

from agents import function_tool
from textwrap import dedent
from pathlib import Path
import subprocess
import json

from ..utils import (build_project_tree,
                    get_run_test_result,
                    run_docker_container,
                    commit_docker_container,
                    remove_docker_container)
from ..logger import get_logger

logger = get_logger(__name__)


code_review_tool_state = {}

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
    logger.info(f"[WRITE_FILE_CONTENT TOOL] Writing file content to {file_path}")
    logger.info(f"[WRITE_FILE_CONTENT TOOL] File content:\n\n{file_content}\n\n")

    with open(file_path, 'wt') as file:
        file.write(file_content)

    logger.info(f"[WRITE_FILE_CONTENT TOOL] File content written to {file_path}, status: success")
    return {"message": f"File content written to {file_path}", "status": "success"}


@function_tool
def is_directory_exists(directory_path: str) -> dict[str, bool]:
    """
    Check if a directory exists.

    Args:
        directory_path: Path to the directory
    """
    logger.info(f"[IS_DIRECTORY_EXISTS TOOL] Checking if directory {directory_path} exists")
    is_directory_exists = Path(directory_path).exists()
    logger.info(f"[IS_DIRECTORY_EXISTS TOOL] Directory {directory_path} {'EXISTS' if is_directory_exists else 'DOES NOT EXIST'}")


@function_tool
def create_directory(directory_path: str) -> dict[str, str]:
    """
    Create a directory.

    Args:
        directory_path: Path to the directory
    """

    logger.info(f"[CREATE_DIRECTORY TOOL] Creating directory {directory_path}")

    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        logger.info(f"[CREATE_DIRECTORY TOOL] Directory {directory_path} created successfully")
        message = f"Directory {directory_path} created successfully"
        status = "success"
    except OSError as e:
        logger.error(f"[CREATE_DIRECTORY TOOL] Error creating directory {directory_path}: {e}")
        message = f"Error creating directory {directory_path}: {e}"
        status = "error"
    return {"message": message, "status": status}


@function_tool
def is_file_in_directory(file_path: str, directory_path: str) -> dict[str, bool]:
    """
    Check if a file resides in a directory.

    Args:
        file_path: Path to the file
        directory_path: Path to the directory
    """
    logger.info(f"[IS_FILE_IN_DIRECTORY TOOL] Checking if file {file_path} is in directory {directory_path}")
    is_file_in_directory = Path(file_path).parent.resolve() == Path(directory_path).resolve()
    logger.info(f"[IS_FILE_IN_DIRECTORY TOOL] File {file_path} is {'IN' if is_file_in_directory else 'NOT IN'} directory {directory_path}")
    return {"is_file_in_directory": is_file_in_directory}



code_review_max_attempts = {}
test_run_max_attempts = {}


@function_tool
def is_code_review_max_attempts_reached(unit_test_file_name: str) -> dict[str, str | int | bool]:
    """
    Check if the maximum number of code review attempts has been reached.
    """
    global code_review_max_attempts
    max_allowed_code_review_attempts = 2
    num_code_review_attempts = code_review_max_attempts.setdefault(unit_test_file_name, 0) + 1
    code_review_max_attempts[unit_test_file_name] = num_code_review_attempts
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
    global test_run_max_attempts
    max_allowed_test_run_attempts = 2
    num_test_run_attempts = test_run_max_attempts.setdefault(unit_test_file_name, 0) + 1
    test_run_max_attempts[unit_test_file_name] = num_test_run_attempts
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
def run_unit_test(unit_test_file_name: str, unit_test_file_content: str, image_id: str) -> dict[str, str]:
    """
    Run a unit test file by creating a container from the image, writing the test file, and running pytest.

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
        - stdout: The standard output of the unit test run operation. Here are the pytest unit test run results.
        - stderr: The standard error of the unit test run operation.
        - is_unexpected_error: Whether the unit test run operation encountered an unexpected error.
    """
    import shlex
    
    unit_test_file_path = f"/workspace/{unit_test_file_name}"
    logger.info(f"[UNIT TEST RUNNER TOOL] Running unit test file {unit_test_file_name} using image {image_id}")
    
    # Encode file content in base64 to safely pass through command line
    import base64
    encoded_content = base64.b64encode(unit_test_file_content.encode('utf-8')).decode('ascii')
    
    # Command to: decode base64, create file, activate venv, run pytest
    run_command = (
        f"bash -c '"
        f"cd /workspace && "
        f"echo {encoded_content} | base64 -d > {unit_test_file_name} && "
        f". .venv/bin/activate && "
        f"pytest {unit_test_file_name}"
        f"'"
    )
    
    docker_cmd = [
        "docker", "run",
        "--rm",  # Automatically remove container when it exits
        image_id,
        "sh", "-c", run_command
    ]
    
    logger.info(f"[UNIT TEST RUNNER TOOL] Executing: {' '.join(shlex.quote(str(arg)) for arg in docker_cmd)}")
    
    try:
        result = subprocess.run(
            docker_cmd,
            capture_output=True,
            text=True,
            check=True,
            encoding='utf-8'
        )
        # result object only when all tests pass, no failures are detected
        success_msg = (
            f"Successfully running unit test file. "
            f"args: {result.args}, returncode: {result.returncode}, "
            f"stdout: {result.stdout}, stderr: {result.stderr}"
        )
        logger.info(f"[UNIT TEST RUNNER TOOL] {success_msg}")
        return get_run_test_result(
            message=success_msg,
            status="success",
            unit_test_file_path=unit_test_file_path,
            returncode=result.returncode,
            command=result.args,
            stdout=result.stdout,
            stderr=result.stderr,
            is_unexpected_error=False
        )
    except subprocess.CalledProcessError as e:
        # In case tests run fails exception is raised
        error_msg = (
            f"Error running unit test file. "
            f"returncode: {e.returncode}, cmd: {e.cmd}, "
            f"stdout: {e.stdout}, stderr: {e.stderr}"
        )
        logger.error(f"[UNIT TEST RUNNER TOOL] {error_msg}")
        return get_run_test_result(
            message=error_msg,
            status="error",
            unit_test_file_path=unit_test_file_path,
            returncode=e.returncode,
            command=e.cmd,
            stdout=e.stdout,
            stderr=e.stderr,
            is_unexpected_error=False
        )
    except Exception as e:
        error_msg = f"Unexpected error running unit test file: {e}, error_type: {type(e).__name__}"
        logger.error(f"[UNIT TEST RUNNER TOOL] {error_msg}")
        return get_run_test_result(
            message=error_msg,
            status="error",
            unit_test_file_path=unit_test_file_path,
            returncode=None,
            command=None,
            stdout=None,
            stderr=None,
            is_unexpected_error=True
        )



@function_tool
def get_code_review_attempts(test_file_name: str) -> dict[str, str]:
    """
    Get the number of attempts to code review a given test file.

    Args:
        test_file_name: Name of the test file
    """
    number_of_attempts = code_review_tool_state.setdefault(test_file_name, 0) + 1
    logger.info(f"[CODE REVIEW TOOL] Number of code review attempts for test file {test_file_name} is {number_of_attempts}")

    return {"code_review_attempts": code_review_tool_state.get(test_file_name, 0)}




@function_tool
def create_docker_image(root_path: str) -> dict[str, str]:
    """
    Create a Docker image using a Python project root path by:
    1. Setting up and running a docker container (bind mounted to the python project root path) 
       and install the python project package (using pyproject.toml), pytest and pytest-mock in virtual environment
    2. Committing the container to an image
    3. Removing the container
    
    Args:
        root_path: python project root path (will be bind mounted to the docker container)
    Returns:
        A dictionary containing the image_name, image_id, and status.
    """
    logger.info(f"[DOCKER TOOL] Creating Docker image from project at {root_path}")
    
    container_id = None
    try:
        # Step 1: Setup and run container
        setup_result = run_docker_container(root_path)
        if setup_result["status"] != "success":
            return {
                "message": setup_result.get("message", "Failed to set up container"),
                "status": "error",
                "image_name": None,
                "image_id": None
            }
        container_id = setup_result["container_id"]
        
        # Step 2: Commit container to image
        commit_result = commit_docker_container(container_id)
        logger.info(f"[DOCKER TOOL] Commit container to image result: {commit_result}")
        if commit_result["status"] != "success":
            # Clean up container on commit failure
            remove_docker_container(container_id)
            return {
                "message": commit_result.get("message", "Failed to commit container to image"),
                "status": "error",
                "image_name": None,
                "image_id": None
            }
        image_name = commit_result["image_name"]
        image_id = commit_result["image_id"]
        
        # Step 3: Teardown container
        teardown_result = remove_docker_container(container_id)
        if teardown_result["status"] != "success":
            logger.warning(f"[DOCKER TOOL] Failed to remove container {container_id}, but image was created successfully")
        
        success_msg = f"Successfully created image {image_name} with pytest, pytest-mock and project package installed in /workspace/.venv"
        logger.info(f"[DOCKER TOOL] {success_msg}")
        
        return {
            "message": success_msg,
            "status": "success",
            "image_name": image_name,
            "image_id": image_id
        }
        
    except Exception as e:
        error_msg = f"[Unexpected error creating Docker image: {str(e)}"
        logger.error(f"[DOCKER TOOL] {error_msg}")
        
        # Try to clean up container if it was created
        if container_id:
            try:
                remove_docker_container(container_id)
            except:
                pass
        
        return {
            "message": error_msg,
            "status": "error",
            "image_name": None,
            "image_id": None
        }

@function_tool
def remove_docker_image(image_id: str) -> dict[str, str]:
    """
    Remove a Docker image.

    Args:
        image_id: The ID of the Docker image to remove
    Returns:
        A dictionary containing the status and message.
    """
    logger.info(f"[DOCKER TOOL] Removing Docker image {image_id}")

    try:
        remove_cmd = ["docker", "rmi", image_id]
        result = subprocess.run(
            remove_cmd,
            capture_output=True,
            text=True,
            check=True,
            encoding='utf-8'
        )
        success_msg = f"Successfully removed Docker image {image_id},\
            returncode: {result.returncode},\
            stdout: {result.stdout},\
            stderr: {result.stderr}"
        logger.info(f"[DOCKER TOOL] {success_msg}")
        return {"status": "success", "message": success_msg}
    except subprocess.CalledProcessError as e:
        error_msg = f"[Error removing Docker image. Error: {str(e)}, error_type: {type(e).__name__}"
        logger.error(f"[DOCKER TOOL] {error_msg}")
        return {"status": "error", "message": error_msg}
    except Exception as e:
        error_msg = f"[Unexpected error removing Docker image. Error: {str(e)}, error_type: {type(e).__name__}"
        logger.error(f"[DOCKER TOOL] {error_msg}")
        return {"status": "error", "message": error_msg}


# make utility function a function tool
build_project_structure_tree = function_tool(build_project_tree)