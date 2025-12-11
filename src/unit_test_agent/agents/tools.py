"""Utility functions for AI agents."""

from agents import function_tool
from textwrap import dedent
from pathlib import Path
import subprocess
import uuid

from ..utils import build_project_tree, get_run_test_result, add_suffix_to_filename
from ..logger import get_logger

logger = get_logger(__name__)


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

    # Dana delete this block ########################################################
    # file_path = add_suffix_to_filename(file_path)
    #########################################################

    with open(file_path, 'wt') as file:
        file.write(file_content)

    logger.info(f"[WRITE_FILE_CONTENT TOOL] File content written to {file_path}")
    return {"message": f"[WRITE_FILE_CONTENT TOOL] File content written to {file_path}", "status": "success"}


@function_tool
def is_directory_exists(directory_path: str) -> dict[str, bool]:
    """
    Check if a directory exists.

    Args:
        directory_path: Path to the directory
    """
    logger.info(f"Checking if directory {directory_path} exists")
    is_directory_exists = Path(directory_path).exists()
    logger.info(f"Directory {directory_path} is {'EXISTS' if is_directory_exists else 'DOES NOT EXIST'}")


@function_tool
def create_directory(directory_path: str) -> dict[str, str]:
    """
    Create a directory.

    Args:
        directory_path: Path to the directory
    """

    logger.info(f"Creating directory {directory_path}")

    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        logger.info(f"Directory {directory_path} created successfully")
        message = f"Directory {directory_path} created successfully"
        status = "success"
    except OSError as e:
        logger.error(f"Error creating directory {directory_path}: {e}")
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
    logger.info(f"Checking if file {file_path} is in directory {directory_path}")
    is_file_in_directory = Path(file_path).parent.resolve() == Path(directory_path).resolve()
    logger.info(f"File {file_path} is {'IN' if is_file_in_directory else 'NOT IN'} directory {directory_path}")
    return {"is_file_in_directory": is_file_in_directory}


