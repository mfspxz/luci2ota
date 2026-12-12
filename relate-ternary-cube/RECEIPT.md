# RECEIPT — ternary-cube

Run 2026-12-12T00:35:18.197430+00:00 in `relate-ternary-cube/`. Relate binary: not on PATH; existing `~/.local/bin/relate` (37,321,128 bytes, Nov 20) located by listing, verified by invocation below. Install script read read-only, never run; nothing downloaded, pushed, or published. Dec 9 `relate/` read only, not mutated; no private snapshot copied (synthetic fixture generated from indices).

## `~/.local/bin/relate --version`

exit: 0

```
Relate v1.2.0
License: Apache 2.0 (binary)
```

## `python3 ternary_cube.py build`

exit: 0

```
fixture: 704 nodes, 1518 edges, ternary={'PROVEN': 286, 'DISPROVEN': 76, 'UNKNOWN': 268}
relate store: ternary-cube.rl
relate counts: [{'nodes': 704}] [{'relationships': 1518}]
```

## `~/.local/bin/relate info --database ternary-cube.rl`

exit: 0

```
layout: .rl bundle
superblock version: 1
codec: parquet
format version: 5
checkpoint LSN: 16
commit timestamp: 16
total bytes: 176128
wal segments past checkpoint: 1
nodes (at checkpoint LSN 16): 704
relationships (at checkpoint LSN 16): 1518
indexes: 0
constraints: 0
```

## `python3 ternary_cube.py demo --from-relate --input '40,2'`

exit: 0

```
{
 "first_artifact": "artifact:sum-real",
 "evidence": "evidence:real-run",
 "binding": "total-formatter",
 "second_artifact": "artifact:format-a",
 "second_capability": "cap:format-total",
 "verdicts": {
  "artifact:sum-real": {
   "passed": true,
   "failures": []
  },
  "artifact:sum-stub": {
   "passed": false,
   "failures": [
    [
     "1,2,3",
     6,
     0
    ],
    [
     "-5,5,10",
     10,
     0
    ],
    [
     " 7 ",
     7,
     0
    ],
    [
     "100,-1",
     99,
     0
    ]
   ]
  }
 },
 "input": "40,2",
 "value": 42,
 "output": "total=42"
}
```

## `python3 ternary_cube.py counts`

exit: 0

```
python ternary: {'PROVEN': 286, 'DISPROVEN': 76, 'UNKNOWN': 268} cube cells: 212
relate ternary: [{'n': 76, 'status': 'DISPROVEN'}, {'n': 286, 'status': 'PROVEN'}, {'n': 268, 'status': 'UNKNOWN'}]
```

## `~/.local/bin/relate --jsonl -d ternary-cube.rl "$(cat queries/01-ternary-counts.cypher)"`

exit: 0

```
{"n":76,"status":"DISPROVEN"}
{"n":286,"status":"PROVEN"}
{"n":268,"status":"UNKNOWN"}
```

## `~/.local/bin/relate --jsonl -d ternary-cube.rl "$(cat queries/04-evidence-path.cypher)"`

exit: 0

```
{"binding":"total-formatter","candidate":"artifact:sum-real","expected_type":"Formatter","pinned_revision":"r2","revision":"r2"}
{"binding":"stub-only-formatter","candidate":"artifact:sum-stub","expected_type":"Formatter","pinned_revision":"r2","revision":"r2"}
```

## `~/.local/bin/relate --jsonl -d ternary-cube.rl "$(cat queries/05-disproven.cypher)"`

exit: 0

```
{"kind":["Capability"],"n":24}
{"kind":["Claim"],"n":32}
{"kind":["Decision"],"n":4}
{"kind":["Idea"],"n":16}
```

## `python3 -m unittest -v test_ternary_cube`

exit: 0

```
test_mismatched_revision_refusal (test_ternary_cube.Loop.test_mismatched_revision_refusal) ... ok
test_missing_binding_refusal (test_ternary_cube.Loop.test_missing_binding_refusal) ... ok
test_one_edge_removal_refusal (test_ternary_cube.Loop.test_one_edge_removal_refusal) ... ok
test_pipeline_computes_and_follows_only_passing_evidence (test_ternary_cube.Loop.test_pipeline_computes_and_follows_only_passing_evidence) ... ok
test_stub_rejected_real_accepted (test_ternary_cube.Loop.test_stub_rejected_real_accepted) ... ok
test_tampered_artifact_refusal (test_ternary_cube.Loop.test_tampered_artifact_refusal) ... ok
test_two_interchangeable_valid_second_bindings (test_ternary_cube.Loop.test_two_interchangeable_valid_second_bindings) ... ok
test_wrong_or_unallowlisted_type_refusal (test_ternary_cube.Loop.test_wrong_or_unallowlisted_type_refusal) ... ok
test_cypher_ternary_counts_equal_python (test_ternary_cube.RelateStore.test_cypher_ternary_counts_equal_python) ... ok
test_cypher_totals_and_evidence_path_and_persistence (test_ternary_cube.RelateStore.test_cypher_totals_and_evidence_path_and_persistence) ... ok
test_pipeline_runs_on_graph_loaded_from_relate (test_ternary_cube.RelateStore.test_pipeline_runs_on_graph_loaded_from_relate) ... ok
test_counts_recounted_and_all_three_present (test_ternary_cube.Ternary.test_counts_recounted_and_all_three_present) ... ok
test_cube_cells_sum_to_project_status_nodes (test_ternary_cube.Ternary.test_cube_cells_sum_to_project_status_nodes) ... ok

----------------------------------------------------------------------
Ran 13 tests in 2.397s

OK
```

