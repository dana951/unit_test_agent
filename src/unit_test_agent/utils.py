from pathlib import Path
import uuid
import os

from .logger import get_logger

logger = get_logger(__name__)

def has_python_files(path: Path) -> bool:
        """Check if a directory contains any .py files (recursively)."""
        if path.is_file():
            return path.suffix == '.py'
        
        try:
            for item in path.iterdir():
                if item.name.startswith('.') or item.name == '__pycache__':
                    continue
                if item.is_file() and item.suffix == '.py':
                    return True
                if item.is_dir() and has_python_files(item):
                    return True
        except PermissionError:
            pass
        return False


def build_project_tree(root_path: str) -> dict | None:
        """Build a nested dictionary representing the python project tree structure

        Args:
            root_path: Root directory of the python project (python Project Root Path)

        Returns:
            Nested dictionary representing the python project tree structure
        """
        root = Path(root_path)
        
        logger.debug(f"Building project tree for {root_path}")
        
        def build_node(path: Path) -> dict | None:
            # Skip hidden files/folders and __pycache__
            if path.name.startswith('.') or path.name == '__pycache__':
                return None
                
            # For files, only include .py files
            if path.is_file():
                if path.suffix == '.py':
                    return {
                        "name": path.name,
                        "path": str(path),
                        "is_dir": False,
                        "children": []
                    }
                return None
            
            # For directories, only include if they contain .py files
            if path.is_dir():
                if not has_python_files(path):
                    return None
                    
                node = {
                    "name": path.name or str(path),
                    "path": str(path),
                    "is_dir": True,
                    "children": []
                }
                
                try:
                    children = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
                    for child in children:
                        child_node = build_node(child)
                        if child_node:
                            node["children"].append(child_node)
                except PermissionError as e:
                    logger.error(f"Permission error while building project structure for {path}: {e}")
                    
                
                return node
            
            return None
        
        return build_node(root)


def get_run_test_result(message: str,\
                        status: str,\
                        unit_test_file_path: str,\
                        returncode: int,\
                        command: list[str] | None,\
                        stdout: str | None,\
                        stderr: str | None,\
                        is_unexpected_error: bool = False) -> dict[str, str]:
    """
    Get the result of the unit test run.
    """
    return {"message": message, 
            "status": status, 
            "unit_test_file_path": unit_test_file_path,
            "returncode": returncode, 
            "command": command,
            "stdout": stdout,
            "stderr": stderr,
            "is_unexpected_error": is_unexpected_error
            }


