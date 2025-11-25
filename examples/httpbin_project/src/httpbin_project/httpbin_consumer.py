"""Usage/consumer helpers for the HttpBinClient.
"""

from __future__ import annotations

from typing import Optional, Callable, Dict, TypedDict, Type

import requests

from .httpbin_client import HttpBinClient, HttpBinError


class StatusCodeResult(TypedDict):
    method: str
    status_code: Optional[int]
    is_exception_raised: bool
    exception: Optional[str]
    exception_type: Optional[Type[BaseException]]


def _populate_exception(result: "StatusCodeResult", exc: BaseException) -> "StatusCodeResult":
    """Fill the result dict with exception metadata and return it.
    """
    result["is_exception_raised"] = True
    result["exception"] = str(exc)
    result["exception_type"] = type(exc)
    return result


def call_status_method(method: str, code: int, *, client: Optional[HttpBinClient] = None, timeout: Optional[float] = 10.0) -> "StatusCodeResult":

    method_name = method.strip().lower()

    if client is None:
        client = HttpBinClient()

    mapping: Dict[str, Callable[..., requests.Response]] = {
        "get": client.get_status,
        "post": client.post_status,
        "put": client.put_status,
        "patch": client.patch_status,
        "delete": client.delete_status,
    }

    if method_name not in mapping:
        raise ValueError(f"unsupported method: {method}")

    result: "StatusCodeResult" = {
        "method": method_name,
        "status_code": None,
        "is_exception_raised": False,
        "exception": None,
        "exception_type": None,
    }

    try:
        resp = mapping[method_name](code, timeout=timeout)
        result["status_code"] = resp.status_code
    except (HttpBinError, ValueError) as exc:
        return _populate_exception(result, exc)


    try:
        resp.raise_for_status()
    except requests.exceptions.HTTPError as http_exc:
        _populate_exception(result, http_exc)

    return result


__all__ = ["call_status_method"]
