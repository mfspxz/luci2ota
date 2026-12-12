import copy, json, tempfile, unittest
from pathlib import Path
import ternary_cube as tc

REG = json.loads((tc.HERE / "registry.json").read_text())

def fresh():
    return tc.Graph(copy.deepcopy(tc.build_fixture()))

class Loop(unittest.TestCase):
    def test_stub_rejected_real_accepted(self):
        g = fresh()
        ok, failures = tc.verify(g, "artifact:sum-stub", "cap:sum-csv")
        self.assertFalse(ok)
        self.assertEqual(len(failures), 4)          # only "" -> 0 passes
        self.assertIn(("1,2,3", 6, 0), failures)
        self.assertEqual(tc.verify(g, "artifact:sum-real", "cap:sum-csv"), (True, []))

    def test_pipeline_computes_and_follows_only_passing_evidence(self):
        # Stub evidence names a nonexistent binding; success proves it was
        # never followed. Values are computed, not echoed from the fixture.
        for text, value in [("1,2,3", 6), ("40,2", 42), ("-9,4", -5), ("", 0)]:
            r = tc.run_pipeline(fresh(), copy.deepcopy(REG), text)
            self.assertEqual((r["first_artifact"], r["evidence"], r["value"], r["output"]),
                             ("artifact:sum-real", "evidence:real-run", value, f"total={value}"))

    def test_two_interchangeable_valid_second_bindings(self):
        outs = {}
        for aid in ("artifact:format-a", "artifact:format-b"):
            reg = {"total-formatter": {"artifact_id": aid, "type": "Formatter", "revision": "r2"}}
            r = tc.run_pipeline(fresh(), reg, "-9,4")
            self.assertEqual(r["second_artifact"], aid)
            outs[aid] = r["output"]
        self.assertEqual(outs, {"artifact:format-a": "total=-5", "artifact:format-b": "total=-5"})
        # Different files, same contract: binding is not identity.
        g = fresh()
        self.assertNotEqual(g.props("artifact:format-a")["sha256"],
                            g.props("artifact:format-b")["sha256"])

    def test_missing_binding_refusal(self):
        with self.assertRaisesRegex(tc.PipelineRefusal, "missing registry binding"):
            tc.run_pipeline(fresh(), {}, "1,2")

    def test_mismatched_revision_refusal(self):
        for mutate in ("registry", "artifact", "pinned"):
            g, reg = fresh(), copy.deepcopy(REG)
            if mutate == "registry": reg["total-formatter"]["revision"] = "r1"
            elif mutate == "artifact": g.nodes["artifact:format-a"]["props"]["revision"] = "r1"
            else: g.nodes["evidence:real-run"]["props"]["pinned_revision"] = "r3"
            with self.subTest(mutate=mutate), self.assertRaisesRegex(tc.PipelineRefusal, "revision mismatch"):
                tc.run_pipeline(g, reg, "1,2")

    def test_wrong_or_unallowlisted_type_refusal(self):
        for typ, pat in [("Summer", "type mismatch"), ("Shell", "not allowlisted")]:
            reg = {"total-formatter": {"artifact_id": "artifact:format-a", "type": typ, "revision": "r2"}}
            with self.subTest(typ=typ), self.assertRaisesRegex(tc.PipelineRefusal, pat):
                tc.run_pipeline(fresh(), reg, "1,2")

    def test_one_edge_removal_refusal(self):
        critical = [("cap:sum-csv", "HAS_CANDIDATE", "artifact:sum-real"),
                    ("artifact:sum-real", "PRODUCED_EVIDENCE", "evidence:real-run"),
                    ("artifact:format-a", "IMPLEMENTS", "cap:format-total")]
        for a, rel, b in critical:
            g = fresh()
            before = len(g.edges)
            g.edges = [e for e in g.edges if (e["from"], e["rel"], e["to"]) != (a, rel, b)]
            self.assertEqual(len(g.edges), before - 1)   # exactly one edge gone
            with self.subTest(edge=(a, rel, b)), self.assertRaises(tc.PipelineRefusal):
                tc.run_pipeline(g, copy.deepcopy(REG), "1,2,3")

    def test_tampered_artifact_refusal(self):
        g = fresh(); g.nodes["artifact:sum-real"]["props"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(tc.PipelineRefusal, "sha256 mismatch"):
            tc.run_pipeline(g, copy.deepcopy(REG), "1,2")

class Ternary(unittest.TestCase):
    def test_counts_recounted_and_all_three_present(self):
        f = tc.build_fixture(); g = tc.Graph(f)
        recount = {s: sum(1 for n in f["nodes"] if n["props"].get("status") == s) for s in tc.STATUSES}
        self.assertEqual(g.ternary_counts(), recount)
        self.assertTrue(all(v > 0 for v in recount.values()), recount)
        self.assertEqual(sum(recount.values()),
                         sum(1 for n in f["nodes"] if "status" in n["props"]))
        self.assertGreaterEqual(len(f["nodes"]), 700)    # Diogenes scale
        # No status outside the ternary, no dangling edges.
        ids = {n["id"] for n in f["nodes"]}
        self.assertTrue(all(e["from"] in ids and e["to"] in ids for e in f["edges"]))
        self.assertTrue(all(n["props"].get("status") in tc.STATUSES + (None,) for n in f["nodes"]))

    def test_cube_cells_sum_to_project_status_nodes(self):
        g = fresh(); cube = g.cube()
        proj = {e["from"] for e in g.edges if e["rel"] == "PART_OF"}
        self.assertEqual(sum(cube.values()),
                         sum(1 for n in g.nodes.values() if "status" in n["props"] and n["id"] in proj))
        self.assertTrue(all(s in tc.STATUSES for _, s, _ in cube))

def edge(binding="total-formatter", stale=False, **axes):
    ev = {a: [{"status": axes.get(a, "PROVEN"), "stale": stale}]
          for a in tc.PROJECTION_AXES}
    return {"binding": binding, "evidence": ev}

class CubeProjection(unittest.TestCase):
    """Contest projection (lineage, behavior, policy); NOT canonical Cube."""
    def test_all_27_computed_only_ppp_authorizes(self):
        cases = tc.all_projection_cases(copy.deepcopy(REG))
        self.assertEqual(len(cases), 27)
        self.assertEqual(len({c["combo"] for c in cases}), 27)
        self.assertEqual([c["combo"] for c in cases if c["authorized"]],
                         [("PROVEN", "PROVEN", "PROVEN")])
        for c in cases:   # verdict recomputed independently of the gate
            want = ("DISPROVEN" if "DISPROVEN" in c["combo"]
                    else "PROVEN" if set(c["combo"]) == {"PROVEN"} else "UNKNOWN")
            self.assertEqual(c["verdict"], want, c["combo"])
            self.assertEqual(c["binding"] is not None, c["authorized"])
        from collections import Counter
        self.assertEqual(Counter(c["verdict"] for c in cases),
                         {"PROVEN": 1, "UNKNOWN": 7, "DISPROVEN": 19})

    def test_no_edge_and_missing_axis_are_unknown_refusal(self):
        r = tc.cube_projection(None, REG)
        self.assertEqual((r["verdict"], r["authorized"], r["binding"]),
                         ("UNKNOWN", False, None))
        e = edge(); del e["evidence"]["policy"]
        r = tc.cube_projection(e, REG)
        self.assertEqual((r["trits"]["policy"], r["verdict"], r["authorized"]),
                         ("UNKNOWN", "UNKNOWN", False))

    def test_stale_cannot_qualify(self):
        r = tc.cube_projection(edge(stale=True), REG)     # stale P/P/P
        self.assertEqual((r["verdict"], r["authorized"]), ("UNKNOWN", False))
        e = edge(); e["evidence"]["behavior"][0]["stale"] = True
        self.assertFalse(tc.cube_projection(e, REG)["authorized"])

    def test_fresh_contradiction_is_disproven(self):
        e = edge()
        e["evidence"]["lineage"].append({"status": "DISPROVEN", "stale": False})
        r = tc.cube_projection(e, REG)
        self.assertEqual((r["trits"]["lineage"], r["verdict"], r["authorized"]),
                         ("DISPROVEN", "DISPROVEN", False))

    def test_different_qualifying_edge_different_valid_binding(self):
        a = tc.cube_projection(edge("total-formatter"), REG)
        b = tc.cube_projection(edge("alt-formatter"), REG)
        self.assertTrue(a["authorized"] and b["authorized"])
        self.assertEqual((a["binding"]["artifact_id"], b["binding"]["artifact_id"]),
                         ("artifact:format-a", "artifact:format-b"))
        self.assertEqual(a["binding"]["type"], b["binding"]["type"])

    def test_ppp_still_needs_local_typed_binding_and_graph_text_never_runs(self):
        self.assertFalse(tc.cube_projection(edge("nope"), REG)["authorized"])
        self.assertFalse(tc.cube_projection(
            edge("x"), {"x": {"artifact_id": "a", "type": "Shell"}})["authorized"])
        with tempfile.TemporaryDirectory() as d:
            marker = Path(d) / "pwned"
            e = edge(); e["code"] = f"__import__('pathlib').Path({str(marker)!r}).touch()"
            e["command"] = f"touch {marker}"
            r = tc.cube_projection(e, REG)
            self.assertTrue(r["authorized"])              # registry lookup only
            self.assertFalse(marker.exists())             # graph text not executed
            self.assertNotIn("code", r["binding"])

    def test_pipeline_result_carries_authorized_projection(self):
        r = tc.run_pipeline(fresh(), copy.deepcopy(REG), "40,2")
        p = r["cube_projection"]
        self.assertEqual((p["verdict"], p["authorized"],
                          p["binding"]["artifact_id"], r["output"]),
                         ("PROVEN", True, r["second_artifact"], "total=42"))

@unittest.skipUnless(tc.relate_bin(), "relate binary not found")
class RelateStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = tc.build_fixture()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.store = tc.build_store(cls.fixture, Path(cls.tmp.name) / "t.rl")
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_cypher_ternary_counts_equal_python(self):
        rows = tc.cypher(self.store, tc.TERNARY_CYPHER)
        self.assertEqual({r["status"]: r["n"] for r in rows},
                         tc.Graph(self.fixture).ternary_counts())

    def test_cypher_totals_and_evidence_path_and_persistence(self):
        self.assertEqual(tc.cypher(self.store, "MATCH (n) RETURN count(n) AS n")[0]["n"],
                         len(self.fixture["nodes"]))
        self.assertEqual(tc.cypher(self.store, "MATCH ()-[r]->() RETURN count(r) AS n")[0]["n"],
                         len(self.fixture["edges"]))
        q = (tc.HERE / "queries/04-evidence-path.cypher").read_text().strip().rstrip(";")
        rows = tc.cypher(self.store, q)
        self.assertEqual([(r["candidate"], r["binding"]) for r in rows],
                         [("artifact:sum-real", "total-formatter"),
                          ("artifact:sum-stub", "stub-only-formatter")])
        # Fresh process per cypher() call: same answer again = persistence.
        self.assertEqual(tc.cypher(self.store, tc.TERNARY_CYPHER),
                         tc.cypher(self.store, tc.TERNARY_CYPHER))

    def test_pipeline_runs_on_graph_loaded_from_relate(self):
        g = tc.graph_from_relate(self.store)
        self.assertEqual((len(g.nodes), len(g.edges)),
                         (len(self.fixture["nodes"]), len(self.fixture["edges"])))
        r = tc.run_pipeline(g, copy.deepcopy(REG), "40,2")
        self.assertEqual((r["value"], r["output"], r["second_artifact"]),
                         (42, "total=42", "artifact:format-a"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
