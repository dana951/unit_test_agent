"""Utility functions for AI agents."""

from agents import function_tool
from pathlib import Path
from textwrap import dedent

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

# make utility function a function tool
build_project_structure_tree = function_tool(build_project_tree)