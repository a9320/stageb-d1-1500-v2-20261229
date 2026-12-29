# -*- coding: utf-8 -*-
"""D1-1500 evaluator v2 — reassessment of the ORIGINAL run-1500 evidence (read-only input).

Fixes vs v1 evaluator (d1_finalize.py):
- condition 5 (task cleanup): uses SAME-RUN evidence — guard_log self-unregister SUCCESS (with
  run association: guard_start pid == guard_result.pid, run_id/task_name match, log order
  guard_result_written -> self_unregister=SUCCESS -> guard_end, timestamps) + task_gone + benchpilot_zero.
  v1 read guard_result.self_unregister (null, because guard_result.json is written BEFORE unregister).
- condition 7 (readback hash): all final fields fixed -> write final_result.v2.json -> read back ->
  sha256 -> independent sidecar final_result.v2.sha256 -> read sidecar -> compare. No self-hash embedded.
- other conditions: re-derived from original evidence with cross-checks (manifest verified, run_id/task_name
  consistency across precheck/phase1/task/guard/post/v1-final, expected_object anchor, baseline hashes).

Usage:
  python evaluator_v2.py [ev_dir] [out_dir]
  (defaults: original 1500 evidence dir and this v2 dir)
"""
import os, sys, json, hashlib, re, datetime

RUN_ID = "stageb-d1-20261229-1500"
TASK_NAME = "BenchPilot-D1-Guard-stageb-d1-20261229-1500"
BASELINE_FULL = "daf3b4ac178c8cb11012aa96798ae9f82fcaa87a3fec63c7cb9f5e373ce6ab89"
BASELINE_BASE = "557d1dbc0de3d716c241041373defb3a40c89a19ed8253ada2cd1a5312b79ce9"
BASELINE_FILTER = "e8943f6ebe204aa756f48a545cd26d1766abe4ce3b686a9ea455a823197edccc"

DEFAULT_EV = r"D:/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g1a-20261229/evidence-stageb/d1/stageb-d1-20261229-1500"
DEFAULT_OUT = r"D:/desk-top/NVIDIA DGX Spark黑客松/ic27-tmp/g1a-20261229/evidence-stageb/d1/stageb-d1-20261229-1500-v2"

def sha256_bytes(b): return hashlib.sha256(b).hexdigest()
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
def jload(p): return json.load(open(p, encoding="utf-8-sig"))

def parse_manifest(text):
    return re.findall(r"\| `([^`]+)` \| `([0-9a-f]{64})` \| ([0-9]+) \|", text)

def verify_evidence_manifest(ev_dir):
    mp = os.path.join(ev_dir, "MANIFEST.sha256")
    cp = os.path.join(ev_dir, "MANIFEST.sha256.sha256")
    res = {"manifest_exists": os.path.exists(mp), "companion_exists": os.path.exists(cp)}
    if not (res["manifest_exists"] and res["companion_exists"]):
        res["all_ok"] = False; return res
    mb = open(mp, "rb").read()
    res["manifest_sha256"] = sha256_bytes(mb)
    comp = open(cp, "r", encoding="utf-8-sig").read().split()
    res["companion_sha256"] = comp[0] if comp else None
    res["companion_matches_manifest"] = (res["companion_sha256"] == res["manifest_sha256"])
    rows = parse_manifest(mb.decode("utf-8"))
    res["rows"] = len(rows)
    bad, missing = [], []
    for name, h, size in rows:
        p = os.path.join(ev_dir, name)
        if not os.path.exists(p): missing.append(name); continue
        d = open(p, "rb").read()
        if len(d) != int(size) or sha256_bytes(d) != h: bad.append(name)
    res["missing"] = missing; res["mismatch"] = bad
    res["all_ok"] = bool(res["companion_matches_manifest"] and len(rows) > 0 and not missing and not bad)
    return res

def parse_guard_log(text):
    out = []
    for l in text.splitlines():
        l = l.rstrip("\r")
        if not l.strip(): continue
        m = re.match(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?[+-]\d{2}:\d{2})\s+(.*)$", l)
        if m: out.append({"ts": m.group(1), "msg": m.group(2).strip()})
    return out

def _dt(ts):
    """ISO ts -> naive local datetime (log ts are local +08:00; postcheck_at is naive local)."""
    try:
        d = datetime.datetime.fromisoformat(ts)
        return d.replace(tzinfo=None)
    except Exception:
        return None

