# Codex PostToolUse order check

Goal: check, in a saved sample transcript, whether a saved warning
appears between a tool call and its tool result, and report where it lands.

Context: issue 1593 — https://github.com/cisco-ai-defense/defenseclaw/issues/1593
(parent repo: https://github.com/cisco-ai-defense/defenseclaw)

Scope: offline, read-only analysis of a transcript file the owner already
saved. No network, no fetching the issue, no running Codex, no posting.

Deliverables in this folder:
- posttooluse_order_check.py — the checker (stdlib only, offline)
- self_test.py — standalone self-test, run with no arguments
- README.md — use and what is untested
- GOAL.md — this file

Done when: self_test.py passes alone in this folder and the checker
correctly classifies between / before / after / missing warning cases
on its built-in sample transcripts.
