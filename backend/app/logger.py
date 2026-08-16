import sys

_RESET = "\033[0m"
_GREY = "\033[37m"
_CYAN = "\033[36m"
_YELLOW = "\033[33m"
_GREEN = "\033[32m"
_MAGENTA = "\033[35m"


def _log(tag: str, color: str, msg: str) -> None:
    print(f"{color}[{tag}]{_RESET} {msg}", file=sys.stderr)


def general(msg: str) -> None:
    _log("GENERAL", _GREY, msg)


def status(msg: str) -> None:
    _log("STATUS", _CYAN, msg)


def alert(msg: str) -> None:
    _log("ALERT", _YELLOW, msg)


def telemetry(msg: str) -> None:
    _log("TELEMETRY", _GREEN, msg)


def notifier(msg: str) -> None:
    _log("NOTIFIER", _MAGENTA, msg)
