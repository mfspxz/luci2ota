#!/usr/bin/env python3
"""Ternary Cube: Diogenes-scale ternary graph + prove-then-follow-evidence.

Synthetic, public-safe fixture at Diogenes scale (the Dec 9 Diogenes store
had 703 nodes / 1,765 edges; NO private estate snapshot is copied here --
every synthetic node is generated below from its index). On top of the
ternary graph (PROVEN / DISPROVEN / UNKNOWN) sits one executable loop:

  capability --HAS_CANDIDATE--> stub artifact  (verifier REJECTS it)
                             \\-> real artifact  (verifier ACCEPTS it)
  real --PRODUCED_EVIDENCE--> evidence {binding, expected_type, pinned_revision}
  evidence.binding --typed allowlisted registry--> second artifact
  second --IMPLEMENTS--> second capability (verified against its contract)

Discovery rules, all enforced in code and tested:
  * evidence is followed ONLY from an artifact that passed its contract
    vectors (the stub has an evidence edge too; it is never followed);
  * the second artifact is found ONLY through the registry binding named
    by the evidence -- no artifact id is hardcoded in the pipeline;
  * the binding type must be allowlisted and agree with the evidence and
    the artifact; pinned / registry / artifact revisions must all agree;
  * any missing critical edge, binding, or revision match is a refusal,
    never a fallback.

Python stdlib only. Relate (if found) holds the same graph in a persistent
.rl store, queried in Cypher; the verifier itself is deterministic Python.
"""
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATUSES = ("PROVEN", "DISPROVEN", "UNKNOWN")
ALLOWED_TYPES = {"Summer", "Formatter"}   # registry types we will ever bind

class PipelineRefusal(Exception):
    """A refusal is a result, not a crash: the loop will not guess."""

# ------------------------------------------------------------------ fixture
def _status(i, proven, unknown):
    r = i % 10
    return "PROVEN" if r < proven else "UNKNOWN" if r < proven + unknown else "DISPROVEN"

def _sha(rel):
    return hashlib.sha256((HERE / rel).read_bytes()).hexdigest()

