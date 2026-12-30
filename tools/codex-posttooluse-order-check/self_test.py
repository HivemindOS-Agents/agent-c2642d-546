"""Self-test for posttooluse_order_check. Run alone: python3 self_test.py"""
import sys

import posttooluse_order_check as tool

BETWEEN = "\n".join(
    [
        '{"type": "tool_call", "tool": "Bash"}',
        '{"type": "warning", "text": "saved warning"}',
        '{"type": "tool_result", "tool": "Bash"}',
    ]
)
AFTER = "\n".join(
    [
        '{"type": "tool_call", "tool": "Bash"}',
        '{"type": "tool_result", "tool": "Bash"}',
        '{"type": "warning", "text": "saved warning"}',
    ]
)
BEFORE = "\n".join(
    [
        '{"type": "warning", "text": "saved warning"}',
        '{"type": "tool_call", "tool": "Bash"}',
        '{"type": "tool_result", "tool": "Bash"}',
    ]
)
MISSING = "\n".join(
    [
        '{"type": "tool_call", "tool": "Bash"}',
        '{"type": "tool_result", "tool": "Bash"}',
    ]
)
PLAIN = "tool_call Bash\nwarning saved\ntool_result Bash\n"
NO_PAIR = '{"type": "warning", "text": "saved warning"}\n'


def check(name, text, verdict, position, call, warning, result):
    report = tool.check_order(text)
    assert report["verdict"] == verdict, (name, report)
    assert report["warning_position"] == position, (name, report)
    assert report["tool_call_index"] == call, (name, report)
    assert report["warning_index"] == warning, (name, report)
    assert report["tool_result_index"] == result, (name, report)
    rendered = tool.format_report(report)
    assert verdict in rendered, (name, rendered)
    print("ok - " + name)


def main():
    check("between", BETWEEN, "PASS", "between tool_call and tool_result", 0, 1, 2)
    check("after", AFTER, "FAIL", "after tool_result", 0, 2, 1)
    check("before", BEFORE, "FAIL", "before tool_call", 1, 0, 2)
    check("missing", MISSING, "UNKNOWN", "missing", 0, None, 1)
    check("plain text", PLAIN, "PASS", "between tool_call and tool_result", 0, 1, 2)
    check("no pair", NO_PAIR, "FAIL", "unknown (no tool call/result pair)", None, 0, None)
    events = tool.parse_transcript(BETWEEN + "\nnoise line\n")
    assert len(events) == 3, events
    assert tool.classify_line("") is None
    assert tool.classify_line('{"type": "other"}') is None
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
