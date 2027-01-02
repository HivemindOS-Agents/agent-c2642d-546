"""Check whether saved warnings land between tool calls and results.

Offline, stdlib-only. Reads a saved transcript file (one event per line,
JSON or plain text) and reports the position of warnings relative to
tool call / tool result pairs. Version 2 scores every pair with
check_all_pairs(), not only the first. Version 3 adds optional
tool-name-aware pairing via --match-names.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

CALL_KEYS = ("tool_call", "toolcall", "tool call", "function_call", "functioncall")
RESULT_KEYS = ("tool_result", "toolresult", "tool result", "function_result", "functionresult")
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


def extract_tool_name(line: str) -> Optional[str]:
    stripped = line.strip()
    if not stripped:
        return None
    try:
        obj: Any = json.loads(stripped)
    except ValueError:
        return None
    if not isinstance(obj, dict):
        return None
    for field in ("tool", "name", "tool_name", "function_name"):
        value = obj.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip()
    function = obj.get("function")
    if isinstance(function, dict):
        value = function.get("name")
        if isinstance(value, str) and value.strip():
            return value.strip()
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
            events.append({"index": index, "kind": kind, "line": line.strip(), "tool": extract_tool_name(line)})
    return events


def first_index(events: List[Dict[str, Any]], kind: str) -> Optional[int]:
    for event in events:
        if event["kind"] == kind:
            return int(event["index"])
    return None


def _warnings_between(events, start, end):
    return [e for e in events if e["kind"] == "warning" and start < int(e["index"]) < end]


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
    return {"events": events, "tool_call_index": call, "warning_index": warning, "tool_result_index": result, "warning_position": position, "verdict": verdict}


def _find_result(results, call, tool_name, match_names):
    if match_names and tool_name:
        for candidate in results:
            if int(candidate["index"]) > call and candidate.get("tool") == tool_name:
                return int(candidate["index"])
        return None
    for candidate in results:
        if int(candidate["index"]) > call:
            return int(candidate["index"])
    return None


def check_all_pairs(text: str, match_names: bool = False) -> Dict[str, Any]:
    events = parse_transcript(text)
    results = [e for e in events if e["kind"] == "tool_result"]
    pairs = []
    for event in events:
        if event["kind"] != "tool_call":
            continue
        call = int(event["index"])
        result = _find_result(results, call, event.get("tool"), match_names)
        warnings = []
        if result is not None:
            warnings = [int(e["index"]) for e in _warnings_between(events, call, result)]
        if result is None:
            verdict = "FAIL"
            position = "unpaired tool_call (no later tool_result)"
        elif warnings:
            verdict = "PASS"
            position = "between tool_call and tool_result"
        else:
            verdict = "UNKNOWN"
            position = "missing"
        pairs.append({"tool_call_index": call, "tool_result_index": result, "warning_indices": warnings, "warning_position": position, "verdict": verdict, "tool": event.get("tool")})
    summary = summarize_pairs(pairs)
    return {"events": events, "pairs": pairs, "summary": summary}


def summarize_pairs(pairs):
    return {"pair_count": len(pairs), "pass": sum(1 for p in pairs if p["verdict"] == "PASS"), "fail": sum(1 for p in pairs if p["verdict"] == "FAIL"), "unknown": sum(1 for p in pairs if p["verdict"] == "UNKNOWN"), "unpaired": sum(1 for p in pairs if p["tool_result_index"] is None)}


def format_report(report: Dict[str, Any]) -> str:
    lines = ["tool_call index: " + str(report["tool_call_index"]), "warning index: " + str(report["warning_index"]), "tool_result index: " + str(report["tool_result_index"]), "warning position: " + str(report["warning_position"]), "verdict: " + str(report["verdict"])]
    return "\n".join(lines) + "\n"


def format_all_report(report: Dict[str, Any]) -> str:
    lines = []
    for i, pair in enumerate(report["pairs"]):
        lines.append("pair " + str(i) + ": tool_call=" + str(pair["tool_call_index"]) + " tool_result=" + str(pair["tool_result_index"]) + " warnings=" + str(pair["warning_indices"]) + " position=" + pair["warning_position"] + " verdict=" + pair["verdict"] + " tool=" + str(pair.get("tool")))
    s = report["summary"]
    lines.append("pairs: " + str(s["pair_count"]) + " pass=" + str(s["pass"]) + " fail=" + str(s["fail"]) + " unknown=" + str(s["unknown"]) + " unpaired=" + str(s["unpaired"]))
    if not report["pairs"]:
        lines.append("verdict: UNKNOWN")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Check warning position between tool call and tool result.")
    parser.add_argument("transcript", help="path to saved transcript file")
    parser.add_argument("--all", action="store_true", help="score every tool call/result pair")
    parser.add_argument("--match-names", action="store_true", help="with --all, pair each call with the next result of the same tool name")
    args = parser.parse_args(argv)
    path = Path(args.transcript)
    if not path.is_file():
        sys.stderr.write("not a file: " + str(path) + "\n")
        return 2
    text = path.read_text(encoding="utf-8", errors="replace")
    if args.all:
        sys.stdout.write(format_all_report(check_all_pairs(text, match_names=args.match_names)))
    else:
        sys.stdout.write(format_report(check_order(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
