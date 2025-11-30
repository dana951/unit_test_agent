"""CLI for unit_test_agent using Click."""

import click
import os
from pathlib import Path
from .gradio_file_selector import create_interface


@click.command()
@click.option(
    "--output",
    type=click.Path(exists=False, file_okay=False, dir_okay=True, writable=True),
    default=None,
    help="Directory to save generated unit tests"
)
def cli(output: str) -> None:
    """
    Launch the Unit Test AI Agent Gradio interface.
    
    Opens a web interface to select Python files and generate unit tests.
    """
    # Get current working directory as root
    root_dir = os.getcwd()
    
    # Set output directory (default to 'tests' in root_dir if not specified)
    if output is None:
        output_dir = str(Path(root_dir) / "tests")
    else:
        output_dir = os.path.abspath(output)
    
    # Create output directory if it doesn't exist
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    click.echo(f"🚀 Launching Unit Test Agent...")
    click.echo(f"   Root directory: {root_dir}")
    click.echo(f"   Output directory: {output_dir}")
    click.echo(f"   Opening browser at http://127.0.0.1:7860")
    
    # Launch Gradio interface
    demo = create_interface(root_dir=root_dir, output_dir=output_dir)
    demo.launch(
        share=False,
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True
    )




if __name__ == "__main__":
    cli()
