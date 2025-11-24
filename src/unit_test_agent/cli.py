"""CLI for unit_test_agent using Click."""

import click


@click.group(invoke_without_command=True) #todo: remove "invoke_without_command=True"
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Command group for the Unit Test AI Agent. Add subcommands later."""
    # If called without a subcommand, show a simple greeting
    if ctx.invoked_subcommand is None:
        click.echo("hello from Ai agent")


if __name__ == "__main__":
    cli()
