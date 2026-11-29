#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
benchmark_compare.py - deterministic parsing, provenance extraction, noise-filtering,
pagination-ablation, and reproducible Base-Agent vs Skill A/B evaluation benchmark.

Usage:
    python3 benchmark_compare.py --ab-eval
    python3 benchmark_compare.py INPUT_FILE [INPUT_FILE ...] [--runs 3] [--baseline]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
DEFAULT_AB = os.path.join(os.path.dirname(SCRIPTS), "examples", "ab_eval_cases.json")


def raw_pdf_baseline(path: str) -> dict:
    try:
        import pymupdf as fitz
    except Exception:
        return {}
    doc = fitz.open(path)
    raw_blocks = short_noise = 0
    for page in doc:
        for b in page.get_text("blocks"):
            if b[6] != 0:
                continue
            t = re.sub(r"\s+", " ", (b[4] or "")).strip()
            if not t:
                continue
            raw_blocks += 1
            if len(t) < 20 and not re.search(r"[\.\?!。？！]$", t):
                short_noise += 1
    doc.close()
    return {"raw_fitz_blocks": raw_blocks, "raw_short_noise_blocks_lt20": short_noise}


def paginated_coverage(src_json: str, section_name: str, max_chars: int = 6000) -> dict:
    r1 = json.loads(subprocess.check_output(
        [sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "section", src_json,
         "--name", section_name, "--max-chars", str(max_chars)], text=True))
    total_chars = r1.get("total_chars", 0)
    if total_chars == 0:
        return {}
    single_cov = round(r1.get("returned_chars", 0) / total_chars, 4)
    seen_chars, pages, cur = r1.get("returned_chars", 0), 1, r1
    while cur.get("truncated") and cur.get("next_anchor") and pages < 30:
        cur = json.loads(subprocess.check_output(
            [sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "section", src_json,
             "--name", section_name, "--max-chars", str(max_chars), "--start-anchor", cur["next_anchor"]], text=True))
        seen_chars += cur.get("returned_chars", 0)
        pages += 1
    return {
        "section": section_name, "total_chars": total_chars,
        "single_call_coverage_6k": single_cov,
        "paginated_coverage_6k": round(seen_chars / total_chars, 4),
        "paginated_rounds": pages,
    }


def run_ab_eval(ab_path: str = DEFAULT_AB) -> dict:
    fixture = json.load(open(ab_path, encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        md_p = os.path.join(td, "excerpt.md")
        open(md_p, "w", encoding="utf-8").write(fixture["source_markdown"])
        src_dir = os.path.join(td, "src")
        subprocess.check_call([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", md_p, "--out", src_dir],
                              stdout=subprocess.DEVNULL)
        src_json = os.path.join(src_dir, "source.json")
        results = {}
        for arm in ("base_agent_output", "skill_output"):
            arm_p = os.path.join(td, f"{arm}.json")
            json.dump(fixture[arm], open(arm_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, arm_p, "--strict", "--pedantic"],
                               capture_output=True, text=True)
            rep = json.loads(p.stdout)
            results[arm] = {
                "exit_code": p.returncode,
                "all_passed": rep["all_passed"],
                "error_count": rep["error_count"],
                "warning_count": rep["warning_count"],
                "error_codes": [e["code"] for e in rep["errors"]],
                "metrics": rep["metrics"],
            }
        return {"ab_fixture": os.path.basename(ab_path), **results}


def run_one(path: str, runs: int = 1, baseline: bool = False) -> dict:
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]
    times = []
    with tempfile.TemporaryDirectory() as td:
        for _ in range(max(1, runs)):
            t0 = time.time()
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", path, "--out", td],
                               capture_output=True, text=True)
            dt = round(time.time() - t0, 3)
            if r.returncode != 0:
                return {"file": os.path.basename(path), "sha256_8": sha, "rc": r.returncode}
            times.append(dt)
        src_path = os.path.join(td, "source.json")
        d = json.load(open(src_path, encoding="utf-8"))
        blocks = d["blocks"]
        paras = [b for b in blocks if b["type"] == "paragraph"]
        out = {
            "file": os.path.basename(path), "sha256_8": sha, "pages": d["meta"]["pages"],
            "parse_s_median": round(statistics.median(times), 3), "parse_s_range": [min(times), max(times)],
            "sections": len(d["sections"]),
            "provenance": d["meta"]["provenance"],
            "figure_labels_filtered": sum(1 for b in blocks if b["type"] == "figure_label"),
            "paragraphs": len(paras),
            "paragraphs_lt20_no_punct": sum(1 for b in paras if len(b["text"]) < 20 and not re.search(r"[\.\?!。？！]$", b["text"])),
            "warnings": [w["code"] for w in d["quality"]["warnings"]],
        }
        if baseline and path.lower().endswith(".pdf"):
            out["baseline"] = raw_pdf_baseline(path)
            cov = paginated_coverage(src_path, "Results", 6000)
            if cov:
                out["results_pagination_ablation"] = cov
        return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--ab-eval", action="store_true", help="run reproducible Base-Agent vs Skill A/B benchmark")
    a = ap.parse_args(argv)
    if a.ab_eval:
        print(json.dumps(run_ab_eval(), ensure_ascii=False, indent=2))
        return 0
    if not a.files:
        ap.error("provide INPUT_FILE(s) or pass --ab-eval")
    print(json.dumps([run_one(p, runs=a.runs, baseline=a.baseline) for p in a.files], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
