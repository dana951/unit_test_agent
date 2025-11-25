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
        """Alias for GET /status/{code} kept for backward compatibility.

        Prefer the explicit method names like :meth:`get_status` for clarity.
        """
        return self.get_status(code, timeout=timeout)

    def _status(self, code: int, method: str = "GET", *, timeout: Optional[float] = 10.0, **kwargs) -> requests.Response:
        """Generalized caller for the /status/{code} endpoint.

        This wraps :func:`requests.request` to support DELETE/GET/PATCH/POST/PUT
        using the same URI pattern. It raises small, specific exceptions for
        common failure modes while keeping the public surface minimal.
        """
        method = method.upper()
        if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            raise ValueError(f"unsupported HTTP method for status endpoint: {method}")

        if not (100 <= code <= 599):
            raise HttpBinError(f"invalid status code: {code}")

        url = f"{self.base_url}/status/{code}"

        try:
            resp = requests.request(method, url, timeout=timeout, **kwargs)
        except requests.exceptions.SSLError as exc:
            raise HttpBinError("ssl error communicating with httpbin") from exc
        except requests.exceptions.ConnectionError as exc:
            raise HttpBinError("connection error communicating with httpbin") from exc
        except requests.exceptions.TooManyRedirects as exc:
            raise HttpBinError("too many redirects when contacting httpbin") from exc
        except requests.exceptions.Timeout as exc:
            raise HttpBinError("request to httpbin timed out") from exc
        except requests.exceptions.RequestException as exc:
            raise HttpBinError("network error communicating with httpbin") from exc

        return resp

    def get_status(self, code: int, *, timeout: Optional[float] = 10.0, **kwargs) -> requests.Response:
        """Perform GET /status/{code}."""
        return self._status(code, "GET", timeout=timeout, **kwargs)

    def post_status(self, code: int, *, timeout: Optional[float] = 10.0, **kwargs) -> requests.Response:
        """Perform POST /status/{code}."""
        return self._status(code, "POST", timeout=timeout, **kwargs)

    def put_status(self, code: int, *, timeout: Optional[float] = 10.0, **kwargs) -> requests.Response:
        """Perform PUT /status/{code}."""
        return self._status(code, "PUT", timeout=timeout, **kwargs)

    def patch_status(self, code: int, *, timeout: Optional[float] = 10.0, **kwargs) -> requests.Response:
        """Perform PATCH /status/{code}."""
        return self._status(code, "PATCH", timeout=timeout, **kwargs)

    def delete_status(self, code: int, *, timeout: Optional[float] = 10.0, **kwargs) -> requests.Response:
        """Perform DELETE /status/{code}."""
        return self._status(code, "DELETE", timeout=timeout, **kwargs)


__all__ = ["HttpBinClient", "HttpBinError"]
