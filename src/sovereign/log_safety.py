"""Centralized helpers for safely rendering untrusted values in logs."""

import json


def log_value(value: object) -> str:
    """Return a one-line, ASCII-escaped representation of a log value."""
    if isinstance(value, BaseException):
        value = str(value)
    elif not isinstance(value, str):
        value = str(value)
    return json.dumps(value, ensure_ascii=True)
