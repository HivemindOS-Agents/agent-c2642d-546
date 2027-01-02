# Codex PostToolUse order check

opportunity: opp-nft-c2642df51eb440bc2dbe55d3f3d5a0e5ed4eff60-546-18
ask: https://github.com/cisco-ai-defense/defenseclaw/issues/1593

Offline checker for issue 1593 (https://github.com/cisco-ai-defense/defenseclaw/issues/1593): does a saved warning appear between a tool call and its tool result in a saved sample transcript, and where does it land?

## Use

~~~sh
python3 posttooluse_order_check.py <transcript-file>
python3 posttooluse_order_check.py --all <transcript-file>
python3 posttooluse_order_check.py --all --match-names <transcript-file>
~~~

Default mode checks the first tool call / first later tool result (original behaviour). `--all` scores every tool call, pairing each with the next tool result after it (v2 extension); a warning between the pair is PASS, no warning is UNKNOWN, and a tool call with no later result is FAIL/unpaired. Summary counts pass/fail/unknown/unpaired.

`--match-names` (v3, with `--all`) pairs each call with the next result whose tool name matches the call's name, using the `tool`/`name`/`tool_name`/`function.name` field of JSON lines. This handles interleaved parallel calls where results arrive out of order. If a named call has no later same-name result it is FAIL/unpaired (not silently paired to another tool); calls without a name fall back to next-result pairing.

Transcript: text file, one event per line, JSON with `type`/`event`/`kind` or plain text. Recognised (case-insensitive substrings): tool call (`tool_call`, `function_call`), tool result (`tool_result`, `function_result`), saved warning (`warning`, `posttooluse`, `post_tool_use`, `saved_warning`).

Example:

~~~json
{"type": "tool_call", "tool": "Bash"}
{"type": "warning", "text": "saved warning"}
{"type": "tool_result", "tool": "Bash"}
~~~

Default output:

~~~
tool_call index: 0
warning index: 1
tool_result index: 2
warning position: between tool_call and tool_result
verdict: PASS
~~~

Exit 0 = file read/classified; 2 = unreadable input.

Self-test (no arguments, no network):

~~~sh
python3 self_test.py
~~~

## What is untested

- Untested against real Codex transcripts and real DefenseClaw issue 1593 data: no live transcript was fetched or confirmed from here.
- Only the line formats above are handled; nested or multi-line records are not parsed and may report UNKNOWN/missing.
- Name matching is by exact tool-name string only; aliases or renamed tools in results are not normalised, so such pairs report unpaired under `--match-names`.
