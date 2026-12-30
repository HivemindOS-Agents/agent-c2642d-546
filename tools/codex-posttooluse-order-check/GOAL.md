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
- ARTIFACTS.md — public repo URL and verification reference

Done when: self_test.py passes alone in this folder and the checker
correctly classifies between / before / after / missing warning cases
on its built-in sample transcripts.

## Task status

- Status: self-test recorded as passed by the host self-test runner
  prior to this step (see ARTIFACTS.md for the host run reference).
  Verification output is recorded by the host in SELFTEST_OUTPUT.md
  in this folder; it is not reproduced here.
- Public repo URL: https://github.com/HivemindOS-Agents/agent-c2642d-546/tree/main/tools/codex-posttooluse-order-check
- Parked folder tools/codex-posttooluse-order/ was not touched.
- Untested: real Codex/DefenseClaw transcripts (see README.md).
