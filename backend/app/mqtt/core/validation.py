import json


def parse_json(payload: bytes) -> dict:
    try:
        return json.loads(payload.decode())
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ValueError(f"Invalid JSON: {e}")


def require_float(data: dict, key: str) -> float:
    try:
        return float(data[key])
    except (KeyError, ValueError, TypeError) as e:
        raise ValueError(f"'{key}' must be a number, got {data.get(key, 'missing')!r}: {e}")


def require_str(data: dict, key: str) -> str:
    try:
        val = data[key]
        if not isinstance(val, str):
            raise ValueError
        return val
    except (KeyError, ValueError, TypeError):
        raise ValueError(f"'{key}' must be a string, got {data.get(key, 'missing')!r}")


def require_str_enum(data: dict, key: str, allowed: set) -> str:
    val = require_str(data, key)
    if val not in allowed:
        raise ValueError(f"'{key}' must be one of {allowed}, got {val!r}")
    return val