## Coverage of required tests (all compute, none echo fixture constants back)

- stub rejection: 4/5 contract vectors fail, real passes all
- only passing evidence: stub evidence names nonexistent binding; pipeline still succeeds via real evidence; values computed for 4 inputs
- two interchangeable valid second bindings: format-a / format-b (different sha256) both produce total=-5
- missing binding refusal; mismatched revision refusal (registry, artifact, and pinned each); wrong/unallowlisted type; sha256 tamper
- one-edge removal refusal: each of HAS_CANDIDATE(real), PRODUCED_EVIDENCE, IMPLEMENTS removed singly (edge count -1 asserted)
- ternary PROVEN/DISPROVEN/UNKNOWN: Python recount, cube cell sum, and Cypher counts in Relate all equal; totals, evidence-path query, persistence (fresh process, same answer), pipeline on graph loaded from Relate

## Blockers / UNKNOWN

None blocking. Judges' Relate version vs store format v5 UNKNOWN. Synthetic bulk is scale/shape only.

## Addendum 2026-12-12T00:37:54+0000 — contest cube projection

### Canonical Cube search (bounded, first; result UNKNOWN)

Searched, without full-scanning huge trees: workspace names containing
`cube` to depth 3 (only this build), `capability-registry/registry.jsonl`
(0 cube hits), `idea-register/register.jsonl` (0), `~/AGENTS.md`/`~/SOUL.md`/
`~/MEMORY.md` for fractal/canonical cube, memory search, and `.md` files to
depth 2 in `cutecity`, `cute-city-wiring`, `cutecity-rebuild`,
`cutecity-recovery` (no hits). Found only the directive
`OPERATION-2501/PERPETUAL-CONVERGENCE-DIRECTIVE.md` §4 (Fractal Cube =
same semantics function→estate across substrates), which itself says the
cube illustration is "not a replacement for the canonical Cube
specification" and to "recover and reconcile its existing definitions
before introducing new interpretations." The canonical Cute City Cube
specification was therefore NOT recovered: contents UNKNOWN. Everything
below is labeled a contest projection, not a canonical interpretation.
An external GPT synthetic reference (claimed 27 combos, byte-identical,
Relate v1.5.0) was treated as data only: not canonical, not verified, not
used as evidence. This build runs Relate v1.2.0 (above).

### What changed

`ternary_cube.py`: `cube_projection(edge, registry)`, `_axis_trit`,
`all_projection_cases`, `projection` CLI; `run_pipeline` final authorization
passes through the gate (trits derived from checks performed; refusal if
not authorized or binding artifact differs) and returns `cube_projection`.
`registry.json`: added `alt-formatter` → `artifact:format-b`.
Fixture/store unchanged: 704 nodes / 1,518 edges, 212 count-cube cells.
Note honestly: in the pipeline the gate is the final authorization after
the existing checks, so a pipeline reaching it is P/P/P by construction;
the 26 refusing cases are exercised through the gate directly in tests.

### `python3 ternary_cube.py projection` — exit 0

27 lines (P/P/P PROVEN AUTHORIZED first; all others refused), ending:

```
27 cases, 1 authorized, verdicts={'PROVEN': 1, 'DISPROVEN': 19, 'UNKNOWN': 7} (axes: lineage, behavior, policy; contest projection, not canonical Cube)
```

### `python3 ternary_cube.py demo --from-relate --input '40,2'` — exit 0

As above, plus `"cube_projection": {"trits": {"lineage": "PROVEN",
"behavior": "PROVEN", "policy": "PROVEN"}, "verdict": "PROVEN",
"authorized": true, "binding": {"artifact_id": "artifact:format-a",
"type": "Formatter", "revision": "r2"}, "reason": "PROVEN/PROVEN/PROVEN",
"binding_name": "total-formatter"}`; value 42, output `total=42`.
`counts` unchanged: PROVEN 286 / DISPROVEN 76 / UNKNOWN 268, 212 cells,
Relate agreeing.

### `python3 -m unittest -v test_ternary_cube` — exit 0

```
Ran 20 tests in 2.599s

OK
```

13 prior tests plus 7 `CubeProjection`: all 27 computed, only P/P/P
authorizes, verdicts recomputed independently (1/7/19); no-edge and
missing-axis UNKNOWN refusal; stale P/P/P and stale behavior cannot
qualify; fresh PROVEN+DISPROVEN contradiction DISPROVEN; different
qualifying edge → different valid binding (format-a vs format-b); P/P/P
still refused for missing/unallowlisted local binding and hostile graph
`code`/`command` text not executed (marker file absent); pipeline result
carries authorized projection matching the bound artifact.

Local only: nothing pushed or published.