def run_docker_container(root_path: str) -> dict[str, str]:
    """
    Helper function to set up and run a Docker container with Python project setup.
    
    Args:
        root_path: python project root path (will be bind mounted to the docker container)
    Returns:
        Dictionary with container_id, container_name, and status. On error, status="error" and container_id=None.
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
    logger.info(f"[DOCKER TOOL] Setting up container {container_name} from root_path: {root_path}")
    
    # Resolve absolute path for bind mount
    root_path_abs = Path(root_path).resolve()
    
    # Verify root_path exists and contains pyproject.toml
    if not root_path_abs.exists():
        error_msg = f"[DOCKER TOOL] Root path {root_path_abs} does not exist"
        logger.error(error_msg)
        return {"status": "error", "container_id": None, "container_name": container_name, "message": error_msg}
    
    pyproject_path = root_path_abs / "pyproject.toml"
    if not pyproject_path.exists():
        error_msg = f"[DOCKER TOOL] pyproject.toml not found in {root_path_abs}"
        logger.error(error_msg)
        return {"status": "error", "container_id": None, "container_name": container_name, "message": error_msg}
    
    # Use official Python image
    image_name = "python:3.12-slim"
    
    # Command to set up venv, activate it, and install project in editable mode
    setup_command = (
        "bash -c '"
        "set -e && "
        "cd /workspace && "
        "python3 -m venv .venv && "
        ". .venv/bin/activate && "
        "pip install --upgrade pip && "
        "pip install pytest && "
        "pip install pytest-mock && "
        "pip install /python_root && "
        "echo \"Container setup complete. Virtual environment at /workspace/.venv\" && "
        "while true; do sleep 1; done'"
    )
    
    try:
        # Build docker run command
        docker_cmd = [
            "docker", "run",
            "-d",  # Detached mode
            "--name", container_name,
            "-v", f"{root_path_abs}:/python_root",  # Bind mount project root
            "-w", "/workspace",  # Set working directory
            image_name,
            "sh", "-c", setup_command
        ]
        
        logger.info(f"[DOCKER TOOL] Executing: {' '.join(shlex.quote(str(arg)) for arg in docker_cmd)}")
        result = subprocess.run(
            docker_cmd,
            capture_output=True,
            text=True,
            check=True
        )
        container_id = result.stdout.strip()
        
       
        # Dana - ToDo - verify the container not imiidiatly exist and then it seems as if container is running but not ready
        # when we check just before it immidiatly exit
        logger.info(f"[DOCKER TOOL] *****DANA - PUT sleep 15 seconds to verify the container is ready - ToDo Remove this")
        import time
        time.sleep(15)
        # Wait for container to be ready
        if not _wait_for_container_ready(container_name, container_id):
            return {
                "status": "error",
                "container_id": container_id,
                "container_name": container_name,
                "message": f"Container {container_name} failed to become ready"
            }
        
        # Wait a bit more for setup to complete
        
        logger.info(f"[DOCKER TOOL] Docker container {container_name} started with ID: {container_id},\
             returncode: {result.returncode}, stdout: {result.stdout}, stderr: {result.stderr}")

        return {
            "status": "success",
            "container_id": container_id,
            "container_name": container_name,
            "message": f"Container {container_name} set up successfully"
        }
        
    except subprocess.CalledProcessError as e:
        error_msg = f"[DOCKER TOOL] Error running docker container: {e.stderr}"
        logger.error(error_msg)
        return {"status": "error", "container_id": None, "container_name": container_name, "message": error_msg}
    except FileNotFoundError:
        error_msg = "[DOCKER TOOL] Docker command not found. Please ensure Docker is installed and in PATH."
        logger.error(error_msg)
        return {"status": "error", "container_id": None, "container_name": container_name, "message": error_msg}
    except Exception as e:
        error_msg = f"[DOCKER TOOL] Unexpected error setting up container: {str(e)}"
        logger.error(error_msg)
        return {"status": "error", "container_id": None, "container_name": container_name, "message": error_msg}


def commit_docker_container(container_id: str) -> dict[str, str]:
    """
    Helper function to commit a container to a Docker image.
    
    Args:
        container_id: ID of the container to commit
    Returns:
        Dictionary with image_name, image_id, and status. On error, status="error" and image_name/image_id=None.
    """
    import subprocess
    
    # docker commit [OPTIONS] CONTAINER [REPOSITORY[:TAG]]
    image_tag = container_id[:12]
    image_name = f"unit-test-agent:{image_tag}"
    commit_cmd = ["docker", "commit", container_id, image_name]
    
    logger.info(f"[DOCKER TOOL] Committing container {container_id} to image {image_name}")
    
    try:
        result = subprocess.run(
            commit_cmd,
            capture_output=True,
            text=True,
            check=True
        )
        image_id = result.stdout.strip()
        logger.info(f"[DOCKER TOOL] Created image {image_name} with ID: {image_id}")
        
        return {
            "status": "success",
            "image_name": image_name,
            "image_id": image_id,
            "message": f"Image {image_name} created successfully"
        }
    except subprocess.CalledProcessError as e:
        error_msg = f"[DOCKER TOOL] Error committing container: {e.stderr}"
        logger.error(error_msg)
        return {"status": "error", "image_name": None, "image_id": None, "message": error_msg}
    except FileNotFoundError:
        error_msg = "[DOCKER TOOL] Docker command not found. Please ensure Docker is installed and in PATH."
        logger.error(error_msg)
        return {"status": "error", "image_name": None, "image_id": None, "message": error_msg}
    except Exception as e:
        error_msg = f"[DOCKER TOOL] Unexpected error committing container: {str(e)}"
        logger.error(error_msg)
        return {"status": "error", "image_name": None, "image_id": None, "message": error_msg}


def verify_env_vars_exist() -> tuple[bool, str]:
    """Verify that the required environment variables exist."""

    message = ""
    unit_test_provider = os.getenv("UNIT_TEST_LLM_PROVIDER")
    code_review_provider = os.getenv("CODE_REVIEW_LLM_PROVIDER")

    if not unit_test_provider or not code_review_provider:
        message = f"Error: Missing Required Environment Variables: UNIT_TEST_LLM_PROVIDER and/or CODE_REVIEW_LLM_PROVIDER"
        return False, message

    for provider in [unit_test_provider, code_review_provider]:
        provider_upper = provider.upper() if provider.upper() != 'GOOGLE' else 'GEMINI'
        model = os.getenv(f"{provider_upper}_MODEL")
        if not model:
            message = f"Error: Missing Required Environment Variable: {provider_upper}_MODEL"
            return False, message
        base_url = os.getenv(f"{provider_upper}_BASE_URL")
        api_key = os.getenv(f"{provider_upper}_API_KEY")
        if not api_key:
            message = f"Error: Missing Required Environment Variable: {provider_upper}_API_KEY"
            return False, message
        # For OpenAi Provider we don't need base_url
        if not base_url and not provider.lower() == "openai":
            message = f"Error: Missing Required Environment Variable: {provider_upper}_BASE_URL"
            return False, message
    return True, message

def remove_docker_container(container_id: str) -> dict[str, str]:
    """
    Helper function to remove a Docker container.
    
    Args:
        container_id: ID of the container to remove
    Returns:
        Dictionary with status and message
    """
    import subprocess
    
    logger.info(f"[DOCKER TOOL] Removing container {container_id}")
    
    try:
        remove_cmd = ["docker", "rm", "-f", container_id]
        result = subprocess.run(
            remove_cmd,
            capture_output=True,
            text=True,
            check=True
        )
        logger.info(f"[DOCKER TOOL] Container {container_id} removed successfully")
        return {
            "status": "success",
            "message": f"Container {container_id} removed successfully"
        }
    except subprocess.CalledProcessError as e:
        error_msg = f"[DOCKER TOOL] Error removing container: {e.stderr}"
        logger.error(error_msg)
        return {"status": "error", "message": error_msg}
    except FileNotFoundError:
        error_msg = "[DOCKER TOOL] Docker command not found. Please ensure Docker is installed and in PATH."
        logger.error(error_msg)
        return {"status": "error", "message": error_msg}
    except Exception as e:
        error_msg = f"[DOCKER TOOL] Unexpected error removing container: {str(e)}"
        logger.error(error_msg)
        return {"status": "error", "message": error_msg}