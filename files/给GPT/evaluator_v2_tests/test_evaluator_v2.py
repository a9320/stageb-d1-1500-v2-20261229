# -*- coding: utf-8 -*-
"""Offline regression tests for evaluator_v2 (no system operations; mutations run on temp copies)."""
import os, sys, json, shutil, tempfile, hashlib, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.dirname(HERE)
sys.path.insert(0, V2)
import evaluator_v2 as E

EV = E.DEFAULT_EV
COND = ["1_target_identity_check", "2_deletion_action", "3_post_object_set", "4_integrity_check",
        "5_task_cleanup", "6_final_result_write", "7_readback_hash", "8_evidence_complete"]

def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

class TestRealEvidence(unittest.TestCase):
    def test_real_1500_evaluates_pass_and_writes_sidecar(self):
        ev = E.evaluate(EV)
        c = ev["conditions"]
        for k in ["1_target_identity_check", "2_deletion_action", "3_post_object_set", "4_integrity_check",
                  "5_task_cleanup", "8_evidence_complete"]:
            self.assertTrue(c[k], k)
        final = E.build_final(ev, EV)
        out = tempfile.mkdtemp()
        w = E.write_and_finalize(out, final)
        self.assertTrue(w["sidecar_matches_file"], w)
        self.assertTrue(w["readback_equals_final"], w)
        self.assertEqual(final["run_acceptance"], "PASS")
        for k in COND:
            self.assertTrue(final["conditions"][k], k)
        self.assertTrue(E.verify_sidecar(out)["ok"])
        # final_result.v2.json must NOT embed its own sha256
        rb = json.load(open(os.path.join(out, "final_result.v2.json"), encoding="utf-8"))
        self.assertNotIn("final_result_sha256", rb)
        self.assertEqual(rb["run_id"], E.RUN_ID)

class TestMutations(unittest.TestCase):
    def _mutate(self, fn):
        d = tempfile.mkdtemp()
        ev = os.path.join(d, "ev")
        shutil.copytree(EV, ev)
        fn(ev)
        return ev

    def test_cond5_missing_self_unregister_line(self):
        def f(ev):
            p = os.path.join(ev, "guard", "guard_log.txt")
            lines = open(p, encoding="utf-8-sig").read().splitlines()
            lines = [l for l in lines if not l.endswith(" self_unregister=SUCCESS")]
            open(p, "w", encoding="utf-8-sig").write("\n".join(lines) + "\n")
        c = E.evaluate(self._mutate(f))["conditions"]
        self.assertFalse(c["5_task_cleanup"])

    def test_cond5_cross_run_pid_mismatch(self):
        def f(ev):
            p = os.path.join(ev, "guard", "guard_log.txt")
            s = open(p, encoding="utf-8-sig").read()
            import re
            s = re.sub(r"(guard_start[^\n]*pid=)\d+", r"\g<1>99999", s)
            open(p, "w", encoding="utf-8-sig").write(s)
        c = E.evaluate(self._mutate(f))["conditions"]
        self.assertFalse(c["5_task_cleanup"])

    def test_cond5_self_unregister_before_result_written(self):
        def f(ev):
            p = os.path.join(ev, "guard", "guard_log.txt")
            lines = open(p, encoding="utf-8-sig").read().splitlines()
            iu = [i for i, l in enumerate(lines) if l.endswith(" self_unregister=SUCCESS")][0]
            ir = [i for i, l in enumerate(lines) if " guard_result_written " in l][0]
            line = lines.pop(iu); lines.insert(ir, line)
            open(p, "w", encoding="utf-8-sig").write("\n".join(lines) + "\n")
        c = E.evaluate(self._mutate(f))["conditions"]
        self.assertFalse(c["5_task_cleanup"])

    def test_cond5_task_gone_false(self):
        def f(ev):
            p = os.path.join(ev, "post", "postcheck_result.json")
            d = json.load(open(p, encoding="utf-8-sig"))
            d["probes"]["task_exists"] = True; d["task_gone"] = False
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        c = E.evaluate(self._mutate(f))["conditions"]
        self.assertFalse(c["5_task_cleanup"])

    def test_cond1_run_id_mismatch(self):
        def f(ev):
            p = os.path.join(ev, "guard", "guard_result.json")
            d = json.load(open(p, encoding="utf-8-sig")); d["run_id"] = "stageb-d1-OTHER"
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        c = E.evaluate(self._mutate(f))["conditions"]
        self.assertFalse(c["1_target_identity_check"])

    def test_cond2_group_not_zero(self):
        def f(ev):
            p = os.path.join(ev, "post", "postcheck_result.json")
            d = json.load(open(p, encoding="utf-8-sig"))
            d["probes"]["group_count"] = 1; d["group_zero"] = False
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        c = E.evaluate(self._mutate(f))["conditions"]
        self.assertFalse(c["2_deletion_action"])

    def test_cond4_baseline_mismatch(self):
        def f(ev):
            p = os.path.join(ev, "post", "postcheck_result.json")
            d = json.load(open(p, encoding="utf-8-sig"))
            d["canonical"]["full_hash"] = "0" * 64; d["canonical"]["full_match"] = False
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        c = E.evaluate(self._mutate(f))["conditions"]
        self.assertFalse(c["4_integrity_check"])

    def test_cond8_missing_evidence_file(self):
        def f(ev):
            os.remove(os.path.join(ev, "phase1", "expected_object.json"))
        ev = E.evaluate(self._mutate(f))
        self.assertFalse(ev["conditions"]["8_evidence_complete"])
        self.assertFalse(ev["manifest_verification"]["all_ok"])

    def test_cond8_manifest_tamper(self):
        def f(ev):
            p = os.path.join(ev, "post", "postcheck_result.json")
            with open(p, "ab") as fh: fh.write(b" ")
        ev = E.evaluate(self._mutate(f))
        self.assertFalse(ev["conditions"]["8_evidence_complete"])
        self.assertIn("post/postcheck_result.json", ev["manifest_verification"]["mismatch"])

    def test_sidecar_tamper_detected(self):
        ev = E.evaluate(EV)
        final = E.build_final(ev, EV)
        out = tempfile.mkdtemp()
        E.write_and_finalize(out, final)
        self.assertTrue(E.verify_sidecar(out)["ok"])
        fp = os.path.join(out, "final_result.v2.json")
        with open(fp, "ab") as fh: fh.write(b" ")
        self.assertFalse(E.verify_sidecar(out)["ok"])

    def test_v1_final_result_preserved(self):
        v1_copy = os.path.join(V2, "final_result.v1.json")
        v1_orig = os.path.join(EV, "final", "final_result.json")
        if os.path.exists(v1_copy):
            self.assertEqual(_sha(v1_copy), _sha(v1_orig))
            d = json.load(open(v1_copy, encoding="utf-8-sig"))
            self.assertEqual(d.get("run_acceptance"), "FAIL")

if __name__ == "__main__":
    unittest.main(verbosity=2)
