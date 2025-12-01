"""CLI for unit_test_agent using Click."""

import click
from pathlib import Path
from .ui import UnitTestUI


@click.command()
@click.option(
    "--project-root", "-p",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
    required=True,
    help="Root directory of the project containing Python files to test."
)
@click.option(
    "--tests-dir", "-t",
    type=click.Path(exists=False, file_okay=False, dir_okay=True, writable=True),
    required=True,
    help="Directory where generated unit tests will be saved."
)
def cli(project_root: str, tests_dir: str) -> None:
    """    
    Opens a web interface to select Python files and generate unit tests.
    """
    # Convert project_root to absolute path
    root_dir = str(Path(project_root).resolve())
    
    # Convert tests_dir to absolute path
    output_dir = str(Path(tests_dir).resolve())
    
    click.echo(f"🚀 Launching Unit Test Agent...")
    click.echo(f"   Project root directory: {root_dir}")
    click.echo(f"   Unit tests output directory: {output_dir}")
    click.echo(f"   Opening browser at http://127.0.0.1:7860")
    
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
