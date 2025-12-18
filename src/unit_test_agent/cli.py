"""CLI for unit_test_agent using Click."""

import os
import sys
import logging
from dotenv import load_dotenv
from pathlib import Path
from typing import Optional

import click


from .ui import UnitTestUI
from .logger import Logger, get_logger
from .utils import verify_env_vars_exist


@click.command()
@click.option(
    "--project-root", "-p",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
    required=True,
    help="Path to the root directory of the project containing Python files to test (relative or absolute)."
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    default=False,
    help="Enable verbose logging (DEBUG level)."
)
@click.option(
    "--env-file", "-e",
    type=click.Path(exists=True, file_okay=True, dir_okay=False, readable=True),
    default=None,
    help="Path to the environment file to load (relative or absolute). If not provided, then required environment variables must be exported."
)
def cli(project_root: str, verbose: bool, env_file: Optional[str]) -> None:
    """    
    Opens a web interface to select Python files and generate unit tests.
    """
    # Setup logger based on verbose flag
    log_level = logging.DEBUG if verbose else logging.INFO
    Logger.setup(level=log_level)
    logger = get_logger(__name__)

    # Load enviroment variables from environment file
    if env_file:
        env_file_abs = str(Path(env_file).resolve())
        logger.info(f"Loading environment variables from .env file at path: {env_file_abs}")
        load_dotenv(dotenv_path=env_file_abs, override=True)

    # Verify that the required environment variables exist
    if not verify_env_vars_exist():
        sys.exit("Error: Missing Required Environment Variables (Check README.md Or the Log for more details)")

    # Convert project_root and output_dir to absolute paths
    root_dir = str(Path(project_root).resolve())
    output_dir = str(Path(project_root).resolve() / Path("tests"))

    logger.info("🚀 Launching Unit Test Agent...")
    logger.info(f"   Project root directory: {root_dir}")
    logger.info(f"   Unit tests output directory: {output_dir}")
    logger.info(f"   Opening browser at http://127.0.0.1:7860")
    
    # Launch Gradio interface
    ui = UnitTestUI(root_dir=root_dir, output_dir=output_dir)
    demo = ui.create_interface()
    demo.launch(
        share=False,
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True
    )


if __name__ == "__main__":
    cli()
