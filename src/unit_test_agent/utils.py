import json
import os
import uuid
from pathlib import Path
from typing import Any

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
    """Verify that the required environment variables exist.
    
    Required environment variables:
    - UNIT_TEST_GENERATOR_PROVIDER: Provider name
    - UNIT_TEST_GENERATOR_MODEL: Model identifier
    - UNIT_TEST_GENERATOR_API_KEY: API key for the provider
    - UNIT_TEST_GENERATOR_BASE_URL: Base URL (required for non-OpenAI providers only)
    
    - CODE_REVIEWER_PROVIDER: Provider name
    - CODE_REVIEWER_MODEL: Model identifier
    - CODE_REVIEWER_API_KEY: API key for the provider
    - CODE_REVIEWER_BASE_URL: Base URL (required for non-OpenAI providers only)
    
    Optional environment variables (if SUPPORTING_AGENTS_PROVIDER is set, all are required):
    - SUPPORTING_AGENTS_PROVIDER: Provider name for supporting agents
    - SUPPORTING_AGENTS_MODEL: Model identifier for supporting agents
    - SUPPORTING_AGENTS_API_KEY: API key for the provider
    - SUPPORTING_AGENTS_BASE_URL: Base URL (required for non-OpenAI providers only)
    
    If SUPPORTING_AGENTS_PROVIDER is not set, supporting agents will use UNIT_TEST_GENERATOR configuration.
    """
    missing_vars = []
    
    # Check Unit Test Generator configuration
    unit_test_provider = os.getenv("UNIT_TEST_GENERATOR_PROVIDER")
    if not unit_test_provider:
        missing_vars.append("UNIT_TEST_GENERATOR_PROVIDER")
    else:
        unit_test_model = os.getenv("UNIT_TEST_GENERATOR_MODEL")
        unit_test_api_key = os.getenv("UNIT_TEST_GENERATOR_API_KEY")
        unit_test_base_url = os.getenv("UNIT_TEST_GENERATOR_BASE_URL")
        
        if not unit_test_model:
            missing_vars.append("UNIT_TEST_GENERATOR_MODEL")
        if not unit_test_api_key:
            missing_vars.append("UNIT_TEST_GENERATOR_API_KEY")
        # Base URL is required for non-OpenAI providers
        if unit_test_provider.lower() != "openai" and not unit_test_base_url:
            missing_vars.append("UNIT_TEST_GENERATOR_BASE_URL")
    
    # Check Code Reviewer configuration
    code_review_provider = os.getenv("CODE_REVIEWER_PROVIDER")
    if not code_review_provider:
        missing_vars.append("CODE_REVIEWER_PROVIDER")
    else:
        code_review_model = os.getenv("CODE_REVIEWER_MODEL")
        code_review_api_key = os.getenv("CODE_REVIEWER_API_KEY")
        code_review_base_url = os.getenv("CODE_REVIEWER_BASE_URL")
        
        if not code_review_model:
            missing_vars.append("CODE_REVIEWER_MODEL")
        if not code_review_api_key:
            missing_vars.append("CODE_REVIEWER_API_KEY")
        # Base URL is required for non-OpenAI providers
        if code_review_provider.lower() != "openai" and not code_review_base_url:
            missing_vars.append("CODE_REVIEWER_BASE_URL")
    
    # Check Supporting Agents configuration (optional - only if SUPPORTING_AGENTS_PROVIDER is set)
    supporting_agents_provider = os.getenv("SUPPORTING_AGENTS_PROVIDER")
    if supporting_agents_provider:
        supporting_agents_model = os.getenv("SUPPORTING_AGENTS_MODEL")
        supporting_agents_api_key = os.getenv("SUPPORTING_AGENTS_API_KEY")
        supporting_agents_base_url = os.getenv("SUPPORTING_AGENTS_BASE_URL")
        
        if not supporting_agents_model:
            missing_vars.append("SUPPORTING_AGENTS_MODEL")
        if not supporting_agents_api_key:
            missing_vars.append("SUPPORTING_AGENTS_API_KEY")
        # Base URL is required for non-OpenAI providers
        if supporting_agents_provider.lower() != "openai" and not supporting_agents_base_url:
            missing_vars.append("SUPPORTING_AGENTS_BASE_URL")
    
    if missing_vars:
        message = f"Error: Missing Required Environment Variables: {', '.join(missing_vars)}"
        return False, message
    
    return True, ""


def set_openai_api_key_if_needed() -> None:
    """Set OPENAI_API_KEY environment variable if any configuration uses OpenAI provider.

    This function finds the first agent configuration that uses OpenAI as the provider
    and sets OPENAI_API_KEY from its corresponding API key configuration.

    The OPENAI_API_KEY is required when using OpenAI provider because the OpenAI SDK
    expects this environment variable when a model string is passed directly.

    Priority order: Unit Test Generator -> Code Reviewer -> Supporting Agents

    Note: This function assumes env vars have been verified by verify_env_vars_exist().
    """
    # Check Unit Test Generator (first priority)
    unit_test_provider = os.getenv("UNIT_TEST_GENERATOR_PROVIDER")
    if unit_test_provider.lower() == "openai":
        api_key = os.getenv("UNIT_TEST_GENERATOR_API_KEY")
        os.environ["OPENAI_API_KEY"] = api_key
        logger.info("[OPENAI_API_KEY] Set OPENAI_API_KEY from UNIT_TEST_GENERATOR_API_KEY")
        return

    # Check Code Reviewer (second priority)
    code_review_provider = os.getenv("CODE_REVIEWER_PROVIDER")
    if code_review_provider.lower() == "openai":
        api_key = os.getenv("CODE_REVIEWER_API_KEY")
        os.environ["OPENAI_API_KEY"] = api_key
        logger.info("[OPENAI_API_KEY] Set OPENAI_API_KEY from CODE_REVIEWER_API_KEY")
        return

    # Check Supporting Agents (third priority)
    supporting_agents_provider = os.getenv("SUPPORTING_AGENTS_PROVIDER")
    if supporting_agents_provider.lower() == "openai":
        api_key = os.getenv("SUPPORTING_AGENTS_API_KEY")
        os.environ["OPENAI_API_KEY"] = api_key
        logger.info("[OPENAI_API_KEY] Set OPENAI_API_KEY from SUPPORTING_AGENTS_API_KEY")
        return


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


def to_pretty_json(data: Any, indent: int = 2) -> str:
    """
    Safely convert an object or JSON string to a pretty-printed JSON string.

    - If `data` is a JSON-serializable object, it is dumped with the given indent.
    - If `data` is a string containing valid JSON, it is parsed and re-dumped with the given indent.
    - If `data` is a plain string that is not valid JSON, it is returned unchanged.
    """
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
        except json.JSONDecodeError:
            # Not a JSON string – return as-is
            return data
        return json.dumps(parsed, indent=indent)

    return json.dumps(data, indent=indent)