@function_tool
def run_docker_container(root_path: str) -> dict[str, str]:
    """
    Run a docker container with Python and pytest, set up virtual environment,
    and install the python project dependencies in editable mode.
    The docker container will be bind mounted to the python project root path.

    Args:
        root_path: python project root path (will be bind mounted to the docker container)
    Returns:
        A dictionary containing the container ID, container name, root path, venv path, workspace path, and status.
    """
    import subprocess
    import shlex
    import time

    def _wait_for_container_ready(name: str, container_id: str, max_wait_time: float = 30, poll_interval: float = 0.5) -> bool:
        """Poll docker ps until the container is running or timeout occurs."""
        elapsed_time = 0.0
        logger.info(f"[DOCKER TOOL] Waiting for container {name} to be ready...")
        while elapsed_time < max_wait_time:
            check_cmd = ["docker", "ps", "--filter", f"name={name}", "--format", "{{.ID}}"]
            check_result = subprocess.run(check_cmd, capture_output=True, text=True)
            if check_result.stdout.strip():
                logger.info(f"[DOCKER TOOL] Container {name} is running (waited {elapsed_time:.1f}s)")
                return True
            time.sleep(poll_interval)
            elapsed_time += poll_interval

        logs_cmd = ["docker", "logs", name]
        logs_result = subprocess.run(logs_cmd, capture_output=True, text=True)
        error_msg = (
            f"[DOCKER TOOL] Container {name} failed to become ready within "
            f"{max_wait_time}s. Logs: {logs_result.stdout}"
        )
        logger.error(error_msg)
        return False

    container_name = f"ut_{str(uuid.uuid4())[:8]}"
    logger.info(f"[DOCKER TOOL] Running docker container {container_name}, bind mount root_path: {root_path}")
    
    # Resolve absolute path for bind mount
    root_path_abs = Path(root_path).resolve()
    
    # Verify root_path exists and contains pyproject.toml
    if not root_path_abs.exists():
        error_msg = f"[DOCKER TOOL] Root path {root_path_abs} does not exist"
        logger.error(error_msg)
        return {"message": error_msg, 
                "status": "error", 
                "container_id": None,
                "container_name": container_name}
    
    pyproject_path = root_path_abs / "pyproject.toml"
    if not pyproject_path.exists():
        error_msg = f"[DOCKER TOOL] pyproject.toml not found in {root_path_abs}"
        logger.error(error_msg)
        return {"message": error_msg, 
                "status": "error", 
                "container_id": None,
                "container_name": container_name}
    
    # Use official Python image (latest stable with pytest pre-installed or install it)
    # Using python:3.12-slim for smaller image size
    image_name = "python:3.12-slim"
    
    # Command to set up venv, activate it, and install project in editable mode
    # Using bash -c to chain commands properly
    # Create venv as .venv in workspace directory
    setup_command = (
        "bash -c '"
        "set -e && "
        "cd /workspace && "
        "python3 -m venv .venv && "
        ". .venv/bin/activate && "
        "pip install --upgrade pip && "
        "pip install pytest && "
        "pip install pytest-mock && "
        "pip install -e . && "
        "echo \"Container setup complete. Virtual environment at /workspace/.venv\" && "
        "while true; do sleep 1; done'"
    )
    
    try:
        # Build docker run command
        docker_cmd = [
            "docker", "run",
            "-d",  # Detached mode
            "--name", container_name,
            "-v", f"{root_path_abs}:/workspace",  # Bind mount project root
            "-w", "/workspace",  # Set working directory
            image_name,
            "sh", "-c", setup_command
        ]
        
        logger.info(f"[DOCKER TOOL] Executing: {' '.join(shlex.quote(str(arg)) for arg in docker_cmd)}")
        
       
        # Run docker container
        result = subprocess.run(
            docker_cmd,
            capture_output=True,
            text=True,
            check=True,
            encoding='utf-8'
        )
        container_id = result.stdout.strip()
        logger.info(f"[DOCKER TOOL] Docker container {container_name} started with ID: {container_id}")
       
        # Poll for container readiness using helper
        if not _wait_for_container_ready(container_name, container_id):
            return {"message": f"[DOCKER TOOL] Container {container_name} failed to become ready.",
                    "status": "error", 
                    "container_id": container_id,
                    "container_name": container_name}
        
        # Capture and log the container setup output
        logs_cmd = ["docker", "logs", container_name]
        logs_result = subprocess.run(logs_cmd, capture_output=True, text=True)
        if logs_result.stdout:
            logger.info(f"[DOCKER TOOL] Container setup output:\n{logs_result.stdout}")
        if logs_result.stderr:
            logger.info(f"[DOCKER TOOL] Container setup errors:\n{logs_result.stderr}")
        

        success_msg = (
            f"[DOCKER TOOL] Docker container {container_name} running successfully. "
            f"Python Project root path is bind mounted at /workspace, venv at /workspace/.venv"
        )
        logger.info(success_msg)
        
        return {
            "message": success_msg,
            "status": "success",
            "container_id": container_id,
            "container_name": container_name
        }
        
    except subprocess.CalledProcessError as e:
        error_msg = f"[DOCKER TOOL] Error running docker container: {e.stderr}"
        logger.error(error_msg)
        return {"message": error_msg, 
                "status": "error", 
                "container_id": None,
                "container_name": container_name}
    except FileNotFoundError:
        error_msg = "[DOCKER TOOL] Docker command not found. Please ensure Docker is installed and in PATH."
        logger.error(error_msg)
        return {"message": error_msg, 
                "status": "error", 
                "container_id": None,
                "container_name": container_name}
    except Exception as e:
        error_msg = f"[DOCKER TOOL] Unexpected error: {str(e)}"
        logger.error(error_msg)
        return {"message": error_msg, 
                "status": "error", 
                "container_id": None,
                "container_name": container_name}