def evaluate(ev_dir):
    """Read-only evaluation of original evidence. Returns dict with conditions 1-5, 8 + details."""
    r = {"run_id": RUN_ID, "task_name": TASK_NAME, "evaluator": "evaluator_v2.py",
         "evaluated_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
         "input_evidence_dir": ev_dir}
    man = verify_evidence_manifest(ev_dir)
    r["manifest_verification"] = man

    def lp(rel): return os.path.join(ev_dir, rel)
    need = ["pre/precheck_result.json", "phase1/phase1_result.json", "phase1/expected_object.json",
            "phase1/expected_object.sha256", "task/task_result.json", "task/task_sddl.json",
            "guard/guard_result.json", "guard/guard_log.txt", "post/postcheck_result.json", "final/final_result.json"]
    present = {rel: os.path.exists(lp(rel)) for rel in need}
    r["files_present"] = present
    guard = jload(lp("guard/guard_result.json")) if present["guard/guard_result.json"] else None
    logtxt = open(lp("guard/guard_log.txt"), encoding="utf-8-sig").read() if present["guard/guard_log.txt"] else ""
    post = jload(lp("post/postcheck_result.json")) if present["post/postcheck_result.json"] else None
    phase1 = jload(lp("phase1/phase1_result.json")) if present["phase1/phase1_result.json"] else None
    exp = jload(lp("phase1/expected_object.json")) if present["phase1/expected_object.json"] else None
    taskr = jload(lp("task/task_result.json")) if present["task/task_result.json"] else None
    pre = jload(lp("pre/precheck_result.json")) if present["pre/precheck_result.json"] else None
    v1 = jload(lp("final/final_result.json")) if present["final/final_result.json"] else None

    # ---- run consistency across evidence (guard against cross-run evidence mixing)
    run_consistency = {
        "precheck_run_id": (pre or {}).get("run_id"), "phase1_run_id": (phase1 or {}).get("run_id"),
        "task_run_id": (taskr or {}).get("run_id"), "guard_run_id": (guard or {}).get("run_id"),
        "v1_final_run_id": (v1 or {}).get("run_id"),
        "task_name_phase1": (phase1 or {}).get("task_name"), "task_name_task": (taskr or {}).get("task_name"),
        "task_name_guard": (guard or {}).get("task_name"), "task_name_v1": (v1 or {}).get("task_name"),
    }
    ids_ok = all(x == RUN_ID for x in [run_consistency["precheck_run_id"], run_consistency["phase1_run_id"],
                                        run_consistency["task_run_id"], run_consistency["guard_run_id"], run_consistency["v1_final_run_id"]])
    tns_ok = all(x == TASK_NAME for x in [run_consistency["task_name_phase1"], run_consistency["task_name_task"],
                                           run_consistency["task_name_guard"], run_consistency["task_name_v1"]])
    run_consistency["run_ids_match"] = ids_ok
    run_consistency["task_names_match"] = tns_ok
    r["run_consistency"] = run_consistency

    # ---- guard steps map
    gsteps = {}
    if isinstance(guard, dict):
        for s in guard.get("steps", []): gsteps[s.get("step")] = s
    g_identity_ok = bool(gsteps.get("identity", {}).get("ok") and gsteps.get("load_expected_object", {}).get("ok")
                         and gsteps.get("pre_delete_precheck", {}).get("ok") and gsteps.get("toctou_reread", {}).get("ok"))
    # expected anchor check
    exp_anchor_ok = False
    if present["phase1/expected_object.json"] and present["phase1/expected_object.sha256"]:
        anc = open(lp("phase1/expected_object.sha256"), encoding="utf-8-sig").read().split()
        exp_anchor_ok = bool(anc and anc[0].lower() == sha256_file(lp("phase1/expected_object.json")))
    exp_name = (exp or {}).get("name")
    load_detail = gsteps.get("load_expected_object", {}).get("detail", {}) if isinstance(gsteps.get("load_expected_object", {}).get("detail"), dict) else {}
    guard_name_match = bool(exp_name and load_detail.get("name") == exp_name)
    guard_system = bool(isinstance(guard, dict) and guard.get("run_as") == "NT AUTHORITY\\SYSTEM")
    guard_pass = bool(isinstance(guard, dict) and guard.get("result") == "PASS")
    cond1 = bool(guard_system and guard_pass and g_identity_ok and exp_anchor_ok and guard_name_match and ids_ok and tns_ok)

    # condition 2: deletion action
    delete_step = gsteps.get("delete", {})
    delete_ok = bool(delete_step.get("ok"))
    delete_name = (delete_step.get("detail") or {}).get("name") if isinstance(delete_step.get("detail"), dict) else None
    post_probes = (post or {}).get("probes", {}) if isinstance(post, dict) else {}
    group_zero = bool(post_probes.get("group_count") == 0 and (post or {}).get("group_zero") is True)
    cond2 = bool(delete_ok and (delete_name == exp_name) and group_zero)

    # condition 3: post object set
    post_step_ok = bool(gsteps.get("post_delete_checks", {}).get("ok"))
    cond3 = bool(post_step_ok and group_zero and post_probes.get("same_name_count") == 0 and post_probes.get("same_display_count") == 0
                 and post_probes.get("same_instanceid_count") == 0 and (post or {}).get("no_same_name") is True
                 and (post or {}).get("no_same_display") is True and (post or {}).get("no_same_instanceid") is True)

    # condition 4: integrity (canonical + profiles)
    canon = (post or {}).get("canonical", {}) if isinstance(post, dict) else {}
    canon_ok = bool(canon.get("count") == 677 and canon.get("canonical_status") == "OK"
                    and canon.get("base_hash") == BASELINE_BASE and canon.get("filter_hash") == BASELINE_FILTER
                    and canon.get("full_hash") == BASELINE_FULL and canon.get("base_match") is True
                    and canon.get("filter_match") is True and canon.get("full_match") is True)
    profiles_equal = bool((post or {}).get("profiles_equal") is True)
    cond4 = bool(canon_ok and profiles_equal)

    # condition 5 (v2): same-run guard_log self-unregister SUCCESS + task_gone + benchpilot_zero
    lines = parse_guard_log(logtxt)
    idx_start = idx_rw = idx_unreg = idx_end = None
    log_pid = None; log_identity = None
    for i, it in enumerate(lines):
        m = it["msg"]
        if m.startswith("guard_start") and idx_start is None:
            idx_start = i
            mp = re.search(r"pid=(\d+)", m); log_pid = mp.group(1) if mp else None
            mi = re.search(r"as=(.+?)(?:\s+pid=|$)", m); log_identity = mi.group(1).strip() if mi else None
        elif m.startswith("guard_result_written") and idx_rw is None: idx_rw = i
        elif m == "self_unregister=SUCCESS" and idx_unreg is None: idx_unreg = i
        elif m.startswith("guard_end") and idx_end is None: idx_end = i
    pid_match = bool(log_pid is not None and isinstance(guard, dict) and str(guard.get("pid")) == str(log_pid))
    identity_match = bool(log_identity == "NT AUTHORITY\\SYSTEM")
    order_ok = bool(idx_start is not None and idx_rw is not None and idx_unreg is not None and idx_end is not None
                    and idx_start < idx_rw < idx_unreg < idx_end)
    end_says = bool(idx_end is not None and "self_unregister=SUCCESS" in lines[idx_end]["msg"] and "result=PASS" in lines[idx_end]["msg"])
    t_unreg = _dt(lines[idx_unreg]["ts"]) if idx_unreg is not None else None
    t_end = _dt(lines[idx_end]["ts"]) if idx_end is not None else None
    t_post = _dt((post or {}).get("postcheck_at")) if isinstance(post, dict) else None
    t_rw = _dt(lines[idx_rw]["ts"]) if idx_rw is not None else None
    timing_ok = bool(t_rw and t_unreg and t_end and t_post and t_rw <= t_unreg <= t_end and t_unreg <= t_post)
    task_gone = bool(post_probes.get("task_exists") is False and (post or {}).get("task_gone") is True)
    bp_zero = bool(post_probes.get("benchpilot_task_count") == 0 and (post or {}).get("benchpilot_zero") is True)
    cond5 = bool(pid_match and identity_match and order_ok and end_says and timing_ok and task_gone and bp_zero
                 and ids_ok and tns_ok)
    r["cond5_evidence"] = {
        "guard_log_pid": log_pid, "guard_result_pid": (guard or {}).get("pid") if isinstance(guard, dict) else None,
        "pid_match": pid_match, "identity_match": identity_match, "log_order_ok": order_ok,
        "log_indices": {"guard_start": idx_start, "guard_result_written": idx_rw, "self_unregister_success": idx_unreg, "guard_end": idx_end},
        "guard_end_line": lines[idx_end]["msg"] if idx_end is not None else None,
        "timing_ok": timing_ok, "t_result_written": lines[idx_rw]["ts"] if idx_rw is not None else None,
        "t_self_unregister": lines[idx_unreg]["ts"] if idx_unreg is not None else None,
        "t_guard_end": lines[idx_end]["ts"] if idx_end is not None else None,
        "t_postcheck": (post or {}).get("postcheck_at") if isinstance(post, dict) else None,
        "task_gone": task_gone, "benchpilot_zero": bp_zero,
        "v1_note": "v1 read guard_result.self_unregister (null: guard_result.json is written before unregister); v2 uses guard_log + probes + run association",
    }

    # condition 8: evidence complete (manifest 23/23 + required files + v1 original FAIL preserved)
    v1_preserved = bool(isinstance(v1, dict) and v1.get("run_acceptance") == "FAIL")
    cond8 = bool(man.get("all_ok") is True and all(present.values()) and v1_preserved)

    r["conditions"] = {
        "1_target_identity_check": cond1, "2_deletion_action": cond2, "3_post_object_set": cond3,
        "4_integrity_check": cond4, "5_task_cleanup": cond5, "8_evidence_complete": cond8,
    }
    r["condition_details"] = {
        "1": {"guard_system": guard_system, "guard_result_pass": guard_pass, "guard_identity_steps_ok": g_identity_ok,
              "expected_anchor_ok": exp_anchor_ok, "guard_name_matches_expected": guard_name_match},
        "2": {"delete_step_ok": delete_ok, "delete_name_matches_expected": delete_name == exp_name, "group_zero": group_zero},
        "3": {"post_delete_checks_step_ok": post_step_ok, "same_name_count": post_probes.get("same_name_count"),
              "same_display_count": post_probes.get("same_display_count"), "same_instanceid_count": post_probes.get("same_instanceid_count")},
        "4": {"canonical_ok": canon_ok, "profiles_equal": profiles_equal, "canonical": {k: canon.get(k) for k in ["count","canonical_status","base_hash","filter_hash","full_hash"]}},
        "5": r["cond5_evidence"],
        "8": {"manifest_all_ok": man.get("all_ok"), "required_files_present": all(present.values()), "v1_original_fail_preserved": v1_preserved},
    }
    return r

