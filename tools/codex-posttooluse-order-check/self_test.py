"""Self-test for posttooluse_order_check. Run alone: python3 self_test.py"""
import sys
import posttooluse_order_check as tool

BETWEEN = '{"type": "tool_call", "tool": "Bash"}\n{"type": "warning", "text": "saved warning"}\n{"type": "tool_result", "tool": "Bash"}\n'
AFTER = '{"type": "tool_call", "tool": "Bash"}\n{"type": "tool_result", "tool": "Bash"}\n{"type": "warning", "text": "saved warning"}\n'
BEFORE = '{"type": "warning", "text": "saved warning"}\n{"type": "tool_call", "tool": "Bash"}\n{"type": "tool_result", "tool": "Bash"}\n'
MISSING = '{"type": "tool_call", "tool": "Bash"}\n{"type": "tool_result", "tool": "Bash"}\n'
PLAIN = "tool_call Bash\nwarning saved\ntool_result Bash\n"
NO_PAIR = '{"type": "warning", "text": "saved warning"}\n'
MULTI = BETWEEN + '{"type": "tool_call", "tool": "Edit"}\n{"type": "tool_result", "tool": "Edit"}\n{"type": "tool_call", "tool": "Read"}\n{"type": "warning", "text": "saved warning"}\n{"type": "tool_result", "tool": "Read"}\n'
UNPAIRED = BETWEEN + '{"type": "tool_call", "tool": "Edit"}\n'
INTERLEAVED = '{"type": "tool_call", "tool": "Bash"}\n{"type": "tool_call", "tool": "Edit"}\n{"type": "tool_result", "tool": "Edit"}\n{"type": "warning", "text": "saved warning"}\n{"type": "tool_result", "tool": "Bash"}\n'

def check(name, text, verdict, position, call, warning, result):
    report = tool.check_order(text)
    assert report["verdict"] == verdict, (name, report)
    assert report["warning_position"] == position, (name, report)
    assert report["tool_call_index"] == call, (name, report)
    assert report["warning_index"] == warning, (name, report)
    assert report["tool_result_index"] == result, (name, report)
    assert verdict in tool.format_report(report), (name, report)
    print("ok - " + name)

def main():
    check("between", BETWEEN, "PASS", "between tool_call and tool_result", 0, 1, 2)
    check("after", AFTER, "FAIL", "after tool_result", 0, 2, 1)
    check("before", BEFORE, "FAIL", "before tool_call", 1, 0, 2)
    check("missing", MISSING, "UNKNOWN", "missing", 0, None, 1)
    check("plain text", PLAIN, "PASS", "between tool_call and tool_result", 0, 1, 2)
    check("no pair", NO_PAIR, "FAIL", "unknown (no tool call/result pair)", None, 0, None)
    events = tool.parse_transcript(BETWEEN + "noise line\n")
    assert len(events) == 3, events
    assert events[0]["tool"] == "Bash", events
    assert tool.classify_line("") is None
    assert tool.classify_line('{"type": "other"}') is None
    assert tool.extract_tool_name('{"type": "tool_call", "name": "Read"}') == "Read"
    assert tool.extract_tool_name('{"type": "tool_call", "function": {"name": "Edit"}}') == "Edit"
    assert tool.extract_tool_name("plain tool_call") is None
    all_report = tool.check_all_pairs(MULTI)
    assert all_report["summary"] == {"pair_count": 3, "pass": 2, "fail": 0, "unknown": 1, "unpaired": 0}, all_report
    assert all_report["pairs"][0]["verdict"] == "PASS"
    assert all_report["pairs"][1]["verdict"] == "UNKNOWN"
    assert all_report["pairs"][2]["warning_indices"] == [6], all_report
    unpaired = tool.check_all_pairs(UNPAIRED)
    assert unpaired["summary"] == {"pair_count": 2, "pass": 1, "fail": 1, "unknown": 0, "unpaired": 1}, unpaired
    assert unpaired["pairs"][1]["tool_result_index"] is None
    empty = tool.check_all_pairs(NO_PAIR)
    assert empty["summary"]["pair_count"] == 0
    assert "verdict: UNKNOWN" in tool.format_all_report(empty)
    assert tool.summarize_pairs([]) == {"pair_count": 0, "pass": 0, "fail": 0, "unknown": 0, "unpaired": 0}
    print("ok - all pairs")
    by_order = tool.check_all_pairs(INTERLEAVED)
    assert by_order["pairs"][0]["tool_result_index"] == 2, by_order
    assert by_order["pairs"][0]["verdict"] == "UNKNOWN", by_order
    assert by_order["pairs"][1]["tool_result_index"] == 2, by_order
    assert by_order["pairs"][1]["verdict"] == "UNKNOWN", by_order
    assert by_order["summary"] == {"pair_count": 2, "pass": 0, "fail": 0, "unknown": 2, "unpaired": 0}, by_order
    by_name = tool.check_all_pairs(INTERLEAVED, match_names=True)
    assert by_name["pairs"][0]["tool"] == "Bash", by_name
    assert by_name["pairs"][0]["tool_result_index"] == 4, by_name
    assert by_name["pairs"][0]["verdict"] == "PASS", by_name
    assert by_name["pairs"][1]["tool"] == "Edit", by_name
    assert by_name["pairs"][1]["tool_result_index"] == 2, by_name
    assert by_name["pairs"][1]["verdict"] == "UNKNOWN", by_name
    assert by_name["summary"] == {"pair_count": 2, "pass": 1, "fail": 0, "unknown": 1, "unpaired": 0}, by_name
    mismatched = BETWEEN.replace('"tool_result", "tool": "Bash"', '"tool_result", "tool": "Edit"')
    assert mismatched != BETWEEN, mismatched
    named = tool.check_all_pairs(mismatched, match_names=True)
    assert named["summary"]["unpaired"] == 1, named
    assert named["pairs"][0]["verdict"] == "FAIL", named
    plain_named = tool.check_all_pairs(PLAIN, match_names=True)
    assert plain_named["summary"]["pass"] == 1, plain_named
    assert "tool=Bash" in tool.format_all_report(by_name)
    print("ok - match names")
    print("all checks passed")
    return 0

if __name__ == "__main__":
    sys.exit(main())
