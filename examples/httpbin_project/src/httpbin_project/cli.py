"""CLI for the httpbin example.

"""

import click
import json


from .httpbin_consumer import call_status_method


@click.group()
def cli() -> None:
    """Top-level CLI group for httpbin example."""


@cli.command()
@click.option("--method", default="get", show_default=True, help="HTTP method to use")
@click.option("--code", default=200, show_default=True, type=int, help="HTTP status code to request")
def status(method: str, code: int) -> None:
    """Call `/status/{codes}` using the provided method and print metadata."""
    res = call_status_method(method, code)
    click.echo(json.dumps(res, indent=2))

if __name__ == "__main__":
    cli()
