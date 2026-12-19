"""Serialise owner decisions and single-use authorization using a local journal."""

import json
import os
import re
import stat
import time
from contextlib import contextmanager
from secrets import token_hex

from .policy_engine import ROOT, digest, load

JOURNAL = ROOT / "docs/guardrails/owner-events.log"


@contextmanager
def journal():
    # Use the WSL checkout. Missing POSIX locking must not silently allow a request.
    import fcntl

    parent = ROOT
    for part in ("docs", "guardrails"):
        parent = parent / part
        if not stat.S_ISDIR(parent.lstat().st_mode):
            raise ValueError
    fd = os.open(
        JOURNAL,
        os.O_NOFOLLOW | os.O_APPEND | os.O_RDWR | os.O_CREAT | os.O_NONBLOCK,
        0o600,
    )
    with os.fdopen(fd, "a+", encoding="utf-8") as stream:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
        ):
            raise ValueError
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stream.seek(0)
        yield Ledger(stream, int(time.time()))
        stream.flush()
        os.fsync(fd)


class Ledger:
    def __init__(self, stream, now):
        self.stream, self.now = stream, now
        self.policy = load("policies")
        self.chain = "initial"
        self.stopped = False
        self.pending, self.grants, self.leases = {}, {}, {}
        self.changed, self.memory = set(), set()
        self.sessions = set()
        for line in stream:
            record = json.loads(line)
            if (
                record.pop("hash") != digest([self.chain, record])
                or record["time"] > now
            ):
                raise ValueError
            self.apply(record)

    def apply(self, row):
        self.chain = digest([self.chain, row])
        key = row.get("id")
        action = row["action"]
        if action == "session":
            self.sessions.add(row["session"])
        elif action in ("stop", "resume"):
            self.pending.clear()
            self.grants.clear()
            self.stopped = action == "stop"
        elif action == "request":
            self.pending[key] = row
        elif action == "approve":
            self.pending.pop(key)
            self.grants[key] = row
        elif action == "start":
            self.grants.pop(key)
            self.leases[key] = row
            if row["operation"] in ("edit", "create", "patch"):
                self.changed.add(row["session"])
                self.memory.discard(row["session"])
        elif action == "finish":
            started = self.leases.pop(key)
            if (
                started["memory"]
                and row["outcome"] == "reported"
                and started["operation"] in ("edit", "create", "patch")
            ):
                self.memory.add(started["session"])

    def append(self, action, **data):
        row = dict(action=action, time=self.now, **data)
        self.apply(row)
        self.stream.write(json.dumps(dict(row, hash=self.chain), sort_keys=True) + "\n")

    def blocked(self, client, reason):
        self.append("blocked", client=client, reason=reason)
        return reason

    def live(self, row):
        return row["time"] <= self.now < row["until"]

    def request(self, op):
        client = op["client"]
        if op["session"] not in self.sessions:
            self.append("session", session=op["session"], client=client)
        if self.stopped:
            return self.blocked(client, "Owner STOP is active")
        if any(
            self.live(row) and set(row["paths"]).intersection(op["paths"])
            for row in self.leases.values()
        ):
            return self.blocked(
                client, "An operation on this target is still in progress"
            )
        for key, grant in self.grants.items():
            if self.live(grant) and grant["digest"] == op["digest"]:
                self.append(
                    "start", id=key, until=self.now + self.policy["lease_seconds"], **op
                )
                return ""
        for key, pending in self.pending.items():
            if self.live(pending) and pending["digest"] == op["digest"]:
                break
        else:
            key = token_hex(10)
            self.append(
                "request", id=key, until=self.now + self.policy["request_seconds"], **op
            )
        self.blocked(client, "Owner approval required")
        return f"Owner approval required. Request {key}. Do not retry until approved."

    def approve(self, key, task, paths, maintenance):
        pending = self.pending[key]
        if (
            self.stopped
            or not self.live(pending)
            or not re.fullmatch(r"[A-Z][A-Z0-9-]{2,39}", task)
            or pending["maintenance"] != maintenance
            or pending["paths"] != [digest(p) for p in paths]
        ):
            raise ValueError
        if any(
            self.live(row) and set(row["paths"]).intersection(pending["paths"])
            for row in [*self.grants.values(), *self.leases.values()]
        ):
            raise ValueError
        self.append(
            "approve",
            id=key,
            task=task,
            paths=pending["paths"],
            digest=pending["digest"],
            until=self.now + self.policy["ttl_seconds"],
        )

    def finish(self, client, session, identity, outcome):
        matches = [
            key
            for key, row in self.leases.items()
            if row["session"] == session
            and row["client"] == client
            and row["identity"] == identity
            and self.live(row)
        ]
        if len(matches) == 1:
            self.append("finish", id=matches[0], outcome=outcome)
        else:
            self.append("unmatched_post", client=client)

    def handoff(self, client, session):
        outstanding = sum(row["session"] == session for row in self.leases.values())
        self.append(
            "handoff",
            client=client,
            outstanding=outstanding,
            memory_review=session in self.changed and session not in self.memory,
        )