def build_final(ev_result, ev_dir):
    """Assemble final_result.v2 dict (conditions 6/7 left False until write step)."""
    v1_path = os.path.join(ev_dir, "final", "final_result.json")
    cond = dict(ev_result["conditions"])
    cond["6_final_result_write"] = False
    cond["7_readback_hash"] = False
    final = {
        "run_id": RUN_ID, "task_name": TASK_NAME,
        "evaluator": "evaluator_v2.py",
        "assessment_type": "reassessment_of_original_run_evidence (no rerun; original v1 evidence unmodified)",
        "evaluated_at": ev_result.get("evaluated_at"),
        "based_on": {"evidence_dir": ev_dir, "v1_manifest_sha256": ev_result.get("manifest_verification", {}).get("manifest_sha256"),
                     "v1_final_result_sha256": sha256_file(v1_path) if os.path.exists(v1_path) else None},
        "v1_reference": {"run_acceptance": "FAIL", "note": "original v1 FAIL is permanently preserved (final_result.v1.json); not overwritten"},
        "conditions": cond,
        "condition_details": ev_result.get("condition_details"),
        "run_consistency": ev_result.get("run_consistency"),
        "manifest_verification": ev_result.get("manifest_verification"),
        "run_acceptance": "FAIL",
        "status_note": "v2 reassessment result; final D1 run acceptance is PENDING independent review (GPT)",
    }
    return final

