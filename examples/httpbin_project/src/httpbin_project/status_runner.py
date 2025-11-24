"""Simple runner for httpbin status endpoint.

This file provides a tiny helper that calls the `HttpBinClient.status`
method for a single code and prints the returned status code.
"""

from __future__ import annotations

from typing import Optional

from .httpbin_client import HttpBinClient, HttpBinError


def run_status_codes(code: int, client: Optional[HttpBinClient] = None) -> None:
    """Call httpbin /status/:code and print the returned status code.

    Args:
        code: status code to request.
        client: optional HttpBinClient to use (created if None).
    """
    if client is None:
        client = HttpBinClient()

    try:
        resp = client.status(code)
        print(f"returned status: {resp.status_code}")
    except HttpBinError as exc:
        print(f"error: {exc}")


__all__ = ["run_status_codes"]
