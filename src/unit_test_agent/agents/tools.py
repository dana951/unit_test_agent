"""Utility functions for AI agents."""

from agents import function_tool
from textwrap import dedent
from pathlib import Path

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
def get_test_file_name(file_path: str) -> dict[str, str]:
    """
    Derive test file name from the given file path.

    Args:
        file_path: Path to the file

    Returns:
        a dictionary with the test file name and the file path

    Raises:
        ValueError: If file_path is not a valid file
    """

    path = Path(file_path)

    # Check if it's really a file
    if not path.is_file():
        logger.error(f"Path is not a file: {file_path}")
        raise ValueError(f"Path is not a file: {file_path}")
        # ToDo - handle this error gracefully

    # Get the filename and append 'test_' prefix
    original_name = path.name
    test_name = f"test_{original_name}"

    logger.info(f"Derived test filename '{test_name}' from file '{file_path}'")

    return {"file_name": test_name, "file_path": file_path, "status": "success"}




# make utility function a function tool
build_project_structure_tree = function_tool(build_project_tree)