def verify_sidecar(out_dir):
    """Independent verification: final_result.v2.json sha256 == sidecar value."""
    fp = os.path.join(out_dir, "final_result.v2.json")
    sp = os.path.join(out_dir, "final_result.v2.sha256")
    if not (os.path.exists(fp) and os.path.exists(sp)): return {"ok": False, "reason": "missing file/sidecar"}
    side = open(sp, encoding="utf-8").read().split()
    if not side: return {"ok": False, "reason": "empty sidecar"}
    cur = sha256_file(fp)
    return {"ok": side[0].lower() == cur, "sidecar_sha256": side[0].lower(), "file_sha256": cur}

def write_and_finalize(out_dir, final):
    """Write final v2 json -> read back -> sha256 -> sidecar -> read sidecar -> compare (iterate until stable)."""
    os.makedirs(out_dir, exist_ok=True)
    fp = os.path.join(out_dir, "final_result.v2.json")
    sp = os.path.join(out_dir, "final_result.v2.sha256")
    attempts = 0
    for attempt in range(6):
        attempts = attempt + 1
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(final, f, ensure_ascii=False, indent=1)
        try:
            rb = json.load(open(fp, encoding="utf-8")); readable = True
        except Exception:
            rb = None; readable = False
        cur = sha256_file(fp)
        with open(sp, "w", encoding="utf-8") as f:
            f.write(cur + "  final_result.v2.json\n")
        side = open(sp, encoding="utf-8").read().split()[0] if os.path.exists(sp) else None
        cond6 = bool(readable and os.path.getsize(fp) > 0 and isinstance(rb, dict) and rb.get("run_id") == RUN_ID)
        cond7 = bool(readable and rb == final and side == sha256_file(fp))
        if final["conditions"].get("6_final_result_write") == cond6 and final["conditions"].get("7_readback_hash") == cond7:
            break
        final["conditions"]["6_final_result_write"] = cond6
        final["conditions"]["7_readback_hash"] = cond7
        final["run_acceptance"] = "PASS" if all(final["conditions"].values()) else "FAIL"
    # independent post-write verification (read final file fresh; compare with sidecar)
    ver = verify_sidecar(out_dir)
    rb = json.load(open(fp, encoding="utf-8"))
    return {"attempts": attempts, "final_file": fp, "sidecar_file": sp, "final_sha256": ver.get("file_sha256"),
            "sidecar_sha256": ver.get("sidecar_sha256"), "sidecar_matches_file": ver.get("ok"),
            "readback_equals_final": rb == final, "run_acceptance": final.get("run_acceptance")}

