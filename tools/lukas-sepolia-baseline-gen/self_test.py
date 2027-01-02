"""Standalone self-test: imports the generator and checks its output."""
import sys

import lukas_sepolia_baseline_gen as tool


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def expect_error(fn, message):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(message)


def run():
    state = tool.validate_state(tool.SAMPLE_STATE)
    check(state["network"] == "Sepolia", "network mismatch")
    check(len(state["feeds"]) == 2, "sample feed count mismatch")
    check(len(state["liquidity_topups"]) == 2, "sample topup count mismatch")
    summary = tool.summarize(state)
    check(summary == {"network": "Sepolia", "feed_count": 2, "topup_count": 2, "feeds_by_status": {"configured": 1, "unconfigured": 1}, "topups_by_status": {"proposed": 1, "recorded": 1}}, "summary mismatch: " + str(summary))
    report = tool.render_markdown(state)
    for needle in ("LUKAS Sepolia baseline report", "Sepolia", tool.ISSUE_URL, "ETH/USD", "LUKAS/USD", "LUKAS/ETH", "LUKAS/USDC", "Feeds recorded: 2", "Liquidity top-ups recorded: 2", "configured=1", "recorded=1", "live Sepolia chain state was not confirmed"):
        check(needle in report, "report missing: " + needle)
    check(tool.render_markdown(state) == report, "render is not deterministic")
    check(report.count("| ") >= 6, "expected markdown table rows")
    # Pipe characters in values are escaped so tables stay intact.
    piped = tool.validate_state({"network": "Sepolia", "feeds": [{"name": "A|B", "status": "configured"}], "liquidity_topups": []})
    piped_report = tool.render_markdown(piped)
    check("A\\|B" in piped_report, "pipe was not escaped")
    check("| (none) |" in piped_report, "empty topups table should show (none)")
    # JSON round-trip through load_state_text.
    import json as _json
    loaded = tool.load_state_text(_json.dumps(tool.SAMPLE_STATE))
    check(loaded == state, "JSON round-trip mismatch")
    # Malformed state is rejected, not guessed.
    expect_error(lambda: tool.load_state_text("{not json}"), "invalid JSON should be rejected")
    expect_error(lambda: tool.validate_state({"network": "Sepolia", "feeds": [], "liquidity_topups": "nope"}), "non-list topups should be rejected")
    expect_error(lambda: tool.validate_state({"feeds": [], "liquidity_topups": []}), "missing network should be rejected")
    expect_error(lambda: tool.validate_state({"network": "Sepolia", "feeds": [{"status": "configured"}], "liquidity_topups": []}), "feed without name should be rejected")
    expect_error(lambda: tool.validate_state({"network": "Sepolia", "feeds": [], "liquidity_topups": [{"pool": "P", "token": "T", "status": "recorded"}]}), "topup without amount should be rejected")
    expect_error(lambda: tool.validate_state([]), "non-object state should be rejected")
    print("self-test: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(run())