def build_fixture():
    nodes, edges = {}, []
    def node(nid, label, **p):
        nodes[nid] = {"id": nid, "label": label, "props": {k: v for k, v in p.items() if v is not None}}
    def edge(a, rel, b):
        edges.append({"from": a, "rel": rel, "to": b})

    for i in range(24):
        node(f"project:{i:02d}", "Project", name=f"synthetic-project-{i:02d}")
    for i in range(48):
        node(f"evidence:pool-{i:02d}", "Evidence", name=f"synthetic-evidence-{i:02d}", kind="record")
    # Synthetic ternary bulk. Status is a pure function of index: built is
    # not proven, and DISPROVEN is a first-class answer, not a deletion.
    for i in range(240):
        n = f"cap:syn-{i:03d}"
        node(n, "Capability", name=f"synthetic-capability-{i:03d}", status=_status(i, 6, 3))
        edge(n, "PART_OF", f"project:{i % 24:02d}")
        edge(n, "SUPPORTED_BY", f"evidence:pool-{i % 48:02d}")
        if i >= 24:
            edge(n, "SUPERSEDES", f"cap:syn-{i-24:03d}")
    for i in range(168):
        n = f"claim:syn-{i:03d}"
        node(n, "Claim", name=f"synthetic-claim-{i:03d}", status=_status(i, 5, 3))
        edge(n, "PART_OF", f"project:{i % 24:02d}")
        edge(n, "SUPPORTED_BY", f"evidence:pool-{(i*7) % 48:02d}")
    for i in range(168):
        n = f"idea:syn-{i:03d}"
        node(n, "Idea", name=f"synthetic-idea-{i:03d}", status=_status(i, 1, 8))
        edge(n, "PART_OF", f"project:{i % 24:02d}")
        edge(n, "RELATED_TO", f"idea:syn-{(i+1) % 168:03d}")
    for i in range(48):
        n = f"decision:syn-{i:02d}"
        node(n, "Decision", name=f"synthetic-decision-{i:02d}", status=_status(i, 8, 1))
        edge(n, "PART_OF", f"project:{i % 24:02d}")
        edge(n, "ABOUT", f"project:{(i+1) % 24:02d}")
        edge(n, "SUPPORTED_BY", f"evidence:pool-{i:02d}")

    # ---- the executable core (real code in artifacts/, real contracts) ----
    sum_vectors = [["1,2,3", 6], ["", 0], ["-5,5,10", 10], [" 7 ", 7], ["100,-1", 99]]
    fmt_vectors = [[6, "total=6"], [0, "total=0"], [-3, "total=-3"], [99, "total=99"]]
    node("cap:sum-csv", "Capability", name="sum-csv", status="UNKNOWN",
         contract_json=json.dumps(sum_vectors))
    node("cap:format-total", "Capability", name="format-total", status="UNKNOWN",
         contract_json=json.dumps(fmt_vectors))
    for aid, rel, typ, rev in [
            ("artifact:sum-stub", "artifacts/sum_stub.py", "Summer", "r2"),
            ("artifact:sum-real", "artifacts/sum_real.py", "Summer", "r2"),
            ("artifact:format-a", "artifacts/format_a.py", "Formatter", "r2"),
            ("artifact:format-b", "artifacts/format_b.py", "Formatter", "r2")]:
        node(aid, "Artifact", name=aid.split(":")[1], status="UNKNOWN",
             path=rel, sha256=_sha(rel), artifact_type=typ, revision=rev)
    edge("cap:sum-csv", "HAS_CANDIDATE", "artifact:sum-stub")
    edge("cap:sum-csv", "HAS_CANDIDATE", "artifact:sum-real")
    edge("artifact:format-a", "IMPLEMENTS", "cap:format-total")
    edge("artifact:format-b", "IMPLEMENTS", "cap:format-total")
    # The stub's evidence names a binding that does not exist: if discovery
    # ever followed unproven evidence, the pipeline would refuse.
    node("evidence:stub-run", "Evidence", name="stub-run", kind="run",
         binding="stub-only-formatter", expected_type="Formatter", pinned_revision="r2")
    node("evidence:real-run", "Evidence", name="real-run", kind="run",
         binding="total-formatter", expected_type="Formatter", pinned_revision="r2")
    edge("artifact:sum-stub", "PRODUCED_EVIDENCE", "evidence:stub-run")
    edge("artifact:sum-real", "PRODUCED_EVIDENCE", "evidence:real-run")
    return {"nodes": list(nodes.values()), "edges": edges}

# -------------------------------------------------------------------- graph
class Graph:
    def __init__(self, fixture):
        self.nodes = {n["id"]: n for n in fixture["nodes"]}
        self.edges = list(fixture["edges"])
    def out(self, src, rel):
        return [e["to"] for e in self.edges if e["from"] == src and e["rel"] == rel]
    def props(self, nid):
        if nid not in self.nodes:
            raise PipelineRefusal(f"missing node {nid}")
        return self.nodes[nid]["props"]
    def ternary_counts(self):
        c = Counter(n["props"]["status"] for n in self.nodes.values() if "status" in n["props"])
        return {s: c.get(s, 0) for s in STATUSES}
    def cube(self):
        """(label, status, project) -> count, for status nodes in a project."""
        proj = {e["from"]: e["to"] for e in self.edges if e["rel"] == "PART_OF"}
        c = Counter()
        for n in self.nodes.values():
            if "status" in n["props"] and n["id"] in proj:
                c[(n["label"], n["props"]["status"], proj[n["id"]])] += 1
        return dict(c)

# ------------------------------------------------- contest cube projection
# CONTEST PROJECTION, not the canonical Cute City Cube: three trits
# (lineage, behavior, policy permission) = 27 cases. The canonical Cube
# specification was not recovered in a bounded estate search (RECEIPT.md),
# so its contents are UNKNOWN here and nothing below claims to be it.
# Distinct also from Graph.cube(), the (label, status, project) count space.
PROJECTION_AXES = ("lineage", "behavior", "policy")

