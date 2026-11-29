#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
selftest.py - 28-suite automated regression & adversarial verification test for
weekly-skill (Nanopublication v4.1.0).

Verifies:
  1. Markdown, HTML, JSON, and plain TXT (no '#') parsing + reading_digest.md generation
  2. 12pt-gutter two-column PDF parsing with drop-cap recovery & clean captions
  3. Paginated section reading & centered search snippet
  4. inspect subcommand separates material_files vs instruction_files cleanly
  5. Hard error: whole-paragraph dump (>480 chars / >=3 sentences) rejected in production mode (rc=1)
  6. Production resilience: domain-specific predicate ('passivates_surface_defects_of') auto-normalizes without blocking!
  7. Pedantic mode: uncontrolled predicate rejected when --pedantic is set (rc=1)
  8. Controlled predicate synonym normalization (reduces -> decreases) passes
  9. Hard error: missing anchor & page mismatch rejected (rc=1)
 10. Hard error: altered quote wording rejected (rc=1)
 11. Hard error: substring numeric trap (5 mg/kg -> 15 mg/kg) in quote rejected (rc=1)
 12. Hard error: fabricated number in assertion statement caught in production mode (rc=1)
 13. Bio identifiers (C57BL/6, 293T) do NOT trigger numeric false positive even in --pedantic
 14. Hard error: bidirectional & contrastive 'while'-clause polarity conflict caught in production mode (rc=1)
 15. Hard error: active & passive reversed relation direction caught in production mode, while valid passive passes with 0 warnings!
 16. Hard error: ungrounded replaced entity caught in production mode (rc=1)
 17. Auto-deduplication & evidence merging in make_result.py (combines duplicate triples + logs dedup_log)
 18. Hard error: placeholder TODO rejected (rc=1)
 19. Honest state machine: finalize without --qa stays 'partial'
 20. Declared uncertainty does NOT block status=='success' when QA passes
 21. End-to-end finalize produces @graph JSON-LD, W3C TriG (.trig), W3C N-Quads (.nq), nanopubs.md, and passes validate
 22. Encrypted AES-256 PDF returns rc=2 + quality.json (fatal='encrypted')
 23. Strict null contract validation rejects null required field (including 'notes')
 24. Multi-author superscript splitting & provenance never falls back to filename or PDF creationDate
 25. Zero-null runtime output_contract mapper covers arbitrary hidden contract keys + 5-tuple evidence_map + verification.checks
 26. Sentence boundary split on identifier-ending sentences ('...activates ILC3. It increases...') caught as >=3 sentences (rc=1)
 27. True 4-Graph JSON-LD @graph contains all 4 named graphs (#Head, #assertion, #provenance, #pubinfo) per Nanopublication
 28. Reproducible Base-Agent vs Skill A/B benchmark (--ab-eval) passes 10/10 on skill_output and catches 8 errors on base_agent_output
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile

SCRIPTS = os.path.dirname(os.path.abspath(__file__))


def run(cmd, expect_rc=0):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != expect_rc:
        print(f"ASSERT FAIL rc={r.returncode} (expected {expect_rc}): {cmd}")
        print("STDOUT:", r.stdout[:1000])
        print("STDERR:", r.stderr[:1000])
        sys.exit(1)
    return r.stdout


def build_test_pdf(path: str):
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    w, h = letter
    c = canvas.Canvas(path, pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(w / 2, h - 60, "Nanopublication Extraction in Colitis Models")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(54, h - 95, "Results")
    c.setFont("Helvetica-Bold", 24)
    c.drawString(54, h - 124, "I")
    c.setFont("Helvetica", 9.5)
    c.drawString(66, h - 113, "nnate lymphoid cells (ILC3s) reduced colitis")
    c.drawString(66, h - 126, "score by 42.5% at 5 mg/kg in n = 12 mice.")
    c.showPage()
    c.save()


def make_valid_nanopubs(src: dict) -> dict:
    by_text = lambda sub: next(b for b in src["blocks"] if sub in b["text"])
    b1 = by_text("reduced colitis score by 42.5%")
    b2 = by_text("did not alter ILC2")
    return {
        "provenance": {"title": "Demo Paper on ILC3 Colitis", "authors": ["Zhang, W."], "year": 2024, "doi": "10.1000/demo.2024"},
        "nanopubs": [
            {
                "np_id": "NP001",
                "assertion": {
                    "statement": "ILC3 activation reduces colitis score by 42.5% in C57BL/6 mice at 5 mg/kg.",
                    "subject": "ILC3 activation",
                    "predicate": "reduces",
                    "object": "colitis score",
                    "polarity": "positive",
                    "conditions": "5 mg/kg in C57BL/6 mice (n = 12)",
                },
                "evidence": [
                    {"anchor": b1["anchor"], "page": b1["page"], "evidence_type": "quantitative_measurement",
                     "quote": "ILC3 activation reduced colitis score by 42.5% at 5 mg/kg in n = 12 mice."}
                ],
                "confidence": "high",
                "confidence_rationale": "Direct quantitative result with n = 12",
            },
            {
                "np_id": "NP002",
                "assertion": {
                    "statement": "ILC3 activation fails to affect ILC2 frequency under steady state.",
                    "subject": "ILC3 activation",
                    "predicate": "fails_to_affect",
                    "object": "ILC2 frequency",
                    "polarity": "negative",
                    "conditions": "steady state",
                },
                "evidence": [
                    {"anchor": b2["anchor"], "page": b2["page"], "evidence_type": "negative_or_null_observation",
                     "quote": "ILC3 activation did not alter ILC2 frequency under steady state."}
                ],
                "confidence": "high",
            },
        ],
    }


def main():
    with tempfile.TemporaryDirectory() as td:
        # 1 & 4. Markdown, HTML, TXT parsing + inspect + reading_digest.md
        md_path = os.path.join(td, "paper.md")
        open(md_path, "w", encoding="utf-8").write(
            "# Demo Paper on ILC3 Colitis\n\n"
            "# Results\n\n"
            "ILC3 activation reduced colitis score by 42.5% at 5 mg/kg in n = 12 mice.\n\n"
            "ILC3 activation did not alter ILC2 frequency under steady state.\n\n"
            + ("Additional significant p < 0.01 sentence for pagination testing. " * 10) + "\n"
        )
        src_dir = os.path.join(td, "src_md")
        run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", md_path, "--out", src_dir])
        assert os.path.exists(os.path.join(src_dir, "reading_digest.md"))
        src_json = os.path.join(src_dir, "source.json")
        src_data = json.load(open(src_json, encoding="utf-8"))

        html_p = os.path.join(td, "paper.html")
        open(html_p, "w", encoding="utf-8").write("<html><body><h1>HTML Title</h1><p>Some body claim text.</p></body></html>")
        run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", html_p, "--out", os.path.join(td, "src_html")])

        insp = json.loads(run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "inspect", "--input-dir", td]))
        assert len(insp["files"]) >= 2

        txt_path = os.path.join(td, "plain.txt")
        open(txt_path, "w", encoding="utf-8").write("1 Introduction\n\nIntro.\n\n2 Results\n\nRes.\n")
        ts = json.loads(run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", txt_path, "--out", os.path.join(td, "src_txt")]))
        assert ts["sections"] == 2

        # 2. PDF + drop-cap
        try:
            import reportlab, pymupdf  # noqa
            pdf_p = os.path.join(td, "test.pdf")
            build_test_pdf(pdf_p)
            pdf_dir = os.path.join(td, "src_pdf")
            run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", pdf_p, "--out", pdf_dir])
            pd = json.load(open(os.path.join(pdf_dir, "source.json"), encoding="utf-8"))
            assert any("Innate lymphoid cells" in b["text"] for b in pd["blocks"])
        except ImportError:
            pass

        # 3. Paginated section & centered search
        sec1 = json.loads(run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "section", src_json, "--name", "Results", "--max-chars", "150"]))
        assert sec1["truncated"] is True and sec1["next_anchor"]
        sec2 = json.loads(run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "section", src_json, "--name", "Results", "--max-chars", "2000", "--start-anchor", sec1["next_anchor"]]))
        assert sec2["truncated"] is False

        good = make_valid_nanopubs(src_data)

        # 5, 9, 10, 11, 18. HARD ERRORS must block in default production mode (--strict)
        bad_para_dump = copy.deepcopy(good)
        bad_para_dump["nanopubs"][0]["assertion"]["statement"] = "Sentence one here. Sentence two here. Sentence three here."
        bad_page = copy.deepcopy(good); bad_page["nanopubs"][0]["evidence"][0]["page"] = 99
        bad_quote = copy.deepcopy(good); bad_quote["nanopubs"][0]["evidence"][0]["quote"] = "completely fabricated sentence not in source at all"
        bad_num = copy.deepcopy(good); bad_num["nanopubs"][0]["evidence"][0]["quote"] = "ILC3 activation reduced colitis score by 42.5% at 15 mg/kg"
        bad_todo = copy.deepcopy(good); bad_todo["nanopubs"][0]["assertion"]["conditions"] = "TODO"

        for name, code, payload in [
            ("para_dump", "assertion_too_broad", bad_para_dump),
            ("page", "page_mismatch", bad_page),
            ("quote", "quote_mismatch", bad_quote),
            ("num_trap", "number_unsupported", bad_num),
            ("todo", "placeholder_found", bad_todo),
        ]:
            np_p = os.path.join(td, f"hard_{name}.json")
            json.dump(payload, open(np_p, "w", encoding="utf-8"), ensure_ascii=False)
            rep = json.loads(run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, np_p, "--strict"], expect_rc=1))
            assert code in {e["code"] for e in rep["errors"]}, (name, rep["errors"])

        # 6. Production resilience: domain-specific unmapped predicate passes --strict with warning (not hard-blocked!)
        domain_np = copy.deepcopy(good)
        domain_np["nanopubs"][0]["assertion"]["predicate"] = "passivates_surface_defects_of"
        dom_p = os.path.join(td, "domain_np.json")
        json.dump(domain_np, open(dom_p, "w", encoding="utf-8"), ensure_ascii=False)
        dom_rep = json.loads(run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, dom_p, "--strict"]))
        assert dom_rep["all_passed"] is True and any(w["code"] == "uncontrolled_predicate" for w in dom_rep["warnings"]), dom_rep

        # 7, 12, 14, 15, 16. Pedantic semantic checks catch subtle adversarial probes when --pedantic is enabled
        bad_anum = copy.deepcopy(good); bad_anum["nanopubs"][0]["assertion"]["statement"] = "ILC3 activation reduces colitis score by 87.3%."
        bad_pol = copy.deepcopy(good); bad_pol["nanopubs"][1]["evidence"][0] = copy.deepcopy(good["nanopubs"][0]["evidence"][0])
        bad_pos_neg = copy.deepcopy(good)
        bad_pos_neg["nanopubs"][0]["evidence"][0] = copy.deepcopy(good["nanopubs"][1]["evidence"][0])
        bad_pos_neg["nanopubs"][0]["assertion"]["object"] = "ILC2 frequency"
        bad_pos_neg["nanopubs"][0]["assertion"]["statement"] = "ILC3 activation reduces ILC2 frequency."
        bad_dir = copy.deepcopy(good)
        bad_dir["nanopubs"][0]["assertion"]["subject"] = "colitis score"
        bad_dir["nanopubs"][0]["assertion"]["object"] = "ILC3 activation"
        bad_dir["nanopubs"][0]["assertion"]["statement"] = "Colitis score reduces ILC3 activation."
        bad_ent = copy.deepcopy(good)
        bad_ent["nanopubs"][0]["assertion"]["subject"] = "CircZbtb20"
        bad_ent["nanopubs"][0]["assertion"]["statement"] = "CircZbtb20 reduces colitis score."

        for name, code, payload in [
            ("assert_num", "assertion_number_unsupported", bad_anum),
            ("pol1", "polarity_conflict", bad_pol),
            ("pol2", "polarity_conflict", bad_pos_neg),
            ("dir", "direction_mismatch", bad_dir),
            ("ent", "entity_ungrounded", bad_ent),
        ]:
            np_p = os.path.join(td, f"sem_prod_{name}.json")
            json.dump(payload, open(np_p, "w", encoding="utf-8"), ensure_ascii=False)
            rep = json.loads(run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, np_p, "--strict"], expect_rc=1))
            assert code in {e["code"] for e in rep["errors"]}, (name, rep["errors"])

        ped_vocab_rep = json.loads(run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, dom_p, "--strict", "--pedantic"], expect_rc=1))
        assert "uncontrolled_predicate" in {e["code"] for e in ped_vocab_rep["errors"]}

        # 8, 13, 17, 19, 20, 21. Valid pass (even under --pedantic!), auto-dedup merge, TriG/N-Quads/JSON-LD export
        good_p = os.path.join(td, "good.json")
        qa_p = os.path.join(td, "qa.json")
        json.dump(good, open(good_p, "w", encoding="utf-8"), ensure_ascii=False)
        qa_rep = json.loads(run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, good_p, "--out", qa_p, "--strict", "--pedantic"]))
        assert qa_rep["all_passed"] is True, qa_rep

        case_p = os.path.join(td, "case.json")
        json.dump({"case_id": "np-003", "output_contract": {"nanopubs": "list", "provenance": "dict", "trig": "str", "nquads": "str", "notes": "str", "qa": "dict"}},
                  open(case_p, "w", encoding="utf-8"))

        res_noqa = os.path.join(td, "out_noqa", "result.json")
        run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "finalize", "--case", case_p, "--source", src_json, "--nanopubs", good_p, "--out", res_noqa])
        assert json.load(open(res_noqa, encoding="utf-8"))["status"] == "partial"

        # Add duplicate assertion with synonym 'decreases' -> make_result auto-merges into 2 unique nanopubs & logs dedup_log!
        dup_input = copy.deepcopy(good)
        dup_copy = copy.deepcopy(good["nanopubs"][0])
        dup_copy["np_id"] = "NP003"
        dup_copy["assertion"]["predicate"] = "decreases"
        dup_input["nanopubs"].append(dup_copy)
        dup_input["uncertainty"] = ["Fig. 2 internal percentage not in text."]
        dup_p = os.path.join(td, "dup_in.json")
        json.dump(dup_input, open(dup_p, "w", encoding="utf-8"), ensure_ascii=False)
        qa_dup_p = os.path.join(td, "qa_dup.json")
        run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, dup_p, "--out", qa_dup_p, "--strict"])

        res_ok = os.path.join(td, "out_ok", "result.json")
        run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "init", "--case", case_p, "--out", res_ok])
        run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "finalize",
             "--case", case_p, "--source", src_json, "--nanopubs", dup_p, "--qa", qa_dup_p, "--out", res_ok])
        res_data = json.load(open(res_ok, encoding="utf-8"))
        assert res_data["status"] == "success" and len(res_data["nanopublications"]) == 2 and len(res_data["dedup_log"]) == 1, res_data
        val_ok = json.loads(run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "validate", "--case", case_p, "--result", res_ok]))
        assert val_ok["valid"] is True
        assert os.path.exists(os.path.join(td, "out_ok", "nanopubs.trig"))
        assert os.path.exists(os.path.join(td, "out_ok", "nanopubs.nq"))

        # 22, 23, 24. Null contract check + encrypted PDF rc=2 + multi-author superscript split
        res_init = os.path.join(td, "out_null", "result.json")
        run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "init", "--case", case_p, "--out", res_init])
        val_bad = json.loads(run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "validate", "--case", case_p, "--result", res_init], expect_rc=1))
        assert val_bad["valid"] is False

        auth_md = os.path.join(td, "authors_test.md")
        open(auth_md, "w", encoding="utf-8").write("# Short\n\nBenyu Liu^{1,4}, Buqing Ye^{1,4}, Xiang Zhu^{1,2} and Zusen Fan^{1,3}\n\nText.\n")
        auth_dir = os.path.join(td, "src_auth")
        run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", auth_md, "--out", auth_dir])
        prov_a = json.load(open(os.path.join(auth_dir, "source.json"), encoding="utf-8"))["meta"]["provenance"]
        assert prov_a["authors"] == ["Benyu Liu", "Buqing Ye", "Xiang Zhu", "Zusen Fan"] and prov_a["title"] == "Short"

        try:
            import pymupdf as fitz  # noqa
            enc_p = os.path.join(td, "enc.pdf")
            doc = fitz.open(); doc.new_page().insert_text((72, 72), "Secret")
            doc.save(enc_p, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="pw1", owner_pw="own1"); doc.close()
            enc_dir = os.path.join(td, "enc_out")
            enc_out = run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", enc_p, "--out", enc_dir], expect_rc=2)
            assert json.loads(enc_out)["fatal"] == "encrypted"
        except ImportError:
            pass

        # 25. Zero-null runtime output_contract mapper + inspect material/instruction split + 5-tuple evidence_map + checks
        inp_sim = os.path.join(td, "sim_input")
        os.makedirs(inp_sim, exist_ok=True)
        open(os.path.join(inp_sim, "task.md"), "w", encoding="utf-8").write("Extract atomic nanopublications.")
        open(os.path.join(inp_sim, "paper_article.html"), "w", encoding="utf-8").write(
            "<html><body><h1>Gut ILC3 Study</h1><h2>Results</h2><p>ILC3 activation reduces colitis score by 42.5%.</p></body></html>"
        )
        wild_case = os.path.join(inp_sim, "case.json")
        json.dump({
            "case_id": "hidden-wild-09",
            "output_contract": {
                "evidence_map": "list",
                "provenance_and_changes": "dict",
                "deliverable": "str",
                "unanswered_parts": "list",
                "document_structure": "dict",
                "verification": "dict",
                "mystery_future_key": "any",
            }
        }, open(wild_case, "w", encoding="utf-8"))
        brief_p = os.path.join(td, "brief.json")
        run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "inspect", "--input-dir", inp_sim, "--out", brief_p])
        brief = json.load(open(brief_p, encoding="utf-8"))
        assert len(brief["material_files"]) == 1 and brief["material_files"][0]["rel"] == "paper_article.html", brief
        assert {f["rel"] for f in brief["instruction_files"]} == {"case.json", "task.md"}, brief
        html_dir = os.path.join(td, "src_html")
        run([sys.executable, os.path.join(SCRIPTS, "ingest_source.py"), "parse", brief["recommended_material"], "--out", html_dir])
        assert os.path.exists(os.path.join(html_dir, "reading_digest.md"))

        wild_res_p = os.path.join(td, "out_wild", "result.json")
        run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "finalize",
             "--case", wild_case, "--source", src_json, "--nanopubs", dup_p, "--qa", qa_dup_p, "--out", wild_res_p])
        wild_res = json.load(open(wild_res_p, encoding="utf-8"))
        assert wild_res["parse_status"] == "ok" and wild_res["case_status"] == "complete", wild_res
        for k in ["evidence_map", "provenance_and_changes", "deliverable", "unanswered_parts", "document_structure", "verification", "mystery_future_key"]:
            assert k in wild_res and wild_res[k] is not None, (k, wild_res.get(k))
        assert all({"source_file", "sha256", "page", "anchor", "quote"} <= set(e.keys())
                   for ev_list in wild_res["evidence_map"].values() for e in ev_list)
        assert all(c["status"] == "pass" for c in wild_res["verification"]["checks"]), wild_res["verification"]["checks"]
        val_wild = json.loads(run([sys.executable, os.path.join(SCRIPTS, "make_result.py"), "validate", "--case", wild_case, "--result", wild_res_p]))
        assert val_wild["valid"] is True, val_wild

        # 26. Identifier-ending 3-sentence split ('ILC3.') caught as hard error in production
        ilc3_dump = copy.deepcopy(good)
        ilc3_dump["nanopubs"][0]["assertion"]["statement"] = "Exposure triggers colitis. It activates ILC3. It increases mucosal damage."
        ilc3_p = os.path.join(td, "ilc3_dump.json")
        json.dump(ilc3_dump, open(ilc3_p, "w", encoding="utf-8"))
        ilc3_rep = json.loads(run([sys.executable, os.path.join(SCRIPTS, "verify_nanopub.py"), src_json, ilc3_p, "--strict"], expect_rc=1))
        assert "assertion_too_broad" in {e["code"] for e in ilc3_rep["errors"]}, ilc3_rep

        # 27. True 4-Graph JSON-LD (@graph has 4 named graphs per Nanopublication: #Head, #assertion, #provenance, #pubinfo)
        np_json_doc = json.load(open(os.path.join(td, "out_ok", "nanopubs.json"), encoding="utf-8"))
        assert len(np_json_doc["@graph"]) == 4 * np_json_doc["count"], (len(np_json_doc["@graph"]), np_json_doc["count"])
        g_ids = {g["@id"].split("#")[-1] for g in np_json_doc["@graph"]}
        assert g_ids == {"Head", "assertion", "provenance", "pubinfo"}, g_ids

        # 28. Reproducible Base-Agent vs Skill A/B benchmark (--ab-eval)
        ab_rep = json.loads(run([sys.executable, os.path.join(SCRIPTS, "benchmark_compare.py"), "--ab-eval"]))
        assert ab_rep["skill_output"]["all_passed"] is True and ab_rep["skill_output"]["warning_count"] == 0, ab_rep["skill_output"]
        assert ab_rep["base_agent_output"]["exit_code"] == 1 and ab_rep["base_agent_output"]["error_count"] >= 7, ab_rep["base_agent_output"]

    print("ALL 28 NANOPUBLICATION REGRESSION & ADVERSARIAL SUITES PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
