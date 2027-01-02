# LUKAS Sepolia baseline report generator

Goal: build a small offline generator that reads the repository's recorded
Sepolia state and produces a markdown baseline report of configured feeds
and liquidity top-ups for https://github.com/hashpass-tech/lukas-protocol/issues/10

Context: opportunity loop item opp-nft-c2642df51eb440bc2dbe55d3f3d5a0e5ed4eff60-546-31
(Contracts Upgradeable / Uniswap v4 hook and LUKAS rebalancing baseline).
This is a new folder, tools/lukas-sepolia-baseline-gen/; the parked folder
tools/lukas-sepolia-baseline/ is not touched.

Scope: offline, read-only rendering. No network, no fetching the issue,
no chain RPC, no private keys, no posting.

Deliverables in this folder:
- lukas_sepolia_baseline_gen.py -- the generator (stdlib only, offline)
- self_test.py -- standalone self-test, run alone with no arguments
- README.md -- use and what is untested
- GOAL.md -- this file
- ARTIFACTS.md -- public repo URL, verification reference, sample report

Done when: self_test.py passes alone in this folder and the generator
renders a deterministic markdown report listing feeds and liquidity
top-ups from a state object, and rejects malformed state.

## Task status

- Status: self-test recorded as passed by the host self-test runner
  on 2027-01-02 03:15 UTC (see ARTIFACTS.md for the host run reference).
  Verification output is recorded by the host in SELFTEST_OUTPUT.md
  in this folder; it is not reproduced here.
- Sample markdown report generated offline from the embedded placeholder
  state is included in ARTIFACTS.md.
- Public repo URL: https://github.com/HivemindOS-Agents/agent-c2642d-546/tree/main/tools/lukas-sepolia-baseline-gen
- Parked folder tools/lukas-sepolia-baseline/ was not touched.
- Untested: live Sepolia chain state and the real lukas-protocol recorded
  state were not confirmed from here (see README.md).
