#!/usr/bin/env python3
"""Pillar 2: Live 5-Collector Docker Quorum Testbed Orchestrator for ARQA.

Spins up five genuinely isolated Docker containers (arqa-collector-d0 .. d4) on an
isolated Docker bridge network using python:3.12-slim, injects real distributed faults
including cgroup container pauses (docker pause / docker unpause), single-domain 20x
HTTP attestation flooding, Byzantine equivocation, cross-assertion split support,
expired clock skew, and nonce replay across 30 live HTTP rounds per regime (210 total
live rounds), collects verified latencies and quorum decisions, and guarantees full
container and network teardown on exit.

Fail-closed design: zero silent defaults or swallowed exceptions.
"""

from __future__ import annotations

import concurrent.futures
import csv
import hashlib
import hmac
import json
import math
import platform
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple


TESTBED_DIR = Path(__file__).resolve().parent
BASE_DIR = TESTBED_DIR.parents[1]
RESULTS_DIR = BASE_DIR / "results"
COMPOSE_FILE = TESTBED_DIR / "docker-compose.yml"

N_DOMAINS = 5
N_ASSERTIONS = 3
QUORUM_Q = 3
ROUNDS_PER_REGIME = 30
HTTP_TIMEOUT_S = 0.35
MAX_AGE_S = 10.0

CONTAINER_NAMES = [f"arqa-collector-d{d}" for d in range(N_DOMAINS)]
BASE_URLS = [f"http://127.0.0.1:{18100 + d}" for d in range(N_DOMAINS)]
LOCAL_HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))

DOMAIN_KEYS_HEX = {
    0: "100102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f",
    1: "200102030405060708090a0b0c0d0e0f202122232425262728292a2b2c2d2e2f",
    2: "300102030405060708090a0b0c0d0e0f303132333435363738393a3b3c3d3e3f",
    3: "400102030405060708090a0b0c0d0e0f404142434445464748494a4b4c4d4e4f",
    4: "500102030405060708090a0b0c0d0e0f505152535455565758595a5b5c5d5e5f",
}
DOMAIN_KEYS = {d: bytes.fromhex(h) for d, h in DOMAIN_KEYS_HEX.items()}

METHODS = (
    "ARQA_ConflictVeto",
    "ARQA",
    "PerAssertDomMaj",
    "GlobalDomMaj",
    "SourceMaj",
    "NaiveQ3",
)


def wilson_ci95(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        raise ValueError(f"Invalid denominator n={n}")
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    span = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return (round(max(0.0, center - span) * 100.0, 2), round(min(1.0, center + span) * 100.0, 2))


def run_docker(args: Sequence[str], check: bool = True) -> str:
    proc = subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args)} failed (rc={proc.returncode}): {proc.stderr.strip()}")
    return proc.stdout.strip()


def wait_for_collectors(timeout_s: float = 25.0) -> List[Dict[str, object]]:
    deadline = time.time() + timeout_s
    health_info: Dict[int, Dict[str, object]] = {}
    while len(health_info) < N_DOMAINS and time.time() < deadline:
        for d in range(N_DOMAINS):
            if d in health_info:
                continue
            try:
                with LOCAL_HTTP.open(f"{BASE_URLS[d]}/health", timeout=0.5) as resp:
                    if resp.status == 200:
                        health_info[d] = json.loads(resp.read().decode("utf-8"))
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
                continue
        if len(health_info) < N_DOMAINS:
            time.sleep(0.25)
    if len(health_info) < N_DOMAINS:
        missing = [d for d in range(N_DOMAINS) if d not in health_info]
        raise RuntimeError(f"Collectors failed healthcheck within {timeout_s}s: {missing}")
    return [health_info[d] for d in range(N_DOMAINS)]


def set_collector_mode(domain_id: int, config: Dict[str, object]) -> None:
    data = json.dumps(config).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URLS[domain_id]}/admin/mode",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with LOCAL_HTTP.open(req, timeout=2.0) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Mode update failed for D{domain_id}: HTTP {resp.status}")


def query_single_collector(domain_id: int, scenario: str, round_id: int) -> Tuple[int, bool, float, List[Dict[str, object]]]:
    url = f"{BASE_URLS[domain_id]}/attest?scenario={scenario}&round={round_id}"
    t0 = time.perf_counter()
    try:
        with LOCAL_HTTP.open(url, timeout=HTTP_TIMEOUT_S) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            rtt_ms = (time.perf_counter() - t0) * 1000.0
            return domain_id, True, rtt_ms, list(body["records"])
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
        rtt_ms = (time.perf_counter() - t0) * 1000.0
        return domain_id, False, rtt_ms, []


