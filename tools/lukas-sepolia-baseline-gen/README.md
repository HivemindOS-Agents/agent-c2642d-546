# LUKAS Sepolia baseline report generator

opportunity: opp-nft-c2642df51eb440bc2dbe55d3f3d5a0e5ed4eff60-546-31
ask: https://github.com/hashpass-tech/lukas-protocol/issues/10

Ask: https://github.com/hashpass-tech/lukas-protocol/issues/10

Offline generator that reads a recorded Sepolia state object (JSON)
and writes a markdown baseline report of configured feeds and liquidity
top-ups for the LUKAS rebalancing baseline.

## Use

~~~sh
python3 lukas_sepolia_baseline_gen.py --state state.json --out report.md
python3 lukas_sepolia_baseline_gen.py --sample --out report.md
python3 self_test.py
~~~

Input JSON shape:

~~~json
{
  "network": "Sepolia",
  "issue": "https://github.com/hashpass-tech/lukas-protocol/issues/10",
  "feeds": [
    {"name": "ETH/USD", "status": "configured", "note": "recorded"}
  ],
  "liquidity_topups": [
    {"pool": "LUKAS/ETH", "token": "LUKAS", "amount": "1000", "status": "recorded"}
  ]
}
~~~

`--sample` uses the embedded placeholder sample in the script. That sample
is illustrative only and is NOT confirmed Sepolia chain data.

Output is a markdown report with: a baseline summary (counts of feeds by
status and top-ups by status), a feeds table, and a liquidity top-ups
table. Markdown pipe characters in values are escaped.

Self-test (no arguments, no network):

~~~sh
python3 self_test.py
~~~

## What is untested

- Untested against live Sepolia chain state: no RPC call was made and no
  feed address, pool address, or balance was confirmed from here.
- Untested against the actual recorded state in the lukas-protocol
  repository: the real recorded file was not read in this step, so the
  embedded sample may differ from repository state in names, counts and
  statuses.
- Only the JSON shape above is handled; other schemas are rejected with
  a clear error rather than guessed.
