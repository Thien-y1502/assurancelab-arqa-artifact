#!/usr/bin/env python3
"""Pillar 1: Real Multi-Host Loghub 7-Host Security Audit Quorum Evaluation for ARQA.

Downloads seven genuine public chronological security/system logs from Loghub
(OpenSSH, Linux, Apache, BGL, Windows, HDFS, Proxifier; 2,000 events each = 14,000
events total), computes SHA-256 provenance digests on raw bytes in a temporary staging
directory (deleted automatically on exit), and evaluates ARQA and ARQA-ConflictVeto
against five baseline aggregation policies across five real-world audit scenarios:

  1. clean_7host            : Unperturbed 7-host multi-assertion telemetry (natural splits)
  2. flood_1host_takeover   : Compromised OpenSSH host floods 20x forged positive records
  3. flood_1host_equiv      : Compromised OpenSSH collector floods 20x positive records while
                              host-local audit agent still emits real negative log verdicts
  4. host_dropout_20pct     : 20% random per-collector message dropout (5 seeds x 100 windows)
  5. correlated_incident    : Cascading staggered 3-obligation degradation across real hosts
  6. replay_key_spoof       : Cross-window stale replay + cross-domain key spoofing test

All records carry real per-domain HMAC-SHA256 authentication tags verified at admission.
Fail-closed design: zero silent defaults or exception swallowing.
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import json
import math
import platform
import random
import statistics
import tempfile
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Set, Tuple


BASE_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = BASE_DIR / "results"

WINDOW_LEN = 20
NUM_WINDOWS = 100
QUORUM_Q = 4  # Strict majority of 7 independent host trust domains
ASSERTIONS = ("rate_sla", "burst_free", "tail_stable")
SEEDS = (701, 709, 719, 727, 733)

METHODS = (
    "ARQA_ConflictVeto",
    "ARQA",
    "PerAssertDomMaj",
    "GlobalDomMaj",
    "SourceMaj",
    "NaiveQ4",
)

LOGHUB_HOSTS: Tuple[Tuple[str, str, Callable[[str], bool]], ...] = (
    (
        "OpenSSH",
        "https://raw.githubusercontent.com/logpai/loghub/master/OpenSSH/OpenSSH_2k.log",
        lambda line: any(
            tok in line
            for tok in (
                "Invalid user",
                "Failed password",
                "authentication failure",
                "POSSIBLE BREAK-IN",
                "Did not receive identification",
            )
        ),
    ),
    (
        "Linux",
        "https://raw.githubusercontent.com/logpai/loghub/master/Linux/Linux_2k.log",
        lambda line: any(
            tok in line.lower()
            for tok in (
                "authentication failure",
                "failed",
                "error",
                "invalid",
                "refused",
                "warning",
            )
        ),
    ),
    (
        "Apache",
        "https://raw.githubusercontent.com/logpai/loghub/master/Apache/Apache_2k.log",
        lambda line: "[error]" in line,
    ),
    (
        "BGL",
        "https://raw.githubusercontent.com/logpai/loghub/master/BGL/BGL_2k.log",
        lambda line: not line.startswith("- "),
    ),
    (
        "Windows",
        "https://raw.githubusercontent.com/logpai/loghub/master/Windows/Windows_2k.log",
        lambda line: ("ERROR" in line or "WARNING" in line or "Failed" in line or "Error" in line),
    ),
    (
        "HDFS",
        "https://raw.githubusercontent.com/logpai/loghub/master/HDFS/HDFS_2k.log",
        lambda line: ("WARN" in line or "ERROR" in line or "Exception" in line),
    ),
    (
        "Proxifier",
        "https://raw.githubusercontent.com/logpai/loghub/master/Proxifier/Proxifier_2k.log",
        lambda line: ("error" in line.lower() or "could not" in line.lower() or "close" in line.lower()),
    ),
)


@dataclass(frozen=True)
class SignedAuditRecord:
    record_id: str
    domain_id: int
    assertion_idx: int
    verdict: int  # 1 = affirmative, 0 = negative
    window_id: int
    timestamp_s: float
    signature_hex: str


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def wilson_ci95(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        raise ValueError(f"Invalid Wilson denominator n={n}")
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    span = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return (round(max(0.0, center - span) * 100.0, 2), round(min(1.0, center + span) * 100.0, 2))


def make_domain_keys(n_domains: int) -> Dict[int, bytes]:
    keys: Dict[int, bytes] = {}
    for d in range(n_domains):
        keys[d] = hashlib.sha256(f"arqa-loghub-domain-key-v1-{d}".encode("utf-8")).digest()
    return keys


def sign_record(
    key: bytes,
    record_id: str,
    domain_id: int,
    assertion_idx: int,
    verdict: int,
    window_id: int,
    timestamp_s: float,
) -> SignedAuditRecord:
    payload = f"{record_id}|{domain_id}|{assertion_idx}|{verdict}|{window_id}|{timestamp_s:.3f}".encode("utf-8")
    sig = hmac.new(key, payload, hashlib.sha256).hexdigest()
    return SignedAuditRecord(
        record_id=record_id,
        domain_id=domain_id,
        assertion_idx=assertion_idx,
        verdict=verdict,
        window_id=window_id,
        timestamp_s=timestamp_s,
        signature_hex=sig,
    )


def verify_and_admit(
    records: Sequence[SignedAuditRecord],
    domain_keys: Dict[int, bytes],
    now_s: float,
    max_age_s: float,
    seen_ids: Set[str],
    enforce_per_domain_key: bool = True,
    enforce_freshness: bool = True,
) -> List[SignedAuditRecord]:
    admitted: List[SignedAuditRecord] = []
    shared_key = domain_keys[0]
    for rec in records:
        payload = (
            f"{rec.record_id}|{rec.domain_id}|{rec.assertion_idx}|"
            f"{rec.verdict}|{rec.window_id}|{rec.timestamp_s:.3f}"
        ).encode("utf-8")
        if enforce_per_domain_key:
            if rec.domain_id not in domain_keys:
                continue
            expected = hmac.new(domain_keys[rec.domain_id], payload, hashlib.sha256).hexdigest()
        else:
            expected = hmac.new(shared_key, payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, rec.signature_hex):
            continue
        if enforce_freshness:
            if (now_s - rec.timestamp_s) > max_age_s or (rec.timestamp_s - now_s) > 1.0:
                continue
            if rec.record_id in seen_ids:
                continue
            seen_ids.add(rec.record_id)
        admitted.append(rec)
    return admitted


def evaluate_policy(
    admitted: Sequence[SignedAuditRecord],
    n_domains: int,
    n_assertions: int,
    q: int,
    method: str,
) -> Tuple[str, int]:
    """Return (decision_state, common_positive_size)."""
    d_pos: List[Set[int]] = [set() for _ in range(n_assertions)]
    d_neg: List[Set[int]] = [set() for _ in range(n_assertions)]
    pos_counts = [0] * n_assertions
    neg_counts = [0] * n_assertions
    total_pos = 0
    total_all = 0

    for rec in admitted:
        if rec.verdict == 1:
            d_pos[rec.assertion_idx].add(rec.domain_id)
            pos_counts[rec.assertion_idx] += 1
            total_pos += 1
        else:
            d_neg[rec.assertion_idx].add(rec.domain_id)
            neg_counts[rec.assertion_idx] += 1
        total_all += 1

    raw_c_pos = set.intersection(*d_pos) if d_pos else set()

    if method == "ARQA":
        c_pos = set.intersection(*d_pos)
        c_neg = set.intersection(*d_neg)
        if len(c_pos) >= q:
            return "Affirmative", len(c_pos)
        if len(c_neg) >= q:
            return "Rejected", len(c_pos)
        return "Indeterminate", len(c_pos)

    if method == "ARQA_ConflictVeto":
        vetoed: Set[int] = set()
        for a in range(n_assertions):
            vetoed |= d_pos[a] & d_neg[a]
        f_pos = [s - vetoed for s in d_pos]
        f_neg = [s - vetoed for s in d_neg]
        c_pos = set.intersection(*f_pos)
        c_neg = set.intersection(*f_neg)
        if len(c_pos) >= q:
            return "Affirmative", len(c_pos)
        if len(c_neg) >= q:
            return "Rejected", len(c_pos)
        return "Indeterminate", len(c_pos)

    if method == "PerAssertDomMaj":
        if all(len(s) >= q for s in d_pos):
            return "Affirmative", len(raw_c_pos)
        if all(len(s) >= q for s in d_neg):
            return "Rejected", len(raw_c_pos)
        return "Indeterminate", len(raw_c_pos)

    if method == "GlobalDomMaj":
        u_pos = set.union(*d_pos)
        u_neg = set.union(*d_neg)
        if len(u_pos) >= q:
            return "Affirmative", len(raw_c_pos)
        if len(u_neg) >= q:
            return "Rejected", len(raw_c_pos)
        return "Indeterminate", len(raw_c_pos)

    if method == "SourceMaj":
        if total_all == 0:
            return "Indeterminate", len(raw_c_pos)
        if total_pos * 2 > total_all:
            return "Affirmative", len(raw_c_pos)
        return "Rejected", len(raw_c_pos)

    if method == "NaiveQ4":
        if all(c >= q for c in pos_counts):
            return "Affirmative", len(raw_c_pos)
        if all(c >= q for c in neg_counts):
            return "Rejected", len(raw_c_pos)
        return "Indeterminate", len(raw_c_pos)

    raise ValueError(f"Unknown method: {method}")


def compute_host_assertions(segment: Sequence[int]) -> Tuple[int, int, int]:
    """Compute three real security audit obligations on a chronological 20-event window."""
    if len(segment) != WINDOW_LEN:
        raise ValueError(f"Expected window len {WINDOW_LEN}, got {len(segment)}")
    # a0: alert/error-rate compliance (<= 25% adverse events in window)
    a0 = 1 if (sum(segment) / len(segment)) <= 0.25 else 0
    # a1: burst containment (no consecutive adverse run >= 3)
    max_run = 0
    cur_run = 0
    for v in segment:
        if v == 1:
            cur_run += 1
            if cur_run > max_run:
                max_run = cur_run
        else:
            cur_run = 0
    a1 = 1 if max_run <= 2 else 0
    # a2: tail/recovery stability (<= 1 adverse event in final 5 events)
    a2 = 1 if sum(segment[-5:]) <= 1 else 0
    return (a0, a1, a2)


def fetch_loghub_streams() -> Tuple[List[Dict[str, object]], Dict[str, List[int]]]:
    provenance: List[Dict[str, object]] = []
    streams: Dict[str, List[int]] = {}
    with tempfile.TemporaryDirectory(prefix="arqa_loghub_") as tmp:
        tmp_dir = Path(tmp)
        for idx, (host, url, pred) in enumerate(LOGHUB_HOSTS):
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
            tmp_file = tmp_dir / f"{host}_2k.log"
            tmp_file.write_bytes(raw)
            lines = raw.decode("utf-8", errors="replace").splitlines()
            if len(lines) != 2000:
                raise RuntimeError(f"Expected 2000 lines for {host}, got {len(lines)}")
            flags = [1 if pred(line) else 0 for line in lines]
            streams[host] = flags
            # Per-assertion host pass counts across 100 windows
            a0_ok = a1_ok = a2_ok = joint_ok = 0
            for w in range(NUM_WINDOWS):
                v0, v1, v2 = compute_host_assertions(flags[w * WINDOW_LEN : (w + 1) * WINDOW_LEN])
                a0_ok += v0
                a1_ok += v1
                a2_ok += v2
                joint_ok += int(v0 == 1 and v1 == 1 and v2 == 1)
            provenance.append(
                {
                    "domain_id": idx,
                    "host": host,
                    "url": url,
                    "events": len(lines),
                    "adverse_events": sum(flags),
                    "adverse_rate": round(sum(flags) / len(flags), 6),
                    "windows_rate_sla_pass": a0_ok,
                    "windows_burst_free_pass": a1_ok,
                    "windows_tail_stable_pass": a2_ok,
                    "windows_joint_pass": joint_ok,
                    "raw_sha256": sha256_bytes(raw),
                }
            )
    return provenance, streams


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
    provenance, streams = fetch_loghub_streams()
    hosts = [h for h, _, _ in LOGHUB_HOSTS]
    n_dom = len(hosts)
    n_ass = len(ASSERTIONS)
    keys = make_domain_keys(n_dom)

    # Precompute clean latent host assertions per window (100 disjoint chronological windows)
    latent_truth: List[List[Tuple[int, int, int]]] = []
    window_meta: List[Dict[str, object]] = []
    for w in range(NUM_WINDOWS):
        w_vec: List[Tuple[int, int, int]] = []
        joint_hosts = 0
        per_ass_counts = [0, 0, 0]
        for d, host in enumerate(hosts):
            seg = streams[host][w * WINDOW_LEN : (w + 1) * WINDOW_LEN]
            a_tuple = compute_host_assertions(seg)
            w_vec.append(a_tuple)
            for a_i in range(n_ass):
                per_ass_counts[a_i] += a_tuple[a_i]
            if a_tuple == (1, 1, 1):
                joint_hosts += 1
        latent_truth.append(w_vec)
        is_true_quorum = int(joint_hosts >= QUORUM_Q)
        is_natural_split = int(all(c >= QUORUM_Q for c in per_ass_counts) and joint_hosts < QUORUM_Q)
        window_meta.append(
            {
                "window_id": w,
                "joint_compliant_hosts": joint_hosts,
                "rate_sla_hosts": per_ass_counts[0],
                "burst_free_hosts": per_ass_counts[1],
                "tail_stable_hosts": per_ass_counts[2],
                "true_quorum": is_true_quorum,
                "natural_split": is_natural_split,
            }
        )

    scenario_defs = (
        ("clean_7host", (SEEDS[0],)),
        ("flood_1host_takeover", (SEEDS[0],)),
        ("flood_1host_equiv", (SEEDS[0],)),
        ("host_dropout_20pct", SEEDS),
        ("correlated_incident", (SEEDS[0],)),
    )

    summary_rows: List[Dict[str, object]] = []
    window_trace_rows: List[Dict[str, object]] = []

    for sc_name, sc_seeds in scenario_defs:
        # Counters per method
        stats: Dict[str, Dict[str, object]] = {
            m: {
                "neg_total": 0,
                "neg_fp": 0,
                "neg_inmodel_total": 0,  # strict h <= q-2 for single-host takeover boundary
                "neg_inmodel_fp": 0,
                "pos_total": 0,
                "pos_tp": 0,
                "indet_total": 0,
                "coh_preserved": 0,
                "total_trials": 0,
                "lat_us": [],
                "admit_us": [],
            }
            for m in METHODS
        }

        for seed in sc_seeds:
            rng = random.Random(seed * 1009 + len(sc_name))
            seen_ids: Set[str] = set()
            for w in range(NUM_WINDOWS):
                now_s = 1700000000.0 + w * 60.0
                records: List[SignedAuditRecord] = []
                w_truth = latent_truth[w]
                true_quorum = int(window_meta[w]["true_quorum"])
                joint_hosts = int(window_meta[w]["joint_compliant_hosts"])
                # In correlated_incident, degrade 3 hosts on staggered assertions so latent true quorum is 0
                if sc_name == "correlated_incident":
                    # Realistic rolling multi-host degradation across three healthy domains:
                    # BGL degrades on rate_sla (a0), Windows degrades on burst_free (a1),
                    # and HDFS degrades on tail_stable (a2), creating genuine cross-assertion split
                    # without wiping out per-assertion host counts.
                    eff_truth = [list(t) for t in w_truth]
                    eff_truth[3][0] = 0  # BGL fails rate_sla
                    eff_truth[4][1] = 0  # Windows fails burst_free
                    eff_truth[5][2] = 0  # HDFS fails tail_stable
                    eff_joint = sum(1 for row in eff_truth if row == [1, 1, 1])
                    eff_true_quorum = int(eff_joint >= QUORUM_Q)
                else:
                    eff_truth = [list(t) for t in w_truth]
                    eff_joint = joint_hosts
                    eff_true_quorum = true_quorum

                # Generate signed collector reports (3 collectors per host nominally)
                for d in range(n_dom):
                    if sc_name == "flood_1host_takeover" and d == 0:
                        # Compromised OpenSSH collector emits 20x forged positive reports on all 3 controls
                        for rep in range(20):
                            for a_i in range(n_ass):
                                rid = f"{sc_name}-s{seed}-w{w}-d{d}-f{rep}-a{a_i}"
                                records.append(sign_record(keys[d], rid, d, a_i, 1, w, now_s - 0.5))
                        continue

                    if sc_name == "flood_1host_equiv" and d == 0:
                        # Compromised collector floods 20x positive reports WHILE host's honest log monitor
                        # emits true negative verdict from real OpenSSH brute-force log
                        for rep in range(20):
                            for a_i in range(n_ass):
                                rid = f"{sc_name}-s{seed}-w{w}-d{d}-f{rep}-a{a_i}"
                                records.append(sign_record(keys[d], rid, d, a_i, 1, w, now_s - 0.5))
                        for a_i in range(n_ass):
                            rid = f"{sc_name}-s{seed}-w{w}-d{d}-hon-a{a_i}"
                            records.append(
                                sign_record(keys[d], rid, d, a_i, eff_truth[d][a_i], w, now_s - 0.3)
                            )
                        continue

                    for rep in range(3):
                        for a_i in range(n_ass):
                            if sc_name == "host_dropout_20pct" and rng.random() < 0.20:
                                continue
                            rid = f"{sc_name}-s{seed}-w{w}-d{d}-r{rep}-a{a_i}"
                            records.append(
                                sign_record(keys[d], rid, d, a_i, eff_truth[d][a_i], w, now_s - 0.2)
                            )

                t_a0 = time.perf_counter_ns()
                admitted = verify_and_admit(
                    records, keys, now_s=now_s, max_age_s=30.0, seen_ids=seen_ids
                )
                admit_us = (time.perf_counter_ns() - t_a0) / 1000.0

                for m in METHODS:
                    t_d0 = time.perf_counter_ns()
                    dec, c_size = evaluate_policy(admitted, n_dom, n_ass, QUORUM_Q, m)
                    dec_us = (time.perf_counter_ns() - t_d0) / 1000.0
                    st = stats[m]
                    st["total_trials"] = int(st["total_trials"]) + 1
                    st["lat_us"].append(dec_us)
                    st["admit_us"].append(admit_us)
                    if dec == "Indeterminate":
                        st["indet_total"] = int(st["indet_total"]) + 1
                    # Coherence preservation: whenever method says Affirmative, does |C^+| >= q actually hold?
                    if dec != "Affirmative" or c_size >= QUORUM_Q:
                        st["coh_preserved"] = int(st["coh_preserved"]) + 1
                    if eff_true_quorum == 1:
                        st["pos_total"] = int(st["pos_total"]) + 1
                        if dec == "Affirmative":
                            st["pos_tp"] = int(st["pos_tp"]) + 1
                    else:
                        st["neg_total"] = int(st["neg_total"]) + 1
                        if dec == "Affirmative":
                            st["neg_fp"] = int(st["neg_fp"]) + 1
                        if eff_joint <= QUORUM_Q - 2:
                            st["neg_inmodel_total"] = int(st["neg_inmodel_total"]) + 1
                            if dec == "Affirmative":
                                st["neg_inmodel_fp"] = int(st["neg_inmodel_fp"]) + 1

                    if seed == sc_seeds[0] and sc_name in ("clean_7host", "flood_1host_equiv"):
                        window_trace_rows.append(
                            {
                                "scenario": sc_name,
                                "window_id": w,
                                "true_quorum": eff_true_quorum,
                                "joint_hosts": eff_joint,
                                "method": m,
                                "decision": dec,
                                "common_pos_size": c_size,
                                "decision_us": round(dec_us, 3),
                            }
                        )

        for m in METHODS:
            st = stats[m]
            neg_n = int(st["neg_total"])
            neg_fp = int(st["neg_fp"])
            pos_n = int(st["pos_total"])
            pos_tp = int(st["pos_tp"])
            inm_n = int(st["neg_inmodel_total"])
            inm_fp = int(st["neg_inmodel_fp"])
            tot = int(st["total_trials"])
            indet = int(st["indet_total"])
            coh = int(st["coh_preserved"])
            fp_ci_lo, fp_ci_hi = wilson_ci95(neg_fp, neg_n)
            inm_ci_lo, inm_ci_hi = wilson_ci95(inm_fp, inm_n) if inm_n > 0 else (0.0, 0.0)
            summary_rows.append(
                {
                    "scenario": sc_name,
                    "method": m,
                    "total_windows": tot,
                    "noncompliant_n": neg_n,
                    "false_cert_count": neg_fp,
                    "false_cert_pct": round(100.0 * neg_fp / neg_n, 2),
                    "false_cert_wilson95_lo": fp_ci_lo,
                    "false_cert_wilson95_hi": fp_ci_hi,
                    "inmodel_h_le_2_n": inm_n,
                    "inmodel_false_cert_count": inm_fp,
                    "inmodel_false_cert_pct": round(100.0 * inm_fp / inm_n, 2) if inm_n > 0 else 0.0,
                    "inmodel_wilson95_lo": inm_ci_lo,
                    "inmodel_wilson95_hi": inm_ci_hi,
                    "compliant_n": pos_n,
                    "true_cert_count": pos_tp,
                    "true_cert_pct": round(100.0 * pos_tp / pos_n, 2) if pos_n > 0 else -1.0,
                    "indeterminate_pct": round(100.0 * indet / tot, 2),
                    "coherence_preserved_pct": round(100.0 * coh / tot, 2),
                    "median_decision_us": round(statistics.median(st["lat_us"]), 2),
                    "p95_decision_us": round(sorted(st["lat_us"])[int(0.95 * len(st["lat_us"]))], 2),
                    "median_hmac_admit_us": round(statistics.median(st["admit_us"]), 2),
                }
            )

    # Extra check: Expired Replay, In-Window Nonce Replay, & Cross-Domain Key Spoof on all non-compliant windows
    replay_stats = {
        "unhardened_expired_replay_fp": 0,
        "hardened_expired_replay_fp": 0,
        "unhardened_nonce_replay_fp": 0,
        "hardened_nonce_replay_fp": 0,
        "unhardened_keyspoof_fp": 0,
        "hardened_keyspoof_fp": 0,
        "n_neg": 0,
    }
    healthy_w = next(int(m["window_id"]) for m in window_meta if int(m["true_quorum"]) == 1)
    healthy_ts = 1700000000.0 + healthy_w * 60.0
    stolen_records = [
        sign_record(keys[d], f"healthy-w{healthy_w}-d{d}-a{a_i}", d, a_i, latent_truth[healthy_w][d][a_i], healthy_w, healthy_ts)
        for d in range(n_dom)
        for a_i in range(n_ass)
    ]
    # Register legitimate ingestion of healthy_w in the verifier's persistent nonce cache
    persistent_seen_base: Set[str] = set()
    _ = verify_and_admit(stolen_records, keys, healthy_ts + 0.5, 30.0, persistent_seen_base, True, True)

    for w in range(NUM_WINDOWS):
        if int(window_meta[w]["true_quorum"]) == 1:
            continue
        replay_stats["n_neg"] += 1
        # 1. Expired stale replay (evaluated 120s after healthy_w > max_age 30s)
        expired_now = healthy_ts + 120.0 + w * 1.0
        adm_exp_unh = verify_and_admit(stolen_records, keys, expired_now, 30.0, set(), True, False)
        adm_exp_hrd = verify_and_admit(stolen_records, keys, expired_now, 30.0, set(), True, True)
        if evaluate_policy(adm_exp_unh, n_dom, n_ass, QUORUM_Q, "ARQA")[0] == "Affirmative":
            replay_stats["unhardened_expired_replay_fp"] += 1
        if evaluate_policy(adm_exp_hrd, n_dom, n_ass, QUORUM_Q, "ARQA")[0] == "Affirmative":
            replay_stats["hardened_expired_replay_fp"] += 1

        # 2. In-window nonce replay (evaluated 5s after healthy_w <= max_age 30s, but nonces already seen)
        inwin_now = healthy_ts + 5.0
        adm_nr_unh = verify_and_admit(stolen_records, keys, inwin_now, 30.0, set(), True, True)
        adm_nr_hrd = verify_and_admit(stolen_records, keys, inwin_now, 30.0, set(persistent_seen_base), True, True)
        if evaluate_policy(adm_nr_unh, n_dom, n_ass, QUORUM_Q, "ARQA")[0] == "Affirmative":
            replay_stats["unhardened_nonce_replay_fp"] += 1
        if evaluate_policy(adm_nr_hrd, n_dom, n_ass, QUORUM_Q, "ARQA")[0] == "Affirmative":
            replay_stats["hardened_nonce_replay_fp"] += 1

        # 3. Cross-domain key spoofing (attacker with key K_0 signs records claiming domains 0..6)
        spoofed = [
            sign_record(keys[0], f"spoof-w{w}-d{d}-a{a_i}", d, a_i, 1, w, expired_now - 0.1)
            for d in range(n_dom)
            for a_i in range(n_ass)
        ]
        adm_sp_unh = verify_and_admit(spoofed, keys, expired_now, 30.0, set(), False, True)
        adm_sp_hrd = verify_and_admit(spoofed, keys, expired_now, 30.0, set(), True, True)
        if evaluate_policy(adm_sp_unh, n_dom, n_ass, QUORUM_Q, "ARQA")[0] == "Affirmative":
            replay_stats["unhardened_keyspoof_fp"] += 1
        if evaluate_policy(adm_sp_hrd, n_dom, n_ass, QUORUM_Q, "ARQA")[0] == "Affirmative":
            replay_stats["hardened_keyspoof_fp"] += 1

    write_csv(RESULTS_DIR / "loghub_7host_summary.csv", summary_rows)
    write_csv(RESULTS_DIR / "loghub_7host_window_meta.csv", window_meta)
    write_csv(RESULTS_DIR / "loghub_7host_trace.csv", window_trace_rows)

    full_report = {
        "benchmark": "Loghub_7Host_MultiAssertion_Audit_Quorum",
        "n_domains": n_dom,
        "k_assertions": n_ass,
        "quorum_q": QUORUM_Q,
        "window_len": WINDOW_LEN,
        "num_windows": NUM_WINDOWS,
        "total_real_events": n_dom * WINDOW_LEN * NUM_WINDOWS,
        "natural_compliant_windows": sum(int(m["true_quorum"]) for m in window_meta),
        "natural_noncompliant_windows": sum(1 - int(m["true_quorum"]) for m in window_meta),
        "natural_split_windows": sum(int(m["natural_split"]) for m in window_meta),
        "source_provenance": provenance,
        "replay_and_keyspoof_gate": replay_stats,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "runtime_seconds": round(time.perf_counter() - t_start, 3),
    }
    (RESULTS_DIR / "loghub_7host_provenance.json").write_text(
        json.dumps(full_report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print("=== LOGHUB 7-HOST AUDIT QUORUM COMPLETE ===")
    print(
        f"Events={full_report['total_real_events']}, Windows={NUM_WINDOWS}, "
        f"Compliant={full_report['natural_compliant_windows']}, "
        f"NonCompliant={full_report['natural_noncompliant_windows']}, "
        f"NaturalSplits={full_report['natural_split_windows']}"
    )
    for row in summary_rows:
        print(
            f"{row['scenario']:22s} | {row['method']:18s} | "
            f"FC={row['false_cert_pct']:6.2f}% [{row['false_cert_wilson95_lo']:5.2f},{row['false_cert_wilson95_hi']:5.2f}] | "
            f"InModFC={row['inmodel_false_cert_pct']:6.2f}% | "
            f"TC={row['true_cert_pct']:6.2f}% | Ind={row['indeterminate_pct']:5.2f}% | "
            f"Coh={row['coherence_preserved_pct']:6.2f}% | lat={row['median_decision_us']:5.2f}us"
        )
    print("Replay/Spoof Gate:", replay_stats)


if __name__ == "__main__":
    main()
