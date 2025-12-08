"""Utility functions for AI agents."""

from agents import function_tool
from textwrap import dedent
from pathlib import Path
import subprocess
import uuid

from ..utils import build_project_tree
from ..logger import get_logger

logger = get_logger(__name__)

@function_tool
def read_file_content(file_path: str) -> str:
    """
    Read the content of a file.
    
    Args:
        file_path: Path to the file
    """
    with open(file_path, 'rt') as file:
        file_content = file.read()
        return dedent(f"""
        ```python
        {file_content}
        ```
        """)

@function_tool
def write_file_content(file_path: str, file_content: str) -> None:
    """
    Write the content of a file.

    Args:
        file_path: Path to the file
        file_content: Content to write to the file
    """
    logger.info(f"Writing file content to {file_path}")

    with open(file_path, 'wt') as file:
        file.write(file_content)

    logger.info(f"File content written to {file_path}")
    return {"message": f"File content written to {file_path}", "status": "success"}


@function_tool
def is_directory_exists(directory_path: str) -> dict[str, bool]:
    """
    Check if a directory exists.

    Args:
        directory_path: Path to the directory
    """
    logger.info(f"Checking if directory {directory_path} exists")
    return {"is_directory_exists": Path(directory_path).exists()}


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
    and install the project in editable mode.

    Args:
        root_path: Path to the Python project root (will be bind mounted)
    """
    import subprocess
    import shlex
    import time
    
    container_name = f"ut_agent_{uuid.uuid4()}"
    logger.info(f"[DOCKER TOOL] Running docker container {container_name}, bind mount root_path: {root_path}")
    
    # Resolve absolute path for bind mount
    root_path_abs = Path(root_path).resolve()
    
    # Verify root_path exists and contains pyproject.toml
    if not root_path_abs.exists():
        error_msg = f"[DOCKER TOOL] Root path {root_path_abs} does not exist"
        logger.error(error_msg)
        return {"message": error_msg, "status": "error", "container_id": None}
    
    pyproject_path = root_path_abs / "pyproject.toml"
    if not pyproject_path.exists():
        error_msg = f"[DOCKER TOOL] pyproject.toml not found in {root_path_abs}"
        logger.error(error_msg)
        return {"message": error_msg, "status": "error", "container_id": None}
    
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
            check=True
        )
        container_id = result.stdout.strip()
        logger.info(f"[DOCKER TOOL] Docker container {container_name} started with ID: {container_id}")
       
        # Wait a moment for container to initialize, then check if it's running
        time.sleep(2)
        
        # Capture and log the container setup output
        logs_cmd = ["docker", "logs", container_name]
        logs_result = subprocess.run(logs_cmd, capture_output=True, text=True)
        if logs_result.stdout:
            logger.info(f"[DOCKER TOOL] Container setup output:\n{logs_result.stdout}")
        if logs_result.stderr:
            logger.info(f"[DOCKER TOOL] Container setup errors:\n{logs_result.stderr}")
        
        # Verify container is running
        check_cmd = ["docker", "ps", "--filter", f"name={container_name}", "--format", "{{.ID}}"]
        check_result = subprocess.run(check_cmd, capture_output=True, text=True)
        
        if not check_result.stdout.strip():
            # Container might have failed, check logs
            logs_cmd = ["docker", "logs", container_name]
            logs_result = subprocess.run(logs_cmd, capture_output=True, text=True)
            error_msg = f"[DOCKER TOOL] Container {container_name} failed to start. Logs: {logs_result.stdout}"
            logger.error(error_msg)
            return {"message": error_msg, "status": "error", "container_id": container_id}
        
        success_msg = (
            f"[DOCKER TOOL] Docker container {container_name} running successfully. "
            f"Project mounted at /workspace, venv at /workspace/.venv"
        )
        logger.info(success_msg)
        
        return {
            "message": success_msg,
            "container_id": container_id,
            "container_name": container_name,
            "root_path": str(root_path_abs),
            "status": "success",
            "venv_path": "/workspace/.venv",
            "workspace_path": "/workspace"
        }
        
    except subprocess.CalledProcessError as e:
        error_msg = f"[DOCKER TOOL] Error running docker container: {e.stderr}"
        logger.error(error_msg)
        return {"message": error_msg, "status": "error", "container_id": None}
    except FileNotFoundError:
        error_msg = "[DOCKER TOOL] Docker command not found. Please ensure Docker is installed and in PATH."
        logger.error(error_msg)
        return {"message": error_msg, "status": "error", "container_id": None}
    except Exception as e:
        error_msg = f"[DOCKER TOOL] Unexpected error: {str(e)}"
        logger.error(error_msg)
        return {"message": error_msg, "status": "error", "container_id": None}


@function_tool
def remove_docker_container(container_id: str) -> dict[str, str]:
    """
    Remove a docker container.

    Args:
        container_id: ID of the container
    """
    logger.info(f"[DOCKER TOOL] Removing docker container {container_id}")
    try:    
        result = subprocess.run(["docker", "rm", "-f", container_id], capture_output=True, text=True)
        if result.returncode != 0:
            error_msg = f"[DOCKER TOOL] Error removing docker container: {result.stderr}"
            logger.error(error_msg)
            return {"message": error_msg, "status": "error", "container_id": container_id}
        logger.info(f"[DOCKER TOOL] Docker container {container_id} removed successfully")
        return {"message": f"Docker container {container_id} removed successfully", 
        "container_id": container_id, "status": "success"}
    except subprocess.CalledProcessError as e:
        error_msg = f"[DOCKER TOOL] Error removing docker container: {e.stderr}"
        logger.error(error_msg)
        return {"message": error_msg, "status": "error", "container_id": container_id}
    except Exception as e:
        error_msg = f"[DOCKER TOOL] Unexpected error: {str(e)}"
        logger.error(error_msg)
        return {"message": error_msg, "status": "error", "container_id": container_id}

# make utility function a function tool
build_project_structure_tree = function_tool(build_project_tree)