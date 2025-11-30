import asyncio
import os
from pathlib import Path
from typing import Optional
from .unit_test_agent import generate_unit_tests
from .import_resolver_agent import determine_import_paths


async def run_workflow_async(file_paths: list[str], root_path: str, output_dir: str) -> dict:
    """
    Run the complete workflow: determine import paths, then generate unit tests.
    
    Args:
        file_paths: List of file paths to generate tests for
        root_path: Root directory of the project
        output_dir: Directory where test files will be created
        
    Returns:
        Dictionary with results for each file
    """
    # Step 1: Determine import paths using LLM
    print(f"\n{'='*60}")
    print("Step 1: Determining import paths...")
    print(f"{'='*60}")
    
    file_imports = await determine_import_paths(
        file_paths=file_paths,
        root_path=root_path,
        output_dir=output_dir
    )
    
    # Create a mapping for quick lookup
    import_map = {fi.file_path: fi.import_path for fi in file_imports}
    
    # Step 2: Generate unit tests for each file
    print(f"\n{'='*60}")
    print("Step 2: Generating unit tests...")
    print(f"{'='*60}")
    
    results = {}
    for file_path in file_paths:
        import_path = import_map.get(file_path)
        if not import_path:
            print(f"⚠️  Warning: No import path found for {file_path}, skipping...")
            results[file_path] = {"status": "error", "error": "No import path determined"}
            continue
        
        try:
            test_code = await generate_unit_tests(file_path, import_path=import_path)
            results[file_path] = {
                "status": "success",
                "import_path": import_path,
                "test_code": test_code
            }
        except Exception as e:
            print(f"❌ Error generating tests for {file_path}: {e}")
            results[file_path] = {
                "status": "error",
                "error": str(e)
            }
    
    return results

