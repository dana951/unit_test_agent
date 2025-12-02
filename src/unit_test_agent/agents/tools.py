"""Utility functions for AI agents."""

from agents import function_tool
from pathlib import Path


# Dana note - in the User promot we will need to tell the agent what root_path is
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
    
    def add_node(path: Path, prefix: str = "", is_last: bool = True):
        """Recursively add nodes to the structure."""
        # Skip hidden and cache directories
        if path.name.startswith('.') or path.name in ['__pycache__', '.git', '.venv', 'venv']:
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
    except PermissionError:
        pass
    
    return "\n".join(lines)

