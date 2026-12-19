"""Only permit a small, literal read grammar to reach owner review."""

import re


def read_command(command: str, permitted: list[str]) -> tuple[str, str]:
    if not isinstance(command, str):
        raise ValueError
    match = re.fullmatch(r"(cat|wc -l) ([a-zA-Z0-9_.][a-zA-Z0-9_./-]*)", command)
    if not match or match[1] not in permitted:
        raise ValueError
    return match[1], match[2]