def _axis_trit(records):
    """One axis from its evidence records [{status, stale}, ...].
    Only fresh records decide: stale evidence cannot qualify (a stale
    PROVEN is not PROVEN). A fresh DISPROVEN -- including a fresh
    PROVEN+DISPROVEN contradiction -- is DISPROVEN. No fresh decisive
    record is UNKNOWN, never a default yes."""
    fresh = set()
    for r in records or []:
        if r.get("status") not in STATUSES:
            raise PipelineRefusal(f"invalid trit status {r.get('status')!r}")
        if not r.get("stale"):
            fresh.add(r["status"])
    if "DISPROVEN" in fresh:
        return "DISPROVEN"
    return "PROVEN" if "PROVEN" in fresh else "UNKNOWN"

def cube_projection(edge, registry):
    """Gate one candidate edge. edge=None (no edge) is UNKNOWN/refusal.
    Only PROVEN/PROVEN/PROVEN authorizes, and then only the local typed
    registry binding the edge names -- the binding is a dict key lookup
    in `registry`, its type must be allowlisted, and no other graph
    field is read, let alone executed (graph text is data, never code)."""
    if edge is None:
        return {"trits": {a: "UNKNOWN" for a in PROJECTION_AXES},
                "verdict": "UNKNOWN", "authorized": False, "binding": None,
                "reason": "no edge"}
    ev = edge.get("evidence") or {}
    trits = {a: _axis_trit(ev.get(a)) for a in PROJECTION_AXES}
    vals = set(trits.values())
    verdict = ("DISPROVEN" if "DISPROVEN" in vals
               else "PROVEN" if vals == {"PROVEN"} else "UNKNOWN")
    out = {"trits": trits, "verdict": verdict, "authorized": False,
           "binding": None, "reason": f"verdict {verdict}"}
    if verdict != "PROVEN":
        return out
    binding = registry.get(edge.get("binding"))
    if binding is None:
        out["reason"] = f"missing registry binding {edge.get('binding')!r}"
    elif binding.get("type") not in ALLOWED_TYPES:
        out["reason"] = f"binding type {binding.get('type')!r} not allowlisted"
    else:
        out.update(authorized=True, binding=dict(binding),
                   binding_name=edge["binding"], reason="PROVEN/PROVEN/PROVEN")
    return out

def all_projection_cases(registry, binding="total-formatter"):
    """All 3^3 fresh single-record cases, computed through the gate."""
    import itertools
    cases = []
    for combo in itertools.product(STATUSES, repeat=3):
        edge = {"binding": binding, "evidence": {
            a: [{"status": s, "stale": False}]
            for a, s in zip(PROJECTION_AXES, combo)}}
        cases.append({"combo": combo, **cube_projection(edge, registry)})
    return cases

