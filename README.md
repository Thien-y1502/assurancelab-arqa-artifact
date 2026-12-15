# ARQA: Common-Domain Quorum Coherence for Multi-Assertion Security Evidence

**Public Reproducibility Code, Real-World Telemetry Audits, Live Docker Testbed, and Publication Figure Artifact**

Reproducible artifact for Assertion-Reconciled Quorum Appraisal (ARQA), covering formal multi-assertion quorum benchmarks, seven-host public Loghub security audits, a live five-collector Docker container testbed, and full-width vector publication figures.

## Repository Structure

- `q1_upgrade/` — Full real-world empirical validation and unified publication figure pipeline:
  - `q1_upgrade/code/run_loghub_quorum_audit.py` — Downloads and hashes seven public Loghub host logs (`OpenSSH`, `Linux`, `Apache`, `BGL`, `Windows`, `HDFS`, `Proxifier`; 14,000 chronological events) and evaluates ARQA, Conflict-Veto ARQA, and baseline quorums under clean telemetry, single-host floods, equivocation, 20% host dropout, correlated incidents, and replay/key-spoof gates.
  - `q1_upgrade/code/docker_testbed/` — Self-contained 5-collector Docker Compose testbed (`collector_service.py`, `docker-compose.yml`, `run_docker_quorum_testbed.py`) using `python:3.12-slim` with isolated per-domain HMAC-SHA256 keys, live `docker pause` / `docker unpause` fault injection, HTTP flood/equivocation/clock-skew/replay regimes (240 live rounds, 10,800 verified records), and automatic container/network teardown.
  - `q1_upgrade/results/` — Verified CSV and JSON result tables with SHA-256 provenance digests for Loghub, live Docker runs, and baseline synthetic benchmarks.
  - `q1_upgrade/figures_studio/` — Unified `generate_all_figures.py` script and verified 100% vector PDFs (`fig1.pdf`–`fig7.pdf`).
  - `q1_upgrade/SHA256SUMS.txt` — Cryptographic SHA-256 manifest covering every file under `q1_upgrade/`.
- `experiments/` — Original controlled CPU simulation, non-circular 32,768-state oracle audit, specialization, Sybil, randomized `(n, k, q, f)`, and 720-hour compliance trace scripts and CSV/JSON outputs.
- `figures_studio/` — Earlier standalone figure scripts and visual provenance records.
- `requirements.txt` — Python dependencies required to execute reproducibility and plotting scripts.
- `SHA256SUMS.txt` — Cryptographic integrity manifest for baseline archived files.
- `CITATION.cff` & `.zenodo.json` — Structured citation and archival metadata.

## Quick CPU Start (scikit-learn / NumPy / SciPy — No PyTorch Required)

To verify the exact ARQA common-domain intersection and Conflict-Veto operators, audit all archived 7-host Loghub traces (1,200 rows) and live 5-collector Docker rounds (1,260 rows), and compute `scikit-learn` confusion/F1/ROC-AUC/Brier calibration metrics completely offline on CPU (no PyTorch, Docker Engine, or network downloads required):

```bash
pip install -r requirements_cpu.txt
python run_sklearn_repro.py
```

Verified summary metrics and diagnostic plots are saved to `outputs_cpu/`.

## Reproducing the Real-World Evaluations

```bash
# Pillar 1: 7-Host Public Loghub Security Audit Quorum (14,000 events)
python q1_upgrade/code/run_loghub_quorum_audit.py

# Pillar 2: Live 5-Collector Docker Quorum Testbed (requires Docker Engine)
python q1_upgrade/code/docker_testbed/run_docker_quorum_testbed.py

# Regenerate all 7 publication-grade full-width vector figures (fig1.pdf..fig7.pdf)
python q1_upgrade/figures_studio/generate_all_figures.py
```

## License & Scope

Released under the [MIT License](LICENSE). This repository contains strictly the standalone academic code, benchmark data, container testbed definitions, and figure-generation pipelines required to reproduce the manuscript results.
