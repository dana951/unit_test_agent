"""Module for determining correct import paths using LLM analysis."""

import json
from pathlib import Path
from typing import List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from agents import Agent, Runner, trace, gen_trace_id
from textwrap import dedent
from .logger import get_logger

load_dotenv(override=True)

logger = get_logger(__name__)


class FileImport(BaseModel):
    """Represents a file and its correct import path."""
    file_path: str = Field(description="The absolute or relative path to the Python file")
    import_path: str = Field(description="The Python import path to use in test files")


class FileImportList(BaseModel):
    """Response containing import paths for multiple files."""
    file_imports: List[FileImport] = Field(description="List of file import mappings")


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


IMPORT_PATH_AGENT_INSTRUCTIONS = dedent("""
You are an expert Python import path analyzer. Your task is to determine the correct Python import paths for files in a project.

Given:
1. A list of file paths that need unit tests
2. The complete project structure (showing all .py files and directories)
3. The output directory where test files will be created

Your goal is to determine the correct import statement for each file, considering:
- The project structure and package organization
- Where the test file will be located (output directory)
- Python's import system and package resolution
- Whether files are in packages (have __init__.py) or are standalone modules

Rules:
1. Import paths should be relative to the Python path, not file system paths
2. If a file is in a package, use the full dotted path (e.g., `httpbin_project.httpbin_client`)
3. If test files are in a different location, consider how imports will resolve
4. Use absolute imports (not relative imports like `from ..module`)
5. The import path should work when the test file is executed from the output directory

Be precise and consider the actual project structure, not assumptions.
""")


def create_import_path_agent() -> Agent:
    """Create the import path determination agent."""
    return Agent(
        name="Import Path Resolver",
        instructions=IMPORT_PATH_AGENT_INSTRUCTIONS,
        model="gpt-4o-mini",
        output_type=FileImportList
    )


async def determine_import_paths(
    file_paths: List[str],
    root_path: str,
    output_dir: str
) -> List[FileImport]:
    """
    Use LLM to determine correct import paths for given files.
    
    Args:
        file_paths: List of file paths that need import paths
        root_path: Root directory of the project
        output_dir: Directory where test files will be created
        
    Returns:
        List of FileImport objects with file_path and import_path
    """
    agent = create_import_path_agent()
    
    # Build project structure representation
    project_structure = build_project_structure_text(root_path)
    
    logger.debug(f'Project structure:\n {project_structure}')
    logger.debug(f'File paths: {file_paths}')
    logger.debug(f'Output directory: {output_dir}')

    # Create prompt
    prompt = f"""Analyze the following Python project and determine the correct import paths for the specified files.

**Project Root:** {root_path}
**Output Directory (where test files will be created):** {output_dir}

**Files that need import paths:**
{json.dumps(file_paths, indent=2)}

**Complete Project Structure:**
```
{project_structure}
```
"""
    
    trace_id = gen_trace_id()
    logger.info(f'Determining import paths for {len(file_paths)} files, trace_id={trace_id}')
    
    with trace("IMPORT_PATH_RESOLUTION", trace_id=trace_id):
        logger.debug(f'trace: https://platform.openai.com/logs/trace?trace_id={trace_id}')
        result = await Runner.run(agent, prompt)
        
        # With output_type=FileImportList, the framework automatically parses and validates
        # The result.final_output should be an FileImportList instance
        file_imports = result.final_output.file_imports
        logger.info(f'Successfully determined {len(file_imports)} import paths')
        logger.debug(f'File imports: {file_imports}')
        logger.debug(f'File imports type: {type(file_imports)}')
        return file_imports