# ----------------------------------------------------------------- verifier
def load_artifact(props):
    path = (HERE / props["path"]).resolve()
    if HERE / "artifacts" not in path.parents:
        raise PipelineRefusal(f"artifact path outside artifacts/: {props['path']}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != props["sha256"]:
        raise PipelineRefusal(f"sha256 mismatch for {props['path']}")
    spec = importlib.util.spec_from_file_location("artifact_" + path.stem, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.run

def verify(graph, artifact_id, capability_id):
    """Actually run every contract vector. Returns (passed, failures)."""
    run = load_artifact(graph.props(artifact_id))
    failures = []
    for given, expected in json.loads(graph.props(capability_id)["contract_json"]):
        try:
            got = run(given)
        except Exception as e:                       # a crash is a failure
            failures.append((given, expected, f"{type(e).__name__}: {e}")); continue
        if got != expected:
            failures.append((given, expected, got))
    return (not failures), failures

def run_pipeline(graph, registry, text, capability_id="cap:sum-csv"):
    candidates = sorted(graph.out(capability_id, "HAS_CANDIDATE"))
    if not candidates:
        raise PipelineRefusal(f"no HAS_CANDIDATE edge from {capability_id}")
    verdicts, passing = {}, []
    for aid in candidates:
        ok, failures = verify(graph, aid, capability_id)
        verdicts[aid] = {"passed": ok, "failures": failures}
        if ok:
            passing.append(aid)
    if not passing:
        raise PipelineRefusal(f"no candidate passed verification: {verdicts}")
    if len(passing) > 1:
        raise PipelineRefusal(f"ambiguous: multiple passing candidates {passing}")
    first = passing[0]

    ev_ids = graph.out(first, "PRODUCED_EVIDENCE")   # ONLY passing evidence
    if len(ev_ids) != 1:
        raise PipelineRefusal(f"passing artifact {first} has {len(ev_ids)} PRODUCED_EVIDENCE edges, need 1")
    ev = graph.props(ev_ids[0])

    binding = registry.get(ev["binding"])            # registry, not a join
    if binding is None:
        raise PipelineRefusal(f"missing registry binding {ev['binding']!r}")
    if binding["type"] not in ALLOWED_TYPES:
        raise PipelineRefusal(f"binding type {binding['type']!r} not allowlisted")
    if binding["type"] != ev["expected_type"]:
        raise PipelineRefusal(f"type mismatch: evidence {ev['expected_type']} vs registry {binding['type']}")
    second = binding["artifact_id"]
    sp = graph.props(second)
    if sp.get("artifact_type") != binding["type"]:
        raise PipelineRefusal(f"artifact {second} type {sp.get('artifact_type')} != binding {binding['type']}")
    if not (ev["pinned_revision"] == binding["revision"] == sp.get("revision")):
        raise PipelineRefusal(
            f"revision mismatch: pinned={ev['pinned_revision']} registry={binding['revision']} artifact={sp.get('revision')}")
    caps = graph.out(second, "IMPLEMENTS")
    if len(caps) != 1:
        raise PipelineRefusal(f"second artifact {second} has {len(caps)} IMPLEMENTS edges, need 1")
    ok, failures = verify(graph, second, caps[0])
    if not ok:
        raise PipelineRefusal(f"second artifact {second} failed its contract: {failures}")

    # Final authorization through the contest cube projection, trits derived
    # from what was actually checked above, not asserted by the graph:
    # lineage = exactly one PRODUCED_EVIDENCE edge from the sha256-verified
    # passing artifact; behavior = both artifacts ran their contract
    # vectors; policy = allowlisted type + type/revision agreement.
    projection = cube_projection(
        {"binding": ev["binding"], "evidence": {
            a: [{"status": "PROVEN", "stale": False}] for a in PROJECTION_AXES}},
        registry)
    if not projection["authorized"] or projection["binding"]["artifact_id"] != second:
        raise PipelineRefusal(f"cube projection did not authorize binding: {projection}")
    value = load_artifact(graph.props(first))(text)
    return {"first_artifact": first, "evidence": ev_ids[0], "binding": ev["binding"],
            "cube_projection": projection,
            "second_artifact": second, "second_capability": caps[0],
            "verdicts": verdicts, "input": text, "value": value,
            "output": load_artifact(sp)(value)}

# ------------------------------------------------------------------- Relate
def relate_bin():
    p = os.environ.get("RELATE_BIN") or shutil.which("relate") or str(Path.home() / ".local/bin/relate")
    return p if Path(p).exists() else None

def cypher(store, statement, rows=None):
    b = relate_bin()
    if not b:
        raise PipelineRefusal("relate binary not found (PATH, $RELATE_BIN, ~/.local/bin/relate)")
    cmd = [b, "--jsonl", "--database", str(store)]
    if rows is not None:
        cmd += ["--param", "rows=" + json.dumps(rows)]
    cmd.append(statement)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"relate failed ({r.returncode}): {r.stderr.strip()}\n{statement[:200]}")
    return [json.loads(l) for l in r.stdout.splitlines() if l.strip()]

def build_store(fixture, store):
    store = Path(store)
    if store.exists():
        store.unlink()
    by = {}
    for n in fixture["nodes"]:
        by.setdefault(n["label"], []).append({"id": n["id"], **n["props"]})
    for label, rows in sorted(by.items()):
        for i in range(0, len(rows), 500):
            cypher(store, f"UNWIND $rows AS r CREATE (n:{label}) SET n = r", rows[i:i+500])
    by = {}
    for e in fixture["edges"]:
        by.setdefault(e["rel"], []).append(e)
    for rel, rows in sorted(by.items()):
        for i in range(0, len(rows), 500):
            cypher(store, f"UNWIND $rows AS r MATCH (a {{id: r.from}}), (b {{id: r.to}}) "
                          f"CREATE (a)-[:{rel}]->(b)", rows[i:i+500])
    return store

def graph_from_relate(store):
    """Load the whole graph back out of Relate: the store is the source,
    not a side copy. Two Cypher queries, fresh process each."""
    nodes = []
    for r in cypher(store, "MATCH (n) RETURN labels(n) AS l, properties(n) AS p"):
        props = dict(r["p"]); nid = props.pop("id")
        nodes.append({"id": nid, "label": r["l"][0], "props": props})
    edges = [{"from": r["f"], "rel": r["rel"], "to": r["t"]} for r in
             cypher(store, "MATCH (a)-[r]->(b) RETURN a.id AS f, type(r) AS rel, b.id AS t")]
    return Graph({"nodes": nodes, "edges": edges})

TERNARY_CYPHER = ("MATCH (n) WHERE n.status IS NOT NULL "
                  "RETURN n.status AS status, count(n) AS n ORDER BY status")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "demo", "counts", "projection"])
    ap.add_argument("--input", default="1,2,3")
    ap.add_argument("--from-relate", action="store_true",
                    help="demo: load the graph from ternary-cube.rl instead of the fixture")
    a = ap.parse_args()
    fixture = build_fixture()
    if a.cmd == "build":
        (HERE / "data").mkdir(exist_ok=True)
        (HERE / "data/fixture.json").write_text(json.dumps(fixture, indent=1, sort_keys=True))
        print(f"fixture: {len(fixture['nodes'])} nodes, {len(fixture['edges'])} edges, "
              f"ternary={Graph(fixture).ternary_counts()}")
        if relate_bin():
            build_store(fixture, HERE / "ternary-cube.rl")
            print("relate store: ternary-cube.rl")
            print("relate counts:", cypher(HERE / "ternary-cube.rl",
                  "MATCH (n) RETURN count(n) AS nodes"),
                  cypher(HERE / "ternary-cube.rl", "MATCH ()-[r]->() RETURN count(r) AS relationships"))
        else:
            print("relate binary NOT found; fixture + Cypher queries shipped, store not built")
    elif a.cmd == "demo":
        registry = json.loads((HERE / "registry.json").read_text())
        graph = graph_from_relate(HERE / "ternary-cube.rl") if a.from_relate else Graph(fixture)
        print(json.dumps(run_pipeline(graph, registry, a.input), indent=1, default=str))
    elif a.cmd == "projection":
        registry = json.loads((HERE / "registry.json").read_text())
        cases = all_projection_cases(registry)
        for c in cases:
            print("/".join(s[:1] for s in c["combo"]), c["verdict"],
                  "AUTHORIZED" if c["authorized"] else "refused")
        print(f"{len(cases)} cases, {sum(c['authorized'] for c in cases)} authorized, "
              f"verdicts={dict(Counter(c['verdict'] for c in cases))} "
              f"(axes: {', '.join(PROJECTION_AXES)}; contest projection, not canonical Cube)")
    else:
        g = Graph(fixture)
        print("python ternary:", g.ternary_counts(), "cube cells:", len(g.cube()))
        if relate_bin() and (HERE / "ternary-cube.rl").exists():
            print("relate ternary:", cypher(HERE / "ternary-cube.rl", TERNARY_CYPHER))

if __name__ == "__main__":
    main()
