# Ternary Cube — prove it, then follow the evidence

Agent memory usually fails two ways: it cannot say what it does not know,
and it trusts whatever code is lying around. This is a persistent
[Relate](https://relatedb.ai) graph that fixes both, with the second fix
executable rather than asserted.

**Ternary, at scale.** 704 nodes / 1,518 edges — capabilities, claims,
ideas, decisions, projects, evidence, artifacts. Every claim-like node is
`PROVEN` (286), `DISPROVEN` (76), or `UNKNOWN` (268). Built is not proven;
disproven is an answer, not a deletion. The "cube" is the sliceable count
space `(label, status, project)` — 212 populated cells, one Cypher query
(`queries/02-cube.cypher`). Honest scope: the bulk fixture is **synthetic
and public-safe**, generated deterministically from indices at the scale of
our earlier Diogenes estate graph (703 / 1,765). No private snapshot is
copied, and no synthetic node pretends to be a real record.

**Prove-then-follow-evidence.** On top of the graph sits one real loop:

```
cap:sum-csv ──HAS_CANDIDATE──▶ artifact:sum-stub   (returns 0; verifier REJECTS)
            └──HAS_CANDIDATE──▶ artifact:sum-real   (verifier ACCEPTS)
artifact:sum-real ──PRODUCED_EVIDENCE──▶ evidence:real-run
        {binding: "total-formatter", expected_type: "Formatter", pinned_revision: "r2"}
registry.json["total-formatter"] ──typed, allowlisted──▶ artifact:format-a (or -b)
artifact:format-a ──IMPLEMENTS──▶ cap:format-total  (verified before use)
```

- The verifier **runs** each artifact file against its capability's
  contract vectors (after a sha256 check against the graph). The stub fails
  4 of 5 vectors.
- Evidence is followed **only** from the passing artifact. The stub has an
  evidence edge too, naming a binding that does not exist — if unproven
  evidence were ever followed, the pipeline would refuse.
- The second artifact is discovered **only** through the registry binding
  the evidence names. No artifact id is hardcoded in the pipeline; pointing
  the same binding at `format-b`, an independent implementation, works
  unchanged.
- Binding type must be allowlisted and agree across evidence, registry, and
  artifact; pinned, registry, and artifact revisions must all agree.
- Missing edge, missing binding, wrong type, mismatched revision, tampered
  file: **refusal**, never a fallback. Each is a test, including removing
  exactly one critical edge at a time.

**Contest cube projection (27 cases) — not the canonical Cube.** A second,
explicitly contest-scoped projection gates a candidate edge on three trits
`(lineage, behavior, policy permission)`, each `PROVEN`/`DISPROVEN`/`UNKNOWN`
= 27 cases, all computed (`python3 ternary_cube.py projection`): exactly
**1 authorized** (`PROVEN/PROVEN/PROVEN`), 19 `DISPROVEN`, 7 `UNKNOWN`.
Only all-PROVEN permits a local typed registry binding; no edge or a missing
axis is `UNKNOWN`/refusal; a fresh contradiction is `DISPROVEN`; stale
evidence cannot qualify (stale P/P/P is `UNKNOWN`); a different qualifying
edge yields a different valid binding (`total-formatter`→`format-a`,
`alt-formatter`→`format-b`); graph text is never executed — the gate reads
only the binding name and trit records, and the binding is a key lookup in
the local allowlisted registry (tested with a hostile `code`/`command`
field that must not run). The pipeline's final authorization passes through
this gate, with trits derived from checks actually performed (evidence edge
from the sha256-verified passing artifact; both contracts run; allowlisted
type/revision agreement), not asserted by the graph. Labeling, honestly:
this projection and the `(label, status, project)` count cube above are
**not** the estate's canonical Cute City / Fractal Cube specification.
That spec was not recovered in a bounded search (see `RECEIPT.md`); its
contents are `UNKNOWN` here, and no synthetic external reference is treated
as canonical or as evidence for this build (Relate v1.2.0, as run).

## Run it

Python 3 stdlib only. Relate CLI v1.2.0 used here (found at
`~/.local/bin/relate`; `$RELATE_BIN` or PATH also work). Without Relate the
fixture, pipeline, and non-store tests still run, and the build says so.

```sh
python3 ternary_cube.py build                 # data/fixture.json + ternary-cube.rl
python3 ternary_cube.py demo --from-relate --input '40,2'
python3 ternary_cube.py counts
python3 ternary_cube.py projection            # all 27 trit cases, 1 authorized
python3 -m unittest -v test_ternary_cube
relate --jsonl -d ternary-cube.rl "$(cat queries/01-ternary-counts.cypher)"
```

`--from-relate` loads the whole graph back out of the `.rl` store in two
Cypher queries and runs the pipeline on that — the store is the source, not
a side copy.

## Files

`ternary_cube.py` (fixture, graph, verifier, pipeline, Relate load/query) ·
`artifacts/` (stub, real, two interchangeable formatters) · `registry.json`
(typed allowlisted bindings) · `queries/*.cypher` · `data/fixture.json` ·
`ternary-cube.rl` (persistent store) · `test_ternary_cube.py` · `RECEIPT.md`
(exact commands, outputs, exit codes).

## Not claimed

The synthetic bulk proves scale and query shape, not real-world memory
quality. The contract vectors are small and hand-written; this is a
mechanism demo, not a general program verifier. Artifacts are trusted local
files under `artifacts/` (path- and sha256-checked), not sandboxed
third-party code.
