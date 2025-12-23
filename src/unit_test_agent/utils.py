import os
import uuid
from pathlib import Path

from docker.errors import DockerException

from .logger import get_logger

from .services.docker_client import DockerClient

logger = get_logger(__name__)


DEFAULT_PYTHON_IMAGE = "python:3.12-alpine3.23"
DEFAULT_PYTEST_VERSION = "9.0.2"
DEFAULT_PYTEST_MOCK_VERSION = "3.15.1"
DEFAULT_UV_VERSION = "0.9.18"
DOCKER_BASE_URL = "unix:///var/run/docker.sock"
BIND_MOUNT_CONTAINER_PATH = "/project_root"
DOCKERFILE_NAME = "Dockerfile.unit-test"
WORKING_DIR = "/workspace"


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


def verify_pyproject_toml(root_path: Path) -> tuple[bool, str | None]:
    """
    Validate that pyproject.toml exist in root path.
    
    Args:
        root_path: Absolute path to the project root directory.
        
    Returns:
        Tuple of (is_exist, error_message). If exist, error_message is None.
    """    
    pyproject_path = Path(root_path).resolve() / "pyproject.toml"
    if not pyproject_path.exists():
        error_msg = f"Error: Missing Required File: `pyproject.toml` (not found in {root_path})"
        return False, error_msg
    
    return True, None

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


def create_unit_test_image(root_path: str) -> dict[str, str]:
    """
    Create a Docker image which will be used to run generated unit tests.

    Steps:
    1. Building a base image from Dockerfile (DOCKERFILE_NAME) with pytest, pytest-mock, uv and entrypoint.sh script
    2. Running a container from the base image with bind mount from the python project root path (root_path) 
       into /project_root in the container and install the project package (using pyproject.toml)
    3. Committing the container to an image which will be used to run generated unit tests
    4. Removing the container
    5. Removing the base image

    Args:
        root_path: python project root path (will be bind mounted to the docker container)
                   This python project is the project for which we are generating unit tests for.
    Returns:
        A dictionary containing the image_name, image_id, message and status.
    """
    project_root = Path(root_path).resolve()
    dockerfile = Path(__file__).parent / DOCKERFILE_NAME

    base_image = None
    base_container = None
    unit_test_image_id = None

    with DockerClient() as dc:
        try:
            base_image_name = f"unit-test-base:{uuid.uuid4().hex[:12]}"

            base_image = dc.build_image(
                            dockerfile=dockerfile,
                            base_image=DEFAULT_PYTHON_IMAGE,
                            buildargs={
                                "PYTEST_VERSION": DEFAULT_PYTEST_VERSION,
                                "PYTEST_MOCK_VERSION": DEFAULT_PYTEST_MOCK_VERSION,
                                "UV_VERSION": DEFAULT_UV_VERSION
                            },
                            tag=base_image_name
                        )

            base_container_name = f"ut_base_{uuid.uuid4().hex[:8]}"
            base_container = dc.run_container(
                image=base_image_name,
                container_name=base_container_name,
                volumes={
                    str(project_root): {
                        "bind": BIND_MOUNT_CONTAINER_PATH,
                        "mode": "rw",
                    }
                },
                remove=True
            )

            unit_test_image_name = f"unit-test-agent:{base_container.id[:12]}"
            unit_test_image_id = dc.commit_container(base_container, unit_test_image_name)
            return {
                "status": "success",
                "message": f"Successfully created image {unit_test_image_name}",
                "unit_test_image_name": unit_test_image_name,
                "unit_test_image_id": unit_test_image_id,
                "base_image_name": base_image_name,
                "base_image_id": base_image.id,
            }

        except DockerException as e:
            error_msg = f"Failed to create Docker image. Reason: {str(e)}"
            logger.error(f"[DOCKER TOOL] {error_msg}")
            return {
                "status": "error",
                "message": error_msg,
                "unit_test_image_name": unit_test_image_name if unit_test_image_id is not None else None,
                "unit_test_image_id": unit_test_image_id if unit_test_image_id is not None else None,
                "base_image_name": base_image_name if base_image is not None else None,
                "base_image_id": base_image.id if base_image is not None else None,
            }
        finally:
            if base_container:
                dc.remove_container(base_container.id, force=True)


def remove_docker_image(image_id: str) -> None:
    """
    Remove a Docker image.

    Args:
        image_id: The ID of the Docker image to remove
    """
    with DockerClient() as dc:
        dc.remove_image(image_id)