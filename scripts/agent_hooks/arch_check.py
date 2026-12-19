import subprocess
import sys
from pathlib import Path


def boundaries(root: Path) -> int:
    result = subprocess.run(
        ["lint-imports"],
        check=False,
        cwd=root / "backend",
        capture_output=True,
        text=True,
    )
    if result.returncode:
        print((result.stdout + result.stderr)[-2000:], file=sys.stderr)
        return 2
    return 0
