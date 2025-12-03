"""Utility functions for AI agents."""

from agents import function_tool
from pathlib import Path
from textwrap import dedent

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


@function_tool
def build_project_structure_tree(root_path: str) -> dict | None:
        """Build a nested dictionary representing the python project tree structure

        Args:
            root_path: Root directory of the python project (python Project Root Path)

        Returns:
            Nested dictionary representing the python project tree structure
        """
        root = Path(root_path)
        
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