from pathlib import Path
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

# Dana delete this function ########################################################
from pathlib import Path
import uuid

# def add_suffix_to_filename(file_path: str) -> str:
#     p = Path(file_path)
#     stem = p.stem                     # "file_name"
#     suffix = p.suffix                 # ".py"
#     short = str(uuid.uuid4())[:8]     # short random suffix
#     return f"{stem}_{short}{suffix}"

def add_suffix_to_filename(file_path: str) -> str:
    p = Path(file_path)
    stem = p.stem                     # "file_name"
    suffix = p.suffix                 # ".py"
    short = str(uuid.uuid4())[:8]     # short random suffix
    new_name = f"{stem}_{short}{suffix}"
    return str(p.parent / new_name)    # "/path/to/direct_parent/file_name_<uuid>.py"
########################################################