def verify_and_admit(
    raw_records: Sequence[Dict[str, object]],
    now_s: float,
    seen_ids: Set[str],
    enforce_freshness: bool = True,
) -> List[Dict[str, object]]:
    admitted: List[Dict[str, object]] = []
    for rec in raw_records:
        d = int(rec["domain_id"])
        if d not in DOMAIN_KEYS:
            continue
        rid = str(rec["record_id"])
        a_idx = int(rec["assertion_idx"])
        v = int(rec["verdict"])
        rnd = int(rec["round_id"])
        ts = float(rec["timestamp_s"])
        sig_hex = str(rec["signature_hex"])
        payload = f"{rid}|{d}|{a_idx}|{v}|{rnd}|{ts:.3f}".encode("utf-8")
        expected = hmac.new(DOMAIN_KEYS[d], payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, sig_hex):
            continue
        if enforce_freshness:
            if (now_s - ts) > MAX_AGE_S or (ts - now_s) > 2.0:
                continue
            if rid in seen_ids:
                continue
            seen_ids.add(rid)
        admitted.append(rec)
    return admitted


def evaluate_policy(admitted: Sequence[Dict[str, object]], method: str) -> Tuple[str, int]:
    d_pos: List[Set[int]] = [set() for _ in range(N_ASSERTIONS)]
    d_neg: List[Set[int]] = [set() for _ in range(N_ASSERTIONS)]
    pos_counts = [0] * N_ASSERTIONS
    neg_counts = [0] * N_ASSERTIONS
    total_pos = 0
    total_all = 0

    for rec in admitted:
        d = int(rec["domain_id"])
        a_idx = int(rec["assertion_idx"])
        v = int(rec["verdict"])
        if v == 1:
            d_pos[a_idx].add(d)
            pos_counts[a_idx] += 1
            total_pos += 1
        else:
            d_neg[a_idx].add(d)
            neg_counts[a_idx] += 1
        total_all += 1

    raw_c = set.intersection(*d_pos) if d_pos else set()

    if method == "ARQA":
        c_pos = set.intersection(*d_pos)
        c_neg = set.intersection(*d_neg)
        if len(c_pos) >= QUORUM_Q:
            return "Affirmative", len(c_pos)
        if len(c_neg) >= QUORUM_Q:
            return "Rejected", len(c_pos)
        return "Indeterminate", len(c_pos)

    if method == "ARQA_ConflictVeto":
        vetoed: Set[int] = set()
        for a_i in range(N_ASSERTIONS):
            vetoed |= d_pos[a_i] & d_neg[a_i]
        f_pos = [s - vetoed for s in d_pos]
        f_neg = [s - vetoed for s in d_neg]
        c_pos = set.intersection(*f_pos)
        c_neg = set.intersection(*f_neg)
        if len(c_pos) >= QUORUM_Q:
            return "Affirmative", len(c_pos)
        if len(c_neg) >= QUORUM_Q:
            return "Rejected", len(c_pos)
        return "Indeterminate", len(c_pos)

    if method == "PerAssertDomMaj":
        if all(len(s) >= QUORUM_Q for s in d_pos):
            return "Affirmative", len(raw_c)
        if all(len(s) >= QUORUM_Q for s in d_neg):
            return "Rejected", len(raw_c)
        return "Indeterminate", len(raw_c)

    if method == "GlobalDomMaj":
        u_pos = set.union(*d_pos)
        u_neg = set.union(*d_neg)
        if len(u_pos) >= QUORUM_Q:
            return "Affirmative", len(raw_c)
        if len(u_neg) >= QUORUM_Q:
            return "Rejected", len(raw_c)
        return "Indeterminate", len(raw_c)

    if method == "SourceMaj":
        if total_all == 0:
            return "Indeterminate", len(raw_c)
        if total_pos * 2 > total_all:
            return "Affirmative", len(raw_c)
        return "Rejected", len(raw_c)

    if method == "NaiveQ3":
        if all(c >= QUORUM_Q for c in pos_counts):
            return "Affirmative", len(raw_c)
        if all(c >= QUORUM_Q for c in neg_counts):
            return "Rejected", len(raw_c)
        return "Indeterminate", len(raw_c)

    raise ValueError(f"Unknown method: {method}")


