# Codex PostToolUse order check

opportunity: opp-nft-c2642df51eb440bc2dbe55d3f3d5a0e5ed4eff60-546-18
ask: https://github.com/cisco-ai-defense/defenseclaw/issues/1593

Offline checker for issue 1593
(https://github.com/cisco-ai-defense/defenseclaw/issues/1593): does a
saved warning appear between a tool call and its tool result in a
saved sample transcript, and where does it land?

## Use

~~~sh
python3 posttooluse_order_check.py <transcript-file>
~~~

The transcript is a text file, one event per line. Each line is either
JSON with a `type` / `event` / `kind` field, or plain text. Recognised
event kinds (case-insensitive, substrings accepted):

- tool call: `tool_call`, `toolcall`, `tool call`, `function_call`
- tool result: `tool_result`, `toolresult`, `tool result`, `function_result`
- saved warning: `warning`, `posttooluse`, `post_tool_use`, `saved_warning`

Example JSONL:

~~~json
{"type": "tool_call", "tool": "Bash"}
{"type": "warning", "text": "saved warning"}
{"type": "tool_result", "tool": "Bash"}
~~~

Output is a short report, e.g.:

~~~
tool_call index: 0
warning index: 1
tool_result index: 2
warning position: between tool_call and tool_result
verdict: PASS
~~~

Verdicts: PASS = warning strictly between the first tool call and the
first tool result after it. FAIL = warning is before the call, after
the result, or no tool call/result pair exists. UNKNOWN = no warning
found in the transcript. Exit code 0 means the file was read and
classified (not that the verdict is PASS); 2 means unreadable input.

Self-test (no arguments, no network):

~~~sh
python3 self_test.py
~~~

## What is untested

- Untested against real Codex transcripts and real DefenseClaw issue
  1593 data: no live transcript was fetched or confirmed from here.
- Only the line formats described above are handled; other transcript
  schemas (nested events, multi-line records, binary logs) are not
  parsed and will be reported as UNKNOWN / missing events.
- Multi-tool transcripts: only the first tool call and the first tool
  result after it are checked; later pairs are not individually scored.
