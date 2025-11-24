"""HttpBin client for httpbin_project.

This module implements a client for the httpbin.org API. 
"""

from __future__ import annotations

from typing import Optional

import requests


class HttpBinError(Exception):
    """Base error for HttpBin client."""


class HttpBinClient:
    """A client for httpbin.org endpoints.

    Currently implements:
    - GET /status/:code
    """

    def __init__(self, base_url: str = "https://httpbin.org") -> None:
        self.base_url = base_url.rstrip("/")

    def status(self, code: int, *, timeout: Optional[float] = 10.0) -> requests.Response:
        """Call the /status/:code endpoint.

        The endpoint returns a response with the requested status code. This
        method will raise HttpBinError for network problems. The caller should
        inspect the returned Response for status-specific handling.

        Args:
            code: HTTP status code to request (e.g. 200, 404, 500).
            timeout: Request timeout in seconds.

        Returns:
            requests.Response from the server.

        Raises:
            HttpBinError: For network errors or invalid input.
        """
        if not (100 <= code <= 599):
            raise HttpBinError(f"invalid status code: {code}")

        url = f"{self.base_url}/status/{code}"

        try:
            resp = requests.get(url, timeout=timeout)
        except requests.RequestException as exc:
            raise HttpBinError("network error communicating with httpbin") from exc

        # httpbin returns the requested status code directly. The caller will
        # usually want to handle specific status codes (redirects, client
        # errors, server errors) — we return the Response so callers have full
        # control.
        return resp


__all__ = ["HttpBinClient", "HttpBinError"]
