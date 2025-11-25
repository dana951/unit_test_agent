"""HttpBin client for httpbin endpoints.

This module implements a client for the httpbin API.
"""

from __future__ import annotations

from typing import Optional
from enum import Enum

import requests


class HttpBinError(Exception):
    """Base error for HttpBin client."""


class HttpMethod(Enum):
    """HTTP methods supported by the client."""

    GET = "get"
    POST = "post"
    PUT = "put"
    PATCH = "patch"
    DELETE = "delete"


class HttpBinClient:
    """A client for httpbin endpoints.

    Currently implements:
    - GET /status/:code
    """

    def __init__(self, base_url: str = "https://httpbin.org") -> None:
        self._base_url = base_url.rstrip("/")


    def _status(self, code: int, method: HttpMethod = HttpMethod.GET, *, timeout: Optional[float] = 10.0) -> requests.Response:
        """Call the /status/{code} endpoint using the provided HTTP method.

        Args:
            code: HTTP status code to request (100-599).
            method: the HTTP method.
            timeout: Request timeout in seconds.

        Returns:
            requests.Response: the raw response returned by httpbin.

        Raises:
            ValueError: for invalid status codes or invalid `method` values.
            HttpBinError: for network/transport errors (connection errors,timeouts).
        """

        if not isinstance(method, HttpMethod):
            raise ValueError(f"invalid HTTP method: {method!r}")

        if not (100 <= code <= 599):
            raise ValueError(f"invalid status code: {code}")

        method_name = method.value
        url = f"{self._base_url}/status/{code}"

        try:
            print(f'Sending {method_name} request to {url} with timeout={timeout}')
            resp = requests.request(method_name, url, timeout=timeout)
        except requests.exceptions.ConnectionError as exc:
            raise HttpBinError("connection error communicating with httpbin") from exc
        except requests.exceptions.Timeout as exc:
            raise HttpBinError("timed out error communicating with httpbin") from exc
        except requests.exceptions.RequestException as exc:
            raise HttpBinError("network error communicating with httpbin") from exc

        return resp

    def get_status(self, code: int, *, timeout: Optional[float] = 10.0) -> requests.Response:
        """Perform GET /status/{code}."""
        return self._status(code, HttpMethod.GET, timeout=timeout)

    def post_status(self, code: int, *, timeout: Optional[float] = 10.0) -> requests.Response:
        """Perform POST /status/{code}."""
        return self._status(code, HttpMethod.POST, timeout=timeout)

    def put_status(self, code: int, *, timeout: Optional[float] = 10.0) -> requests.Response:
        """Perform PUT /status/{code}."""
        return self._status(code, HttpMethod.PUT, timeout=timeout)

    def patch_status(self, code: int, *, timeout: Optional[float] = 10.0) -> requests.Response:
        """Perform PATCH /status/{code}."""
        return self._status(code, HttpMethod.PATCH, timeout=timeout)

    def delete_status(self, code: int, *, timeout: Optional[float] = 10.0) -> requests.Response:
        """Perform DELETE /status/{code}."""
        return self._status(code, HttpMethod.DELETE, timeout=timeout)


__all__ = ["HttpBinClient", "HttpBinError", "HttpMethod"]