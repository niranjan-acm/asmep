from collections import defaultdict

from kernel.common.exceptions import DomainError


def report(data, kind):
    requests = data["requests"]
    if kind in ("monthly", "annual", "department"):
        grouped = defaultdict(float)
        dates = defaultdict(list)
        for item in data["days"]:
            dates[item["request_id"]].append((item["date"], item["days"]))
        for r in requests:
            if r["status"] != "approved":
                continue
            label = r["department"] if kind == "department" else r["name"]
            for day, amount in dates.get(r["id"], [(r["start"], r["days"])]):
                if data["range"][0] <= day <= data["range"][1]:
                    unit = str(day)[:7] if kind == "monthly" else str(day)[:4]
                    grouped[(unit, label, r["type"])] += float(amount)
        rows = [{"period": p, "group": n, "type": t, "days": v} for (p, n, t), v in grouped.items()]
    elif kind == "pending":
        rows = [r for r in requests if r["status"] == "pending"]
    elif kind == "lop":
        rows = [r for r in requests if not r["paid"] and r["status"] == "approved"]
    elif kind in ("carry", "expiry"):
        rows = [
            r
            for r in data["ledger"]
            if r["kind"] in (("carry_in", "carry_out") if kind == "carry" else ("expiry", "lapse"))
        ]
    elif kind in ("requests", "balances", "ledger", "claims", "cash", "impacts"):
        rows = data[kind]
    else:
        raise DomainError("Unknown report.")
    private = {"employee", "id", "reason", "note", "handover", "reference", "day__request_id"}
    return [{k: v for k, v in row.items() if k not in private} for row in rows]
