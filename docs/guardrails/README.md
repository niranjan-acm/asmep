# ASMEP guardrails

Start with [owner rules](MANDATORY-RULES.md), [approval procedure](APPROVAL-POLICY.md) and [operation matrix](PERMISSION-MATRIX.md). See [hook registry](HOOK-REGISTRY.md), [incident procedure](VIOLATION-POLICY.md), [change history](CHANGELOG.md) and [client setup](../ai-agents.md).

The default is discussion only. No pre-issued permission is included. Keep the owner console separate from the agent. Native clients that do not reliably intercept a required operation must remain in chat mode. The runtime assumes a trusted WSL/Linux workspace with Python and POSIX locking.

Owner-run verification from the checkout root uses `python3 -IB scripts/test_agent_hooks.py`. This runs isolated protocol and policy checks in memory. It does not exercise real Git, databases, destructive operations, remote services or application test suites.
