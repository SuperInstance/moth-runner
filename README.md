# moth-runner

**P0 #4: the adversarial runner.** Campaigns run `moth-cells` hunter
genomes over `moth-corpus` terrain under a homeostatic admission throttle.
The product is what the runner **saw**: `witness.jsonl` — append-only,
chain-sealed testimony.

## What the witness is

A witness who rewrites testimony is a liar. `witness.jsonl` only appends;
every row carries FNV-1a-64 row/chain hashes over canonical JSON and
`verify` re-derives the whole chain. The witness records:

- **admissions** — every genome slot decision, `granted` or `refused`,
  always with a `reason`. No hunter runs without a witnessed admission.
- **throttle decisions** — window moves, with before/after and reason.
- **throttle holds** — refusals (`event=throttle_hold`) explaining why the
  window did NOT move. A hold without a reason is a rumor.
- **campaign results** — counts the runner takes from the walks:
  moves, findings, refusals, deaths, dormancies, decoys resisted.

## The throttle (homeostatic, evidence-gated)

The throttle consumes ONLY what is in the witness (`quality_signals()` sums
the counts in its own `CAMPAIGN/v1` rows), never a hunter's claims. Policy,
deterministic:

- window ∈ [1, 8], moves by at most ±1 per decision
- **expand** iff ≥2 campaigns completed AND chain verifies AND
  starvation < 100 deaths/1k moves
- **contract** iff starvation ≥ 300/1k, or chain broken
- otherwise **hold** — witnessed as a refusal with the reason

Expansion on a guess is rounding up; the throttle refuses to round. A decision
is made before each admitted genome, and the window that changes applies from
the next campaign.

## What the witness can and cannot swear to

`verify` catches a row that was edited, inserted, reordered, duplicated, or
removed from the start or middle. It re-derives hashes, not counts: it cannot
tell whether a campaign summary was true when written. A hash chain alone also
cannot show **removal of the newest rows** (what is left is still a valid
chain) or **a rewrite of the whole chain** (anyone can recompute it). For that,
keep the latest `chain_hash` and row count somewhere the writer cannot change,
and compare. FNV-1a is a checksum, not a cryptographic hash. In this repo the
outside witness to the demo file is git: CI regenerates it and compares.

Writers on one POSIX machine take a file lock (none on Windows). Rows are not
`fsync`ed. A crash mid-write leaves a torn last line: `verify` reports it and
`run` will not append until the partial line is removed.

## Cross-repo crash that built this repo

The boredom-honesty doctrine test here caught a **latent kernel crash in
moth-cells**: `event.get("reason", event["type"])` evaluates the default
eagerly, so walk-level dormancy booking crashed on any event lacking
`type`. Unit-tested green, path unreachable. Fixed in moth-cells PR #1
(`refusal_row` reason fallback) with a walk-level regression test. This
is why the runner exists: doctrines tested at campaign level catch what
module tests cannot see.

## Family position

```
moth-ledger    envelopes + chain law + verify            (main)
moth-corpus    CorpusIndex: repos → receipted surface     (main)
moth-honest    the evaluator: planted truth, honest cost  (main)
moth-cells     kernel 1: cellular predation              (main)
moth-runner    campaigns + witness + throttle            (this repo)
```

Dependency: `moth-cells` (git, `@main`). Receipts, not dependencies, for
everything else.

## Usage

Python 3.10 or newer, and git (the kernel is installed from GitHub):

```bash
git clone https://github.com/SuperInstance/moth-runner.git && cd moth-runner
pip install -e .   # in a virtualenv; pulls moth-cells
echo '{"genomes": [{"seed": 161, "move_weights": [49152, 16384], "attention_bias": 8192}]}' > genomes.json
moth-runner run --name probe --corpus examples/_demo/corpus.jsonl \
    --genomes genomes.json --ticks 40 --probe-at 5 --witness witness.jsonl
moth-runner verify witness.jsonl
moth-runner signals witness.jsonl
```

The corpus is the demo's six-cell terrain; point `--corpus` at your own.

## Demo

`python examples/demo_campaigns.py` runs three campaigns over a synthetic
6-cell terrain with a decoy; the sealed witness ships in-repo
(`examples/witness.jsonl`, 17 WITNESS + 3 CAMPAIGN rows) and CI
regenerates it and refuses drift. Honest outcome: hunters find the
terrain's hottest cell, refuse it (`decoys_resisted=2` per campaign),
the window holds four times on insufficient evidence (witnessed), then
expands 2→3→4 with the reason on the chain.

## Tests

18 green (measured 2026-12-23, Python 3.13): witness append/verify/tamper, persistence, admission
granted+refused witnessed with reasons, window caps, evidence-gated
expansion, starvation contraction, broken-chain contraction, signal
re-derivation, honest campaign counts, CLI roundtrip, and the
boredom-honesty doctrine; plus two writers, lost newline, torn and junk
lines, missing file, and the window floor.

```bash
pip install pytest
python -m pytest
```

## License

MIT, see [LICENSE](./LICENSE).
