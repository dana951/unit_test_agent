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

@function_tool
def build_project_structure_text(root_path: str) -> str:
    """
    Build a text representation of the project structure showing all .py files and directories.
    
    Args:
        root_path: Root directory of the project
        
    Returns:
        Text representation of the project structure
    """
    root = Path(root_path).resolve()
    lines = []
    
    logger.info(f"Building project structure text for {root_path}")

    def add_node(path: Path, prefix: str = "", is_last: bool = True):
        """Recursively add nodes to the structure."""
        # Skip hidden and cache directories
        if path.name.startswith('.') or path.name in ['__pycache__', 'venv', 'dist', 'build']:
            logger.info(f"Skipping hidden or cache directory: {path.name}")
            return
        
        # Add current node
        if path.is_file():
            if path.suffix == '.py':
                marker = "└── " if is_last else "├── "
                rel_path = path.relative_to(root)
                lines.append(f"{prefix}{marker}{path.name} ({rel_path})")
        else:
            marker = "└── " if is_last else "├── "
            rel_path = path.relative_to(root) if path != root else "."
            lines.append(f"{prefix}{marker}{path.name}/ ({rel_path})")
            
            # Add children
            try:
                children = sorted(
                    [p for p in path.iterdir() 
                     if not p.name.startswith('.') and p.name not in ['__pycache__', '.git', '.venv', 'venv']],
                    key=lambda x: (not x.is_dir(), x.name.lower())
                )
                
                for i, child in enumerate(children):
                    is_last_child = (i == len(children) - 1)
                    extension = "    " if is_last else "│   "
                    add_node(child, prefix + extension, is_last_child)
            except PermissionError:
                pass
    
    # Start with root
    lines.append(f"Project Root: {root}")
    lines.append("")
    lines.append("Structure:")
    
    # Add all .py files and directories
    try:
        children = sorted(
            [p for p in root.iterdir() 
             if not p.name.startswith('.') and p.name not in ['__pycache__', '.git', '.venv', 'venv']],
            key=lambda x: (not x.is_dir(), x.name.lower())
        )
        
        for i, child in enumerate(children):
            is_last = (i == len(children) - 1)
            add_node(child, "", is_last)
    except PermissionError as e:
        return f"Permission error while building project structure text for {root_path}: {e}"
    
    logger.info(f"Project structure text built successfully for {root_path}")
    logger.info(f"Project structure : {'\n'.join(lines)}")
    return "\n".join(lines)

