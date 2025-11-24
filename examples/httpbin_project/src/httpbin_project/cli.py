"""CLI for developer_project."""

import click


@click.command()
def main() -> None:
    """Simple CLI for the scaffold."""
    click.echo("hello from developer_project")


if __name__ == "__main__":
    main()
