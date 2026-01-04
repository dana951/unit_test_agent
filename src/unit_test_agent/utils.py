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



def build_project_tree(root_path: str) -> dict | None:
    """Build a nested dictionary representing the python project tree structure

    Args:
        root_path: Root directory of the python project (python Project Root Path)
    Returns:
        A nested dictionary representing the python project tree structure
    """
    root = Path(root_path)
    exclude = {"__pycache__", "__init__.py", "build", "dist", "tests"}

    def build_node(path: Path) -> dict | None:
        if path.name.startswith('.') or path.name in exclude:
            return None

        # 1. Handle Files
        if path.is_file():
            return {
                "name": path.name,
                "path": str(path),
                "is_dir": False,
                "children": []
            } if path.suffix == '.py' else None

        # 2. Handle Directories
        if path.is_dir():
            children = []
            try:
                # Sort: Directories first, then alphabetically
                items = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
                for item in items:
                    child = build_node(item)
                    if child:
                        children.append(child)
            except PermissionError:
                return None

            # Only return the directory if it actually contains something
            if children:
                return {
                    "name": path.name or str(path),
                    "path": str(path),
                    "is_dir": True,
                    "children": children
                }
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
                remove=False,
                detach=True
            )

            logger.info(f"Waiting for container '{base_container.name}' " \
                        f"[image: {base_image_name}] to finish installing the project package (uv pip install /project_root) ...")

            # Wait for the container to finish and get the exit code
            # wait() returns a dict, typically {'StatusCode': <int>}
            wait_result = base_container.wait()
            exit_code = wait_result.get('StatusCode')

            # Get the container logs
            logs_bytes = base_container.logs()
            logs_str = logs_bytes.decode('utf-8')

            logger.info(f"Execution in container '{base_container.name}' [image: {base_image_name}] finished with exit code: {exit_code}")
            # ToDo - make this debug level
            logger.info(f"Container '{base_container.name}' [image: {base_image_name}] logs:\n{logs_str}")
            # If the exit code is not 0, then
            # Do not commit the container to an image and raise an error
            if exit_code != 0:
                raise DockerException(f"Failed to install the project package in container: \
                     '{base_container.name}' [image: {base_image_name}]. Exit code: {exit_code}, logs: {logs_str}")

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
            logger.error(f"[DOCKER] {error_msg}")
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


def pritty_print(message: str) -> None:
    """
    Pretty print a message.

    Args:
        message: The message to pretty print
    """
    logger.info("=" * 80)
    logger.info(message)
    logger.info("=" * 80)