"""Owner-only local console. Never invoke through an agent or pipe."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent_hooks.approval_guard import journal
from agent_hooks.integrity_guard import verify


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError
    verify()
    action = input("Owner action (review / STOP / RESUME): ").strip()
    if action in {"STOP", "RESUME"}:
        with journal() as log:
            log.append(action.lower())
        print("Pending requests and unused approvals invalidated.")
        return
    if action != "review":
        raise ValueError
    key = input("Request ID from the blocked operation: ").strip()
    with journal() as log:
        row = log.pending[key]
        if not log.live(row) or log.stopped:
            raise ValueError
    print(
        row["client"],
        row["operation"],
        "targets",
        len(row["paths"]),
        "fingerprint",
        row["digest"],
    )
    print(
        "Compare the exact tool preview with the plan. Decline if the preview is unavailable."
    )
    task = input("Approved task ID (uppercase letters, digits and hyphens): ").strip()
    paths = [input("Exact repo-relative file path, in order: ") for _ in row["paths"]]
    word = "MAINTENANCE" if row["maintenance"] else "GO"
    if input(f"Enter {word} {key} to approve this one operation: ") != f"{word} {key}":
        raise ValueError
    with journal() as log:
        log.approve(key, task, paths, row["maintenance"])
    print("Approved for one exact retry within five minutes.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Approval unavailable or invalid. No new authorization issued.")