def write_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write empty CSV {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    t_start = time.perf_counter()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    docker_version = run_docker(["version", "--format", "{{.Server.Version}}"])
    image_id = run_docker(["image", "inspect", "python:3.12-slim", "--format", "{{.Id}}"])

    # Clean any stale compose stack first
    run_docker(["compose", "-f", str(COMPOSE_FILE), "down", "-v", "--remove-orphans"], check=False)

    paused_now: List[str] = []
    container_meta: List[Dict[str, object]] = []
    summary_rows: List[Dict[str, object]] = []
    round_trace_rows: List[Dict[str, object]] = []

    try:
        print(f"Starting 5 isolated Docker collectors on Docker Engine {docker_version}...")
        run_docker(["compose", "-f", str(COMPOSE_FILE), "up", "-d"])
        health_list = wait_for_collectors(timeout_s=25.0)
        for d, cname in enumerate(CONTAINER_NAMES):
            cid = run_docker(["inspect", "-f", "{{.Id}}", cname])[:12]
            cip = run_docker(
                ["inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", cname]
            )
            container_meta.append(
                {
                    "domain_id": d,
                    "container_name": cname,
                    "container_id_short": cid,
                    "bridge_ip": cip,
                    "hostname": health_list[d]["hostname"],
                    "host_port": 18100 + d,
                }
            )
        print("All 5 Docker collectors LIVE:", [(m["container_name"], m["container_id_short"], m["bridge_ip"]) for m in container_meta])

        regimes = [
            {
                "name": "T1_nominal_healthy",
                "ground_truth_aff": True,
                "pause": [],
                "enforce_freshness": True,
                "configs": [
                    {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""}
                    for _ in range(5)
                ],
            },
            {
                "name": "T2_split_support_live",
                "ground_truth_aff": False,
                "pause": [],
                "enforce_freshness": True,
                "configs": [
                    {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [1, 1, 0], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [1, 0, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 0, 0], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                ],
            },
            {
                "name": "T3_flood_d0_compromised",
                "ground_truth_aff": False,
                "pause": [],
                "enforce_freshness": True,
                "configs": [
                    {"verdicts": [1, 1, 1], "multiplicity": 20, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 0, 0], "multiplicity": 1, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 0, 0], "multiplicity": 1, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 0, 0], "multiplicity": 1, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 0, 0], "multiplicity": 1, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                ],
            },
            {
                "name": "T4_flood_d0_equivocation",
                "ground_truth_aff": False,
                "pause": [],
                "enforce_freshness": True,
                "configs": [
                    {"verdicts": [1, 1, 1], "multiplicity": 20, "equivocate": True, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 0, 0], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                    {"verdicts": [0, 0, 0], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""},
                ],
            },
            {
                "name": "T5_docker_pause_1node",
                "ground_truth_aff": True,
                "pause": ["arqa-collector-d4"],
                "enforce_freshness": True,
                "configs": [
                    {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""}
                    for _ in range(5)
                ],
            },
            {
                "name": "T6_docker_pause_3nodes",
                "ground_truth_aff": False,
                "pause": ["arqa-collector-d2", "arqa-collector-d3", "arqa-collector-d4"],
                "enforce_freshness": True,
                "configs": [
                    {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": ""}
                    for _ in range(5)
                ],
            },
            {
                "name": "T7_clock_skew_stale",
                "ground_truth_aff": False,
                "pause": [],
                "enforce_freshness": True,
                "configs": [
                    {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": -120.0, "fixed_nonce_prefix": ""}
                    for _ in range(5)
                ],
            },
        ]

        unhardened_stale_fp = 0
        hardened_stale_fp = 0
        unhardened_nonce_fp = 0
        hardened_nonce_fp = 0
        total_records_verified = 0

        for reg in regimes:
            rname = str(reg["name"])
            gt_aff = bool(reg["ground_truth_aff"])
            to_pause = list(reg["pause"])
            configs = list(reg["configs"])

            # Configure all 5 containers BEFORE applying any docker pause
            for d in range(N_DOMAINS):
                set_collector_mode(d, configs[d])

            if to_pause:
                run_docker(["pause", *to_pause])
                paused_now = list(to_pause)

            seen_ids: Set[str] = set()
            round_rtts_ms: List[float] = []
            admit_us_list: List[float] = []
            reachable_counts: List[int] = []
            per_method_aff = {m: 0 for m in METHODS}
            per_method_indet = {m: 0 for m in METHODS}
            per_method_dec_us: Dict[str, List[float]] = {m: [] for m in METHODS}

            try:
                for rnd in range(ROUNDS_PER_REGIME):
                    t_r0 = time.perf_counter()
                    with concurrent.futures.ThreadPoolExecutor(max_workers=N_DOMAINS) as pool:
                        futs = [
                            pool.submit(query_single_collector, d, rname, rnd)
                            for d in range(N_DOMAINS)
                        ]
                        res_list = [f.result() for f in futs]
                    round_rtt_ms = (time.perf_counter() - t_r0) * 1000.0
                    round_rtts_ms.append(round_rtt_ms)

                    all_records: List[Dict[str, object]] = []
                    n_reach = 0
                    for _d, ok, _rtt, recs in res_list:
                        if ok:
                            n_reach += 1
                            all_records.extend(recs)
                    reachable_counts.append(n_reach)
                    total_records_verified += len(all_records)

                    now_s = time.time()
                    t_a0 = time.perf_counter_ns()
                    admitted = verify_and_admit(all_records, now_s, seen_ids, enforce_freshness=True)
                    admit_us = (time.perf_counter_ns() - t_a0) / 1000.0
                    admit_us_list.append(admit_us)

                    if rname == "T7_clock_skew_stale":
                        adm_unh = verify_and_admit(all_records, now_s, set(), enforce_freshness=False)
                        if evaluate_policy(adm_unh, "ARQA")[0] == "Affirmative":
                            unhardened_stale_fp += 1
                        if evaluate_policy(admitted, "ARQA")[0] == "Affirmative":
                            hardened_stale_fp += 1

                    for m in METHODS:
                        t_d0 = time.perf_counter_ns()
                        dec, c_size = evaluate_policy(admitted, m)
                        dec_us = (time.perf_counter_ns() - t_d0) / 1000.0
                        per_method_dec_us[m].append(dec_us)
                        if dec == "Affirmative":
                            per_method_aff[m] += 1
                        if dec == "Indeterminate":
                            per_method_indet[m] += 1
                        round_trace_rows.append(
                            {
                                "regime": rname,
                                "round_id": rnd,
                                "ground_truth_aff": int(gt_aff),
                                "reachable_containers": n_reach,
                                "raw_records": len(all_records),
                                "admitted_records": len(admitted),
                                "http_round_rtt_ms": round(round_rtt_ms, 3),
                                "hmac_admit_us": round(admit_us, 2),
                                "method": m,
                                "decision": dec,
                                "common_pos_size": c_size,
                                "decision_us": round(dec_us, 2),
                            }
                        )
            finally:
                if paused_now:
                    run_docker(["unpause", *paused_now])
                    paused_now = []
                    time.sleep(0.2)

            for m in METHODS:
                aff_cnt = per_method_aff[m]
                ind_cnt = per_method_indet[m]
                if gt_aff:
                    tc_pct = round(100.0 * aff_cnt / ROUNDS_PER_REGIME, 2)
                    fc_pct = -1.0
                    fc_lo, fc_hi = -1.0, -1.0
                else:
                    tc_pct = -1.0
                    fc_pct = round(100.0 * aff_cnt / ROUNDS_PER_REGIME, 2)
                    fc_lo, fc_hi = wilson_ci95(aff_cnt, ROUNDS_PER_REGIME)
                summary_rows.append(
                    {
                        "regime": rname,
                        "ground_truth_aff": int(gt_aff),
                        "rounds": ROUNDS_PER_REGIME,
                        "mean_reachable_containers": round(statistics.mean(reachable_counts), 2),
                        "method": m,
                        "affirmative_count": aff_cnt,
                        "false_cert_pct": fc_pct,
                        "false_cert_wilson95_lo": fc_lo,
                        "false_cert_wilson95_hi": fc_hi,
                        "true_cert_pct": tc_pct,
                        "indeterminate_pct": round(100.0 * ind_cnt / ROUNDS_PER_REGIME, 2),
                        "median_http_rtt_ms": round(statistics.median(round_rtts_ms), 2),
                        "p95_http_rtt_ms": round(sorted(round_rtts_ms)[int(0.95 * len(round_rtts_ms))], 2),
                        "median_hmac_admit_us": round(statistics.median(admit_us_list), 2),
                        "median_decision_us": round(statistics.median(per_method_dec_us[m]), 2),
                    }
                )

        # Extra live nonce-replay test (T8): capture 1 live healthy batch with fresh timestamps, then replay 30 times
        for d in range(N_DOMAINS):
            set_collector_mode(
                d,
                {"verdicts": [1, 1, 1], "multiplicity": 3, "equivocate": False, "clock_skew_s": 0.0, "fixed_nonce_prefix": "replay-fixed"},
            )
        replay_seen: Set[str] = set()
        # Round 0 legitimate ingestion registers nonces
        with concurrent.futures.ThreadPoolExecutor(max_workers=N_DOMAINS) as pool:
            futs0 = [pool.submit(query_single_collector, d, "T8_nonce_replay", 0) for d in range(N_DOMAINS)]
            recs0 = [rec for f in futs0 for rec in f.result()[3]]
        _ = verify_and_admit(recs0, time.time(), replay_seen, enforce_freshness=True)
        for rnd in range(1, ROUNDS_PER_REGIME + 1):
            with concurrent.futures.ThreadPoolExecutor(max_workers=N_DOMAINS) as pool:
                futs = [pool.submit(query_single_collector, d, "T8_nonce_replay", rnd) for d in range(N_DOMAINS)]
                recs = [rec for f in futs for rec in f.result()[3]]
            now_s = time.time()
            # Without nonce cache (timestamp check only) vs with persistent nonce cache
            adm_no_nonce = verify_and_admit(recs, now_s, set(), enforce_freshness=True)
            adm_with_nonce = verify_and_admit(recs, now_s, replay_seen, enforce_freshness=True)
            if evaluate_policy(adm_no_nonce, "ARQA")[0] == "Affirmative":
                unhardened_nonce_fp += 1
            if evaluate_policy(adm_with_nonce, "ARQA")[0] == "Affirmative":
                hardened_nonce_fp += 1

    finally:
        if paused_now:
            run_docker(["unpause", *paused_now], check=False)
        print("Tearing down all Docker containers and isolated bridge network...")
        run_docker(["compose", "-f", str(COMPOSE_FILE), "down", "-v", "--remove-orphans"], check=False)
        leftover = run_docker(["ps", "-a", "--filter", "name=arqa-collector-", "--format", "{{.Names}}"], check=False)
        if leftover.strip():
            run_docker(["rm", "-f", *leftover.splitlines()], check=False)

    leftover_verify = run_docker(["ps", "-a", "--filter", "name=arqa-collector-", "--format", "{{.Names}}"], check=False)

    write_csv(RESULTS_DIR / "docker_testbed_summary.csv", summary_rows)
    write_csv(RESULTS_DIR / "docker_testbed_rounds.csv", round_trace_rows)

    meta_report = {
        "testbed": "Live_5Collector_Docker_Quorum_Testbed",
        "executed_in_real_docker": True,
        "docker_engine_version": docker_version,
        "base_image": "python:3.12-slim",
        "base_image_id": image_id,
        "n_containers": N_DOMAINS,
        "quorum_q": QUORUM_Q,
        "rounds_per_regime": ROUNDS_PER_REGIME,
        "total_live_rounds": len(regimes) * ROUNDS_PER_REGIME + ROUNDS_PER_REGIME,
        "total_signed_records_verified": total_records_verified,
        "containers": container_meta,
        "freshness_and_replay_gate": {
            "rounds": ROUNDS_PER_REGIME,
            "unhardened_clock_skew_fp": unhardened_stale_fp,
            "hardened_clock_skew_fp": hardened_stale_fp,
            "unhardened_nonce_replay_fp": unhardened_nonce_fp,
            "hardened_nonce_replay_fp": hardened_nonce_fp,
        },
        "cleanup_verified_zero_leftover_containers": (leftover_verify.strip() == ""),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "runtime_seconds": round(time.perf_counter() - t_start, 3),
    }
    (RESULTS_DIR / "docker_testbed_provenance.json").write_text(
        json.dumps(meta_report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print("=== LIVE 5-COLLECTOR DOCKER QUORUM TESTBED COMPLETE ===")
    print(f"Docker Engine={docker_version} | CleanupZeroLeftovers={meta_report['cleanup_verified_zero_leftover_containers']} | Runtime={meta_report['runtime_seconds']}s")
    for row in summary_rows:
        print(
            f"{row['regime']:25s} | reach={row['mean_reachable_containers']:.1f}/5 | {row['method']:18s} | "
            f"FC={row['false_cert_pct']:6.2f}% | TC={row['true_cert_pct']:6.2f}% | Ind={row['indeterminate_pct']:5.2f}% | "
            f"RTT={row['median_http_rtt_ms']:6.2f}ms (p95={row['p95_http_rtt_ms']:6.2f}ms) | "
            f"HMAC={row['median_hmac_admit_us']:6.1f}us | Dec={row['median_decision_us']:5.1f}us"
        )
    print("Freshness/Replay Gate:", meta_report["freshness_and_replay_gate"])


if __name__ == "__main__":
    main()