@function_tool
def remove_docker_container(container_id: str, container_name: str) -> dict[str, str]:
    """
    Remove a docker container.

    Args:
        container_id: ID of the container
        container_name: Name of the container
    """
    logger.info(f"[DOCKER TOOL] Removing docker container {container_id}")
    try:    
        result = subprocess.run(["docker", "rm", "-f", container_id], capture_output=True, text=True)
        if result.returncode != 0:
            error_msg = f"[DOCKER TOOL] Error removing docker container: {result.stderr}"
            logger.error(error_msg)
            return {"message": error_msg, 
                    "status": "error", 
                    "container_id": container_id,
                    "container_name": container_name}
        logger.info(f"[DOCKER TOOL] Docker container {container_id} removed successfully")
        return {"message": f"Docker container {container_id} removed successfully", 
                "container_id": container_id,
                "container_name": container_name,
                "status": "success"}
    except subprocess.CalledProcessError as e:
        error_msg = f"[DOCKER TOOL] Error removing docker container: {e.stderr}"
        logger.error(error_msg)
        return {"message": error_msg, 
                "status": "error", 
                "container_id": container_id,
                "container_name": container_name}
    except Exception as e:
        error_msg = f"[DOCKER TOOL] Unexpected error: {str(e)}"
        logger.error(error_msg)
        return {"message": error_msg, 
                "status": "error", 
                "container_id": container_id,
                "container_name": container_name}


@function_tool
def run_unit_test(unit_test_file_path: str, container_id: str) -> dict[str, str]:
    """
    Run a unit test file.

    Args:
        unit_test_file_path: Path to the unit test file
        container_id: ID of the container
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
    
    p = Path(unit_test_file_path)
    relative_unit_test_file_path = f"{p.parent.name}/{p.name}"

    logger.info(f"[UNIT TEST RUNNER TOOL] Running unit test file {unit_test_file_path},\
         relative unit test file path inside the container: {relative_unit_test_file_path}")
    logger.info(f"[UNIT TEST RUNNER TOOL] Container ID: {container_id}")

    try:
        pytest_run_command = (
            "bash -c '"
            ". .venv/bin/activate && "
            f"pytest {relative_unit_test_file_path}"
            "'"
        )
        docker_cmd = [
            "docker", "exec", "-it", container_id,
            "sh", "-c", pytest_run_command
        ]
        result = subprocess.run(docker_cmd,\
            capture_output=True, text=True, check=True, encoding='utf-8')
        # result object only when all tests pass, no failures are detected, and in this case the result.returncode
        # so no need to check the result.returncode, bcause in case tests fails then no result object and CalledProcessError exception is raised.
        success_msg = f"[UNIT TEST RUNNER TOOL] Successfully running unit test file.\
            args: {result.args}, returncode: {result.returncode}, stdout: {result.stdout}, stderr: {result.stderr},\
                check_returncode: {result.check_returncode}"
        logger.info(success_msg)
        return get_run_test_result(message=success_msg,\
                                   status="success",\
                                   unit_test_file_path=unit_test_file_path,\
                                   returncode=result.returncode,\
                                   command=result.args,\
                                   stdout=result.stdout,\
                                   stderr=result.stderr,
                                   is_unexpected_error=False)
    except subprocess.CalledProcessError as e:
        # In case tests run fails exceptions is raised
        error_msg = (
            f"[UNIT TEST RUNNER TOOL] Error running unit test file. "
            f"returncode: {e.returncode} ,cmd: {e.cmd} ,stdout: {e.stdout} ,stderr: {e.stderr}"
        )
        logger.error(error_msg)
        return get_run_test_result(message=error_msg,\
                                   status="error",\
                                   unit_test_file_path=unit_test_file_path,\
                                   returncode=e.returncode,\
                                   command=e.cmd,\
                                   stdout=e.stdout,\
                                   stderr=e.stderr,
                                   is_unexpected_error=False)
    except Exception as e:
        error_msg = f"[UNIT TEST RUNNER TOOL] Unexpected error running unit test file: {e}, error_type: {type(e).__name__}"
        logger.error(error_msg)
        return get_run_test_result(message=error_msg,\
                                   status="error",\
                                   unit_test_file_path=unit_test_file_path,\
                                   returncode=None,\
                                   command=None,\
                                   stdout=None,\
                                   stderr=None,
                                   is_unexpected_error=True)

# make utility function a function tool
build_project_structure_tree = function_tool(build_project_tree)