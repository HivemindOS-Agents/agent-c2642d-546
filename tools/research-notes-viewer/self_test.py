"""Standalone self-test: imports the viewer and checks HTML output."""
import research_notes_viewer as viewer


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def run():
    notes = viewer.load_notes(viewer.SAMPLE_JSONL)
    claims = viewer.load_claims(viewer.SAMPLE_CSV)
    check(len(notes) == 2, "expected 2 notes")
    check(len(claims) == 5, "expected 5 claims")
    check([n["subject"] for n in notes] == ["ElizaOS", "Model Context Protocol (MCP)"], "subjects mismatch")
    check(notes[0]["counts"] == {"fact": 1, "derived": 1, "unknown": 1}, "ElizaOS counts mismatch")
    check(notes[1]["counts"] == {"fact": 1, "derived": 0, "unknown": 1}, "MCP counts mismatch")
    check(notes[0]["receipt_hash"].startswith("0x61e9"), "ElizaOS hash not preserved")
    check(notes[1]["receipt_hash"] == "0xa4347f54991f7dee47ae053e7f6dee326a1e37880615da10e550a5ecf2995ef7", "MCP hash mismatch")
    check(viewer.validate(notes, claims) == [], "sample should validate clean")
    summary = viewer.summarize(notes, claims)
    check(summary == {"note_count": 2, "claim_count": 5, "subjects": ["ElizaOS", "Model Context Protocol (MCP)"], "totals": {"FACT": 2, "DERIVED": 1, "UNKNOWN": 2}}, "summary mismatch")
    page = viewer.build_html(notes, claims)
    for needle in ("ElizaOS", "Model Context Protocol (MCP)", "FACT", "DERIVED", "UNKNOWN", "0x61e97e6c", "0xa4347f54", "https://github.com/elizaOS/eliza", "https://arxiv.org/html/2503.23278", "Notes: 2", "Claims: 5"):
        check(needle in page, "html missing: " + needle)
    check(page.count("<tr class=") == 5, "expected 5 claim rows in html")
    check(viewer.build_html(notes, claims) == page, "build_html not deterministic")
    # Escaping: injected markup in a claim must be escaped, not rendered.
    evil_csv = viewer.SAMPLE_CSV.replace("Code-vs-token gap creates confusion.", "<script>alert(1)</script>")
    evil_page = viewer.build_html(viewer.load_notes(viewer.SAMPLE_JSONL), viewer.load_claims(evil_csv))
    check("<script>alert(1)</script>" not in evil_page, "html injection not escaped")
    check("&lt;script&gt;" in evil_page, "escaped text missing")
    # Corrupted inputs are rejected.
    bad_csv = viewer.SAMPLE_CSV.replace("FACT", "GUESS", 1)
    try:
        viewer.load_claims(bad_csv)
        raise AssertionError("bad label should be rejected")
    except ValueError:
        pass
    bad_csv2 = viewer.SAMPLE_CSV.replace("https://", "http://", 1)
    try:
        viewer.load_claims(bad_csv2)
        raise AssertionError("non-https source should be rejected")
    except ValueError:
        pass
    try:
        viewer.load_notes("{not json}\n")
        raise AssertionError("invalid JSON should be rejected")
    except ValueError:
        pass
    truncated = viewer.SAMPLE_CSV.splitlines()[0] + "\n" + viewer.SAMPLE_CSV.splitlines()[1] + "\n"
    try:
        viewer.build_html(notes, viewer.load_claims(truncated))
        raise AssertionError("count mismatch should be rejected")
    except ValueError:
        pass
    print("self-test: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
