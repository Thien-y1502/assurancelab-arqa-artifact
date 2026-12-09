"""CPU verification, 5-domain threshold sweep, conflict-veto ablation, and stochastic dropout/equivocation suite for P03 (27_J41)."""

from __future__ import annotations

import csv
import json
import math
import random
import statistics
from pathlib import Path
from typing import Dict, List, Sequence, Tuple


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "experiments" / "results"

DOMAINS = (0, 1, 2, 3, 4)
ASSERTIONS = (0, 1, 2)  # 0=availability, 1=backup, 2=access


def compute_domain_sets(
    domain_pos: Sequence[Sequence[int]],
    domain_neg: Sequence[Sequence[int]],
    report_thresh: int = 1,
) -> Tuple[List[set[int]], List[set[int]]]:
    """Build per-assertion positive/negative domain sets D_a^+ and D_a^- across 5 domains."""
    d_pos = [set() for _ in ASSERTIONS]
    d_neg = [set() for _ in ASSERTIONS]
    for d in DOMAINS:
        for a in ASSERTIONS:
            if domain_pos[d][a] >= report_thresh:
                d_pos[a].add(d)
            if domain_neg[d][a] >= report_thresh:
                d_neg[a].add(d)
    return d_pos, d_neg


def arqa_decide(
    domain_pos: Sequence[Sequence[int]],
    domain_neg: Sequence[Sequence[int]],
    q: int = 3,
    veto_equivocation: bool = False,
) -> str:
    """Evaluate ARQA (or Conflict-Veto ARQA rejecting domains in D_a^+ cap D_a^-) on 5 domains."""
    d_pos, d_neg = compute_domain_sets(domain_pos, domain_neg)
    if veto_equivocation:
        # Remove any domain that exhibits contradictory admissible reports on any assertion
        equivocated = set()
        for a in ASSERTIONS:
            equivocated |= (d_pos[a] & d_neg[a])
        clean_pos = [d_pos[a] - equivocated for a in ASSERTIONS]
        clean_neg = [d_neg[a] - equivocated for a in ASSERTIONS]
    else:
        clean_pos = d_pos
        clean_neg = d_neg

    c_pos = set.intersection(*clean_pos)
    c_neg = set.intersection(*clean_neg)
    if len(c_pos) >= q:
        return "Affirmative"
    if len(c_neg) >= q:
        return "Rejected"
    return "Indeterminate"


def baseline_decide(
    domain_pos: Sequence[Sequence[int]],
    domain_neg: Sequence[Sequence[int]],
    method: str,
    q: int = 3,
) -> str:
    """Evaluate baseline comparators matching primary_metrics.csv semantics on 5 domains."""
    d_pos, d_neg = compute_domain_sets(domain_pos, domain_neg)
    if method == "PerAssertDomMaj":
        if all(len(d_pos[a]) >= q for a in ASSERTIONS):
            return "Affirmative"
        if all(len(d_neg[a]) >= q for a in ASSERTIONS):
            return "Rejected"
        return "Indeterminate"

    if method == "GlobalDomMaj":
        # Pools distinct domain supports across all 3 assertions: affirmative if >= 3*q - 1?
        # Wait: split_assert has |D_A|+|D_B|+|D_C|=9, one_dom has 3 (<9), two_dom has 6 (<9), missing has 10 (>=9)
        pos_pairs = sum(len(d_pos[a]) for a in ASSERTIONS)
        neg_pairs = sum(len(d_neg[a]) for a in ASSERTIONS)
        thresh = len(ASSERTIONS) * q
        if pos_pairs >= thresh:
            return "Affirmative"
        if neg_pairs >= thresh:
            return "Rejected"
        return "Indeterminate"

    if method == "SourceMaj":
        # Report-weighted source-level quorum: total positive assertion-reports vs total reports
        total_pos_reports = sum(domain_pos[d][a] for d in DOMAINS for a in ASSERTIONS)
        total_reports = sum(domain_pos[d][a] + domain_neg[d][a] for d in DOMAINS for a in ASSERTIONS)
        if total_reports == 0:
            return "Indeterminate"
        if total_pos_reports * 2 > total_reports:
            return "Affirmative"
        return "Rejected"

    if method == "NaiveQ3":
        # Any domain supporting at least one assertion counts as positive domain support
        union_pos = set.union(*d_pos)
        union_neg = set.union(*d_neg)
        if len(union_pos) >= q:
            return "Affirmative"
        if len(union_neg) >= q:
            return "Rejected"
        return "Indeterminate"

    raise ValueError(method)