def main(argv):
    ev_dir = argv[1] if len(argv) > 1 else DEFAULT_EV
    out_dir = argv[2] if len(argv) > 2 else DEFAULT_OUT
    ev = evaluate(ev_dir)
    final = build_final(ev, ev_dir)
    w = write_and_finalize(out_dir, final)
    reas = {
        "run_id": RUN_ID, "task_name": TASK_NAME, "evaluator": "evaluator_v2.py",
        "reassessment_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "purpose": "D1-1500 评估器缺陷修复与历史证据重评 v1 — re-evaluate original run-1500 evidence; no rerun",
        "input_evidence_dir": ev_dir,
        "v1_manifest_sha256": ev.get("manifest_verification", {}).get("manifest_sha256"),
        "v1_final_result_sha256": sha256_file(os.path.join(ev_dir, "final", "final_result.json")),
        "v1_final_result_run_acceptance": "FAIL",
        "v1_defects": [
            "condition 5 false negative: v1 read guard_result.json self_unregister (null; written before unregister) instead of guard_log self_unregister=SUCCESS + task_gone + benchpilot_zero",
            "condition 7 hash readback timing: v1 verified an intermediate version of final_result.json (OPEN) before conditions/run_acceptance were rewritten; embedded final_result_sha256 (5e0f4acf...) != final file sha256 (f65ac892...)"
        ],
        "v2_method": "evaluate() read-only on original evidence; conditions 1-5,8 recomputed with run-association cross-checks; conditions 6,7 established by write->readback->sidecar loop on final_result.v2.json",
        "conditions": final.get("conditions"),
        "write_verification": w,
        "inputs_unmodified": True,
        "no_rerun": True,
        "no_dummy_created": True,
        "no_system_task_registered_or_started": True,
    }
    with open(os.path.join(out_dir, "reassessment.json"), "w", encoding="utf-8") as f:
        json.dump(reas, f, ensure_ascii=False, indent=1)
    print(json.dumps({"conditions": final.get("conditions"), "run_acceptance": final.get("run_acceptance"),
                      "write": w}, ensure_ascii=False, indent=1))
    return 0 if final.get("run_acceptance") == "PASS" else 2

if __name__ == "__main__":
    sys.exit(main(sys.argv))
