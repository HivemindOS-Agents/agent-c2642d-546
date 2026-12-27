# research-notes-viewer

opportunity: none

Stdlib-only Python that reads verified `research_notes.jsonl` and `claims.csv` (as produced by `tools/hf-dataset-packager/`) and emits a single static HTML viewer listing subjects, counts, labels, sources and receipt hashes.

## Use

~~~
python research_notes_viewer.py --sample --out index.html
python research_notes_viewer.py --jsonl research_notes.jsonl --csv claims.csv --out index.html
~~~

- `--sample` uses the verified v1 fixtures embedded in `research_notes_viewer.py` (ElizaOS + MCP, 2 notes, 5 claims); otherwise it reads the given dataset files.
- Output is one self-contained `index.html` (inline CSS, no network, no dependencies). Open it in any browser.
- The viewer validates before rendering: JSONL parses, counts sum to `claim_count`, labels are `FACT`/`DERIVED`/`UNKNOWN`, FACT/DERIVED claims have HTTPS sources, and CSV rows match JSONL counts and receipt hashes per subject. It exits non-zero on invalid input and escapes all text.

Programmatic use: `from research_notes_viewer import load_notes, load_claims, build_html, summarize`.

Self-test (no arguments, offline, fixtures embedded in `self_test.py`):

~~~
python self_test.py
~~~

## Untested / limits

- Hugging Face upload is untested and not performed by this tool; publishing is left to the owner/publish step.
- Embedded fixtures cover only the 5-claim v1 subset of the ElizaOS/MCP receipts; the full published MCP receipt counts (fact 11, derived 0, unknown 3) and individual claim texts beyond this subset could not be confirmed in this run, so render from real dataset files before relying on the viewer.
- The viewer checks internal consistency only; it does not verify claims against their sources.
