"""CLI for unit_test_agent using Click."""

import click
import asyncio
from .unit_test_agent import generate_unit_tests




@click.argument("path", type=str)
@click.group(invoke_without_command=True) #todo: remove "invoke_without_command=True"
@click.pass_context
def cli(ctx: click.Context, path: str) -> None:
    """Command group for the Unit Test AI Agent. Add subcommands later."""
    # If called without a subcommand, show a simple greeting
    if ctx.invoked_subcommand is None:
        click.echo("hello from Ai agent")
        result = asyncio.run(generate_unit_tests(path))
        print(result.final_output)




if __name__ == "__main__":
    cli()
