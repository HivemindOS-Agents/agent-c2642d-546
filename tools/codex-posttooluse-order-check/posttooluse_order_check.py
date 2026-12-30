"""Check whether a saved warning lands between a tool call and its result.

Offline, stdlib-only. Reads a saved transcript file (one event per line,
JSON or plain text) and reports the position of the first warning
relative to the first tool call / tool result pair.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

CALL_KEYS = ("tool_call", "toolcall", "tool call", "function_call", "functioncall")
RESULT_KEYS = (
    "tool_result",
    "toolresult",
    "tool result",
    "function_result",
    "functionresult",
)
WARNING_KEYS = ("warning", "posttooluse", "post_tool_use", "saved_warning", "saved warning")


def classify_text(text: str) -> Optional[str]:
    low = text.lower()
    for key in CALL_KEYS:
        if key in low:
            return "tool_call"
    for key in RESULT_KEYS:
        if key in low:
            return "tool_result"
    for key in WARNING_KEYS:
        if key in low:
            return "warning"
    return None


def classify_line(line: str) -> Optional[str]:
    stripped = line.strip()
    if not stripped:
        return None
    try:
        obj: Any = json.loads(stripped)
    except ValueError:
        return classify_text(stripped)
    if isinstance(obj, dict):
        for field in ("type", "event", "kind", "role", "name"):
            value = obj.get(field)
            if isinstance(value, str):
                kind = classify_text(value)
                if kind is not None:
                    return kind
        blob = json.dumps(obj)
    elif isinstance(obj, str):
        blob = obj
    else:
        blob = json.dumps(obj)
    return classify_text(blob)


def parse_transcript(text: str) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    for index, line in enumerate(text.splitlines()):
        kind = classify_line(line)
        if kind is not None:
            events.append({"index": index, "kind": kind, "line": line.strip()})
    return events


def first_index(events: List[Dict[str, Any]], kind: str) -> Optional[int]:
    for event in events:
        if event["kind"] == kind:
            return int(event["index"])
    return None


def check_order(text: str) -> Dict[str, Any]:
    events = parse_transcript(text)
    call = first_index(events, "tool_call")
    warning = first_index(events, "warning")
    result: Optional[int] = None
    if call is not None:
        for event in events:
            if event["kind"] == "tool_result" and int(event["index"]) > call:
                result = int(event["index"])
                break
    if warning is None:
        position = "missing"
        verdict = "UNKNOWN"
    elif call is None or result is None:
        position = "unknown (no tool call/result pair)"
        verdict = "FAIL"
    elif call < warning < result:
        position = "between tool_call and tool_result"
        verdict = "PASS"
    elif warning < call:
        position = "before tool_call"
        verdict = "FAIL"
    else:
        position = "after tool_result"
        verdict = "FAIL"
    return {
        "events": events,
        "tool_call_index": call,
        "warning_index": warning,
        "tool_result_index": result,
        "warning_position": position,
        "verdict": verdict,
    }


def format_report(report: Dict[str, Any]) -> str:
    lines = [
        "tool_call index: " + str(report["tool_call_index"]),
        "warning index: " + str(report["warning_index"]),
        "tool_result index: " + str(report["tool_result_index"]),
        "warning position: " + str(report["warning_position"]),
        "verdict: " + str(report["verdict"]),
    ]
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check warning position between tool call and tool result."
    )
    parser.add_argument("transcript", help="path to saved transcript file")
    args = parser.parse_args(argv)
    path = Path(args.transcript)
    if not path.is_file():
        sys.stderr.write("not a file: " + str(path) + "\n")
        return 2
    text = path.read_text(encoding="utf-8", errors="replace")
    sys.stdout.write(format_report(check_order(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