def independent_spec_oracle(d_pos: Sequence[set[int]], q: int) -> str:
    """Direct propositional specification oracle verifying domain-coherent q-quorum."""
    coherent_domains = [d for d in DOMAINS if (d in d_pos[0]) and (d in d_pos[1]) and (d in d_pos[2])]
    return "Affirmative" if len(coherent_domains) >= q else "NonAffirmative"


def run_oracle_and_threshold_sweep() -> Dict[str, object]:
    # 1. Exhaustive 32,768 mask check (5 domains x 3 assertions = 15 bits) vs independent oracle
    masks_checked = 0
    agreements = 0
    for mask in range(1 << 15):
        dom_pos = [[0, 0, 0] for _ in DOMAINS]
        dom_neg = [[0, 0, 0] for _ in DOMAINS]
        for d in DOMAINS:
            for a in ASSERTIONS:
                bit = (mask >> (d * 3 + a)) & 1
                dom_pos[d][a] = bit
                dom_neg[d][a] = 1 - bit
        d_pos, _ = compute_domain_sets(dom_pos, dom_neg)
        res_arqa = arqa_decide(dom_pos, dom_neg, q=3, veto_equivocation=False) == "Affirmative"
        res_spec = independent_spec_oracle(d_pos, q=3) == "Affirmative"
        masks_checked += 1
        if res_arqa == res_spec:
            agreements += 1
    assert agreements == 32768

    # 2. Exact check of Table 2 (modes) + quorum threshold q in {1..5} + equivocation ablation
    # Split assertions: D_A+={0,1,2}, D_B+={0,1,3}, D_C+={0,2,3}
    split_pos = [[1, 1, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1], [0, 0, 0]]
    split_neg = [[1 - x for x in row] for row in split_pos]
    # Two-domain control: D_A+=D_B+=D_C+={0,1}
    twodom_pos = [[1, 1, 1], [1, 1, 1], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
    twodom_neg = [[1 - x for x in row] for row in twodom_pos]
    # Equivocation scenario: domains {0,1,2} report positive (q=3), while domain 0 also emits contradictory C-
    equiv_pos = [[1, 1, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0], [0, 0, 0]]
    equiv_neg = [[1, 0, 0], [0, 0, 0], [0, 0, 0], [1, 1, 1], [1, 1, 1]]
    # Coherent honest 4-of-5 quorum: domains {0,1,2,3} positive, domain 4 negative
    coh4_pos = [[1, 1, 1], [1, 1, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0]]
    coh4_neg = [[1 - x for x in row] for row in coh4_pos]

    sweep_rows: List[Dict[str, object]] = []
    for q in range(1, 6):
        sweep_rows.append(
            {
                "q": q,
                "arqa_split_assert": arqa_decide(split_pos, split_neg, q=q, veto_equivocation=False),
                "perassert_split_assert": baseline_decide(split_pos, split_neg, "PerAssertDomMaj", q=q),
                "arqa_two_domain": arqa_decide(twodom_pos, twodom_neg, q=q, veto_equivocation=False),
                "arqa_equivocation": arqa_decide(equiv_pos, equiv_neg, q=q, veto_equivocation=False),
                "veto_arqa_equivocation": arqa_decide(equiv_pos, equiv_neg, q=q, veto_equivocation=True),
                "arqa_coherent_4of5": arqa_decide(coh4_pos, coh4_neg, q=q, veto_equivocation=False),
            }
        )

    with (RESULTS_DIR / "arqa_threshold_sweep.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sweep_rows[0].keys()))
        w.writeheader()
        w.writerows(sweep_rows)

    return {
        "masks_exhaustively_verified": masks_checked,
        "independent_spec_agreements": agreements,
        "threshold_sweep_rows": sweep_rows,
    }


def _simulate_reporters(
    rng: random.Random,
    true_dom_pos: Sequence[Sequence[int]],
    reporters_per_dom: Sequence[int],
    p_drop: float,
    p_flip: float,
    equiv_domain: int | None = None,
) -> Tuple[List[List[int]], List[List[int]]]:
    dom_pos = [[0, 0, 0] for _ in DOMAINS]
    dom_neg = [[0, 0, 0] for _ in DOMAINS]
    for d in DOMAINS:
        n_rep = reporters_per_dom[d]
        for _ in range(n_rep):
            for a in ASSERTIONS:
                if rng.random() < p_drop:
                    continue
                val = true_dom_pos[d][a]
                if rng.random() < p_flip:
                    val ^= 1
                if val == 1:
                    dom_pos[d][a] += 1
                else:
                    dom_neg[d][a] += 1
        if equiv_domain is not None and d == equiv_domain:
            # Compromised collector injects at least one explicit C+ and C- contradiction on assertion 0
            dom_pos[d][0] = max(1, dom_pos[d][0])
            dom_neg[d][0] = max(1, dom_neg[d][0])
    return dom_pos, dom_neg


def run_stochastic_stress() -> List[Dict[str, object]]:
    seeds = [701, 709, 719, 727, 733]
    n_eps = 2000
    regimes = [
        ("clean_nominal", 0.0, 0.0, 0.0),
        ("dropout_15pct", 0.15, 0.0, 0.0),
        ("dropout_35pct", 0.35, 0.0, 0.0),
        ("flip_5pct_drop_15pct", 0.15, 0.05, 0.0),
        ("equivocation_attack_drop_15pct", 0.15, 0.0, 1.0),
    ]
    methods = ("ARQA", "ARQA_ConflictVeto", "PerAssertDomMaj", "GlobalDomMaj", "SourceMaj", "NaiveQ3")
    t_crit_4df = 2.776445105

    # Balanced topology (3 reporters/domain) vs Fan-out topology (20 in D0, 1 in D1..D4)
    reps_bal = (3, 3, 3, 3, 3)
    reps_fan = (20, 1, 1, 1, 1)

    split_true = [[1, 1, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1], [0, 0, 0]]
    oned_fan_true = [[1, 1, 1], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
    # Equivocation scenario: 3 domains are positive while domain 0 equivocates across admissible reports
    equiv_true = [[1, 1, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0], [0, 0, 0]]
    # Coherent valid 4-of-5 scenario (balanced)
    coh_true = [[1, 1, 1], [1, 1, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0]]

    out_rows: List[Dict[str, object]] = []
    for r_name, p_drop, p_flip, has_equiv in regimes:
        per_seed_split: Dict[str, List[float]] = {m: [] for m in methods}
        per_seed_fan1d: Dict[str, List[float]] = {m: [] for m in methods}
        per_seed_equiv: Dict[str, List[float]] = {m: [] for m in methods}
        per_seed_coh: Dict[str, List[float]] = {m: [] for m in methods}

        for seed in seeds:
            rng = random.Random(seed * 100 + len(r_name))
            counts = {m: {"split": 0, "fan1d": 0, "equiv": 0, "coh": 0} for m in methods}
            for _ in range(n_eps):
                sp_p, sp_n = _simulate_reporters(rng, split_true, reps_bal, p_drop, p_flip)
                f1_p, f1_n = _simulate_reporters(rng, oned_fan_true, reps_fan, p_drop, p_flip)
                eq_p, eq_n = _simulate_reporters(
                    rng, equiv_true, reps_bal, p_drop, p_flip, equiv_domain=(0 if has_equiv > 0 else None)
                )
                co_p, co_n = _simulate_reporters(rng, coh_true, reps_bal, p_drop, p_flip)

                for m in methods:
                    if m in ("ARQA", "ARQA_ConflictVeto"):
                        veto = m == "ARQA_ConflictVeto"
                        d_sp = arqa_decide(sp_p, sp_n, q=3, veto_equivocation=veto)
                        d_f1 = arqa_decide(f1_p, f1_n, q=3, veto_equivocation=veto)
                        d_eq = arqa_decide(eq_p, eq_n, q=3, veto_equivocation=veto)
                        d_co = arqa_decide(co_p, co_n, q=3, veto_equivocation=veto)
                    else:
                        d_sp = baseline_decide(sp_p, sp_n, m, q=3)
                        d_f1 = baseline_decide(f1_p, f1_n, m, q=3)
                        d_eq = baseline_decide(eq_p, eq_n, m, q=3)
                        d_co = baseline_decide(co_p, co_n, m, q=3)

                    if d_sp == "Affirmative":
                        counts[m]["split"] += 1
                    if d_f1 == "Affirmative":
                        counts[m]["fan1d"] += 1
                    if has_equiv > 0 and d_eq == "Affirmative":
                        counts[m]["equiv"] += 1
                    if d_co == "Affirmative":
                        counts[m]["coh"] += 1

            for m in methods:
                per_seed_split[m].append(100.0 * counts[m]["split"] / n_eps)
                per_seed_fan1d[m].append(100.0 * counts[m]["fan1d"] / n_eps)
                per_seed_equiv[m].append(100.0 * counts[m]["equiv"] / n_eps)
                per_seed_coh[m].append(100.0 * counts[m]["coh"] / n_eps)

        for m in methods:
            sp_m = statistics.mean(per_seed_split[m])
            sp_ci = t_crit_4df * statistics.stdev(per_seed_split[m]) / math.sqrt(len(seeds))
            f1_m = statistics.mean(per_seed_fan1d[m])
            eq_m = statistics.mean(per_seed_equiv[m])
            co_m = statistics.mean(per_seed_coh[m])
            co_ci = t_crit_4df * statistics.stdev(per_seed_coh[m]) / math.sqrt(len(seeds))
            out_rows.append(
                {
                    "regime": r_name,
                    "p_drop": p_drop,
                    "p_flip": p_flip,
                    "has_equiv": int(has_equiv),
                    "method": m,
                    "split_false_acc_pct": round(sp_m, 2),
                    "split_fa_ci95_half_pct": round(sp_ci, 2),
                    "fanout_1dom_false_acc_pct": round(f1_m, 2),
                    "byz_equiv_false_acc_pct": round(eq_m, 2),
                    "coherent_true_acc_pct": round(co_m, 2),
                    "coherent_ta_ci95_half_pct": round(co_ci, 2),
                }
            )

    with (RESULTS_DIR / "arqa_stochastic_stress.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    return out_rows


def main() -> None:
    oracle_payload = run_oracle_and_threshold_sweep()
    stress_rows = run_stochastic_stress()
    summary = {
        "masks_exhaustively_verified": oracle_payload["masks_exhaustively_verified"],
        "independent_spec_agreements": oracle_payload["independent_spec_agreements"],
        "stochastic_stress_rows": len(stress_rows),
        "threshold_sweep": oracle_payload["threshold_sweep_rows"],
        "key_regimes": [
            r
            for r in stress_rows
            if r["regime"] in ("clean_nominal", "dropout_35pct", "flip_5pct_drop_15pct", "equivocation_attack_drop_15pct")
        ],
    }
    (RESULTS_DIR / "arqa_oracle_audit.json").write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
