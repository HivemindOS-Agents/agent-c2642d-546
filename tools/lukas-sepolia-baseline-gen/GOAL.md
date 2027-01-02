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

Done when: self_test.py passes alone in this folder and the generator
renders a deterministic markdown report listing feeds and liquidity
top-ups from a state object, and rejects malformed state.

## Task status

- Built in this step; awaiting host self-test run.
- Untested: live Sepolia chain state and the real lukas-protocol recorded
  state were not confirmed from here (see README.md).
