#!/usr/bin/env python3
"""Lightweight isolated trust-domain collector microservice for the ARQA Docker testbed.

Each container represents one independent trust domain d in {0..4} holding an isolated
per-domain HMAC-SHA256 signing key supplied via environment variable DOMAIN_KEY_HEX.
Exposes:
  GET  /health      -> liveness probe returning domain id and hostname
  POST /admin/mode  -> updates local fault/attack scenario parameters for the current round
  GET  /attest      -> emits signed multi-assertion evidence records for the requested round
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List
from urllib.parse import parse_qs, urlparse


DOMAIN_ID = int(os.environ["DOMAIN_ID"])
DOMAIN_KEY = bytes.fromhex(os.environ["DOMAIN_KEY_HEX"])
PORT = int(os.environ["COLLECTOR_PORT"])
ASSERTIONS = ("availability", "backup", "access")

STATE: Dict[str, object] = {
    "verdicts": [1, 1, 1],
    "multiplicity": 3,
    "equivocate": False,
    "clock_skew_s": 0.0,
    "fixed_nonce_prefix": "",
}


def sign_tuple(
    record_id: str,
    domain_id: int,
    assertion_idx: int,
    verdict: int,
    round_id: int,
    ts: float,
) -> str:
    payload = f"{record_id}|{domain_id}|{assertion_idx}|{verdict}|{round_id}|{ts:.3f}".encode("utf-8")
    return hmac.new(DOMAIN_KEY, payload, hashlib.sha256).hexdigest()


class CollectorHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        # Keep container stdout compact and clean
        return

    def _send_json(self, code: int, body: object) -> None:
        raw = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send_json(
                200,
                {
                    "status": "ok",
                    "domain_id": DOMAIN_ID,
                    "hostname": socket.gethostname(),
                },
            )
            return

        if parsed.path == "/attest":
            qs = parse_qs(parsed.query)
            if "round" not in qs:
                self._send_json(400, {"error": "missing round query parameter"})
                return
            round_id = int(qs["round"][0])
            scenario = qs["scenario"][0] if "scenario" in qs else "default"
            now_s = time.time() + float(STATE["clock_skew_s"])
            verdicts = list(STATE["verdicts"])
            mult = int(STATE["multiplicity"])
            equiv = bool(STATE["equivocate"])
            prefix = str(STATE["fixed_nonce_prefix"])

            records: List[Dict[str, object]] = []
            for rep in range(mult):
                for a_idx, a_name in enumerate(ASSERTIONS):
                    v = int(verdicts[a_idx])
                    if prefix:
                        rid = f"{prefix}-d{DOMAIN_ID}-r{rep}-a{a_idx}"
                    else:
                        rid = f"{scenario}-rnd{round_id}-d{DOMAIN_ID}-r{rep}-a{a_idx}"
                    sig = sign_tuple(rid, DOMAIN_ID, a_idx, v, round_id, now_s)
                    records.append(
                        {
                            "record_id": rid,
                            "domain_id": DOMAIN_ID,
                            "assertion_idx": a_idx,
                            "assertion": a_name,
                            "verdict": v,
                            "round_id": round_id,
                            "timestamp_s": round(now_s, 3),
                            "signature_hex": sig,
                        }
                    )
            if equiv:
                # Host-local audit monitor concurrently emits real negative verdict on assertion 0
                for a_idx, a_name in enumerate(ASSERTIONS):
                    rid = f"{scenario}-rnd{round_id}-d{DOMAIN_ID}-hostmon-a{a_idx}"
                    v = 0
                    sig = sign_tuple(rid, DOMAIN_ID, a_idx, v, round_id, now_s)
                    records.append(
                        {
                            "record_id": rid,
                            "domain_id": DOMAIN_ID,
                            "assertion_idx": a_idx,
                            "assertion": a_name,
                            "verdict": v,
                            "round_id": round_id,
                            "timestamp_s": round(now_s, 3),
                            "signature_hex": sig,
                        }
                    )
            self._send_json(
                200,
                {
                    "domain_id": DOMAIN_ID,
                    "hostname": socket.gethostname(),
                    "round_id": round_id,
                    "records": records,
                },
            )
            return

        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/admin/mode":
            self._send_json(404, {"error": "not found"})
            return
        length = int(self.headers["Content-Length"])
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        for key in ("verdicts", "multiplicity", "equivocate", "clock_skew_s", "fixed_nonce_prefix"):
            if key not in payload:
                self._send_json(400, {"error": f"missing key {key}"})
                return
        STATE["verdicts"] = [int(x) for x in payload["verdicts"]]
        STATE["multiplicity"] = int(payload["multiplicity"])
        STATE["equivocate"] = bool(payload["equivocate"])
        STATE["clock_skew_s"] = float(payload["clock_skew_s"])
        STATE["fixed_nonce_prefix"] = str(payload["fixed_nonce_prefix"])
        self._send_json(200, {"updated": True, "domain_id": DOMAIN_ID})


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), CollectorHandler)
    server.serve_forever()


if __name__ == "__main__":
    main()
