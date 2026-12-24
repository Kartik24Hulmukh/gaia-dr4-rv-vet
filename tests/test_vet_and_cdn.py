"""Deterministic regression tests reproducing all Gaia DR4 346/31/24 & 24/24 epoch-RV results."""
from __future__ import annotations

import csv
import json
import math
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from gaia_dr4_rv_vet import (  # noqa: E402
    GM_JUP_M3_S2,
    GM_SUN_M3_S2,
    K1_PREFACTOR_MS,
    M_SUN_OVER_M_JUP,
    __version__,
    fit_free_phase_sinusoid,
    kepler_k1_ms,
    locate_region,
    min_abs_sin_i_3sigma,
    normalize_dr4_source_id,
    roche_e_max,
    vet_orbit,
)
from gaia_dr4_rv_vet.cli import main as cli_main  # noqa: E402

DATA = REPO / "data"


class TestGaiaDR4RVVet(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
        cls.census = json.loads((DATA / "dr4_346_census.json").read_text(encoding="utf-8"))
        cls.epochs = json.loads((DATA / "dr4_24_epochs.json").read_text(encoding="utf-8"))
        cls.rmap = json.loads((DATA / "cdn_region_map.json").read_text(encoding="utf-8"))

    def test_census_exact_counts(self) -> None:
        s = self.summary
        self.assertEqual(s["n_tested_unique"], 346)
        self.assertEqual(s["n_orbital"], 115)
        self.assertEqual(s["n_orbital_alt"], 231)
        self.assertEqual(s["n_flagged_nominal"], 31)
        self.assertEqual(s["n_refuted_3sig"], 24)
        self.assertEqual(s["n_refuted_orbital"], 6)
        self.assertEqual(s["n_refuted_orbital_alt"], 18)
        self.assertEqual(s["n_refuted_ec"], 3)
        self.assertEqual(s["n_refuted_strict"], 5)
        self.assertEqual(s["n_gold"], 0)
        self.assertEqual(s["n_bits_all"], 99)
        self.assertEqual(s["n_bits_refuted"], 5)
        self.assertEqual(s["n_epoch_valid"], 890)
        self.assertEqual(s["n_epoch_total"], 893)
        self.assertEqual(s["n_dr3_flat"], 22)
        self.assertEqual(s["n_dr3_nss"], 0)
        self.assertEqual(s["cdn_regions"], 1788)
        self.assertEqual(s["cdn_shards"], 2160)

    def test_hd9540_epoch_fit_and_refutation(self) -> None:
        sid = "5038817840251308288"
        ep = self.epochs[sid]
        pts = [p for p in ep["pts"] if p[3] == 1]
        self.assertEqual(len(pts), 57)
        fit = fit_free_phase_sinusoid(
            [p[0] for p in pts],
            [p[1] for p in pts],
            [p[2] for p in pts],
            ep["period_d"],
        )
        self.assertAlmostEqual(fit["k_fit_ms"], ep["k_fit_ms"], delta=1.0)
        self.assertAlmostEqual(fit["sig_k_ms"], ep["sig_k_ms"], delta=1.0)
        rej = (ep["k1_3sig_pred_ms"] - fit["k_fit_ms"]) / fit["sig_k_ms"]
        self.assertGreater(rej, 220.0)
        self.assertLess(fit["max_phase_gap"], 0.12)

    def test_all_24_stars_map_to_exact_cdn_regions(self) -> None:
        for sid, ep in self.epochs.items():
            loc = locate_region(sid, self.rmap)
            expected = ep["region"].replace("reg=", "")
            self.assertEqual(loc["region"], expected, f"Mismatch for {sid}")
            self.assertIn(sid, loc["duckdb_sql"])
            self.assertGreaterEqual(loc["shard_count"], 1)

    def test_all_24_reproduced_by_vet_orbit(self) -> None:
        refuted = [r for r in self.census if r["status"] == "refuted_3sig"]
        self.assertEqual(len(refuted), 24)
        for r in refuted:
            res = vet_orbit(
                source_id=r["source_id"],
                period_d=r["period_d"],
                ecc=r["ecc"],
                inc_deg=r["inc_deg"],
                inc_err_deg=r["inc_err_deg"],
                m1_msun=r["m1_msun"],
                m2_lower_msun=r["m2_lo_mjup"] / M_SUN_OVER_M_JUP,
                n_rv=r["n_rv"],
                rv_amp_robust_kms=r["rv_amp_ms"] / 1000.0,
                rv_mean_err_robust_kms=r["rv_err_ms"] / 1000.0,
                rv_chisq_pvalue=r["rv_p"],
                rv_time_duration_d=r["rv_dur_d"],
            )
            self.assertEqual(res.status, "refuted_3sig", r["source_id"])

    def test_face_on_floor_and_kepler_sanity(self) -> None:
        self.assertEqual(min_abs_sin_i_3sigma(10.0, 5.0), 0.0)
        self.assertEqual(min_abs_sin_i_3sigma(170.0, 5.0), 0.0)
        self.assertAlmostEqual(min_abs_sin_i_3sigma(90.0, 5.0), 0.9659258, places=5)
        # 1 M_Jup at 1 yr around 1 M_sun edge-on circular -> exact IAU 2015 value 28.41439414 m/s
        self.assertAlmostEqual(
            kepler_k1_ms(365.25, 1.0, GM_JUP_M3_S2 / GM_SUN_M3_S2, 0.0, 1.0),
            28.41439414,
            places=6,
        )
        self.assertAlmostEqual(K1_PREFACTOR_MS, 28.432474, places=5)
        self.assertAlmostEqual(M_SUN_OVER_M_JUP, 1047.565515, places=5)
        self.assertAlmostEqual(roche_e_max(1.5771152824688834, 0.758, 0.04466, 0.7805, 2.0), 0.7054, delta=0.005)

    def test_cli_smoke(self) -> None:
        self.assertEqual(cli_main(["audit"]), 0)
        self.assertEqual(cli_main(["check", "HD 9540"]), 0)
        self.assertEqual(cli_main(["shard", "5038817840251308288", "--sql"]), 0)

    def test_web_data_in_sync_with_data(self) -> None:
        for name in (
            "summary.json",
            "dr4_346_census.json",
            "dr4_24_epochs.json",
            "dr4_24_cov_stress.json",
            "killed_hypotheses.json",
            "companion_findings.json",
            "cdn_region_map.json",
        ):
            a = json.loads((DATA / name).read_text(encoding="utf-8"))
            b = json.loads((REPO / "web" / "data" / name).read_text(encoding="utf-8"))
            self.assertEqual(a, b, f"web/data/{name} drifted from data/{name}")
        csv_a = (DATA / "dr4_31_flagged.csv").read_text(encoding="utf-8")
        csv_b = (REPO / "web" / "data" / "dr4_31_flagged.csv").read_text(encoding="utf-8")
        self.assertEqual(csv_a, csv_b, "web/data/dr4_31_flagged.csv drifted from data/dr4_31_flagged.csv")

    def test_v011_eccentric_keplerian_and_rv_used_regression(self) -> None:
        s = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(s["n_rv_used_3"], 24)
        self.assertEqual(s["n_fixw_ge_5sig"], 24)
        self.assertEqual(s["n_free_ge_5sig"], 23)
        self.assertGreaterEqual(s["max_ls_dchi2_4x"], 23.0)
        census = {r["source_id"]: r for r in json.loads((DATA / "dr4_346_census.json").read_text(encoding="utf-8"))}
        # HD 31560 is #1 under real DR4 omega and unconstrained free-omega
        self.assertGreater(census["4879850208590379904"]["epoch_rej_sigma_fixw"], census["5038817840251308288"]["epoch_rej_sigma_fixw"])
        # 1630671234001136128 stays refuted at real DR4 omega (72.0 deg) but dips <3s if omega is freed
        self.assertGreater(census["1630671234001136128"]["epoch_rej_sigma_fixw"], 9.0)
        self.assertLess(census["1630671234001136128"]["epoch_rej_sigma_free"], 3.0)
        # No dead skydex github URL remains in dataset
        self.assertNotIn("skydex/findings", json.dumps(census))

    def test_v012_js_bigint_24_ids_and_refit_node(self) -> None:
        ids = sorted(self.epochs.keys())
        self.assertEqual(len(ids), 24)
        app_js = str(REPO / "web" / "app.js")
        hd9540_ep = self.epochs["5038817840251308288"]
        node_code = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.argv[1], "utf8");
const ids = JSON.parse(process.argv[2]);
const ep = JSON.parse(process.argv[3]);
// Load pure helper functions directly from web/app.js without invoking browser init()
const stripped = src.replace(/\ninit\(\);\s*$/, "\n");
const noopEl = () => ({ addEventListener() {}, append() {}, replaceChildren() {}, setAttribute() {}, classList: { toggle() {}, add() {}, remove() {} }, style: {} });
const ctx = {
  console, Math, Number, String, Array, Object, BigInt, JSON, RegExp, Infinity, NaN, URL, Blob, Promise,
  document: { querySelector: noopEl, querySelectorAll: () => [], createElement: noopEl, createElementNS: noopEl, createTextNode: () => ({}) },
  window: { innerWidth: 1280, innerHeight: 800 },
  fetch: () => Promise.reject(new Error("no fetch in unit test")),
  setTimeout, navigator: {},
};
vm.runInNewContext(stripped + "\n;globalThis.__ex = { parseJsonBigIntSafe, keplerK1Ms, fitPhaseAndGammaForK, locateRegion, covSigmaFromDchi2, fmtNum };", ctx);
const { parseJsonBigIntSafe, keplerK1Ms, fitPhaseAndGammaForK, covSigmaFromDchi2, fmtNum } = ctx.__ex;
// Single-step covariance sigma rounding matches Fig 1 & README (no double-rounding of 81.65/23.05)
if (fmtNum(covSigmaFromDchi2(6666.61, 81.65), 1) !== "81.6") { console.error("HD9540_ROUND_FAIL"); process.exit(1); }
if (fmtNum(covSigmaFromDchi2(7047.10, 83.95), 1) !== "83.9") { console.error("HD9540_V014_ROUND_FAIL"); process.exit(1); }
if (fmtNum(covSigmaFromDchi2(531.25, 23.05), 1) !== "23.0") { console.error("HIP4801_ROUND_FAIL"); process.exit(1); }
if (fmtNum(covSigmaFromDchi2(7407.34, 86.07), 1) !== "86.1") { console.error("HD31560_ROUND_FAIL"); process.exit(1); }
if (fmtNum(covSigmaFromDchi2(7435.78, 86.23), 1) !== "86.2") { console.error("HD31560_V014_ROUND_FAIL"); process.exit(1); }
if (fmtNum(covSigmaFromDchi2(-7.82, 0.0), 1) !== "0.0") { console.error("NEG_DCHI2_FAIL"); process.exit(1); }
const rawRows = ids.map((id, i) => `[${id},"Orbital",1.5771152824688834,1.234567890123456e-5,"label ${id} ${i}",-1234567890123456789]`).join(",");
const rawJson = `{"metadata":[{"name":"source_id"}],"data":[${rawRows}]}`;
const naive = JSON.parse(rawJson);
const naiveCorrupt = naive.data.filter((r, i) => String(r[0]) !== ids[i]).length;
const safe = parseJsonBigIntSafe(rawJson);
const safeBad = safe.data.filter((r, i) => r[0] !== ids[i]);
if (safeBad.length !== 0) { console.error("CORRUPTED:", safeBad); process.exit(1); }
// Verify floats, scientific notation, strings, root/negative bigints, and escaped quotes
const rootBig = parseJsonBigIntSafe("5038817840251308288");
const negRootBig = parseJsonBigIntSafe("-5038817840251308288");
const escBig = parseJsonBigIntSafe('{"s":"a\\"b:5038817840251308288","f":0.12345678901234567,"id":5038817840251308288}');
if (rootBig !== "5038817840251308288" || negRootBig !== "-5038817840251308288") { console.error("ROOT_BIGINT_FAIL", rootBig, negRootBig); process.exit(1); }
if (escBig.s !== 'a"b:5038817840251308288' || escBig.f !== 0.12345678901234567 || escBig.id !== "5038817840251308288") { console.error("ESC_FAIL", escBig); process.exit(1); }
if (safe.data[0][2] !== 1.5771152824688834) { console.error("FLOAT_CORRUPT", safe.data[0][2]); process.exit(1); }
if (safe.data[0][3] !== 1.234567890123456e-5) { console.error("SCI_CORRUPT", safe.data[0][3]); process.exit(1); }
if (safe.data[0][4] !== `label ${ids[0]} 0`) { console.error("STR_CORRUPT", safe.data[0][4]); process.exit(1); }
if (safe.data[0][5] !== "-1234567890123456789") { console.error("NEG_CORRUPT", safe.data[0][5]); process.exit(1); }
// Exact IAU 2015 K1 check inside JS
const gmRatio = 1.2668653e17 / 1.3271244e20;
const k1 = keplerK1Ms(365.25, 1.0, gmRatio, 0.0, 1.0);
if (Math.abs(k1 - 28.41439414) > 1e-5) { console.error("JS_K1_MISMATCH", k1); process.exit(1); }
// Nominal-curve refit check (different K yields valid finite phase/gamma)
const fit3s = fitPhaseAndGammaForK(ep.pts, ep.period_d, ep.ecc, ep.arg_periastron_deg, ep.k1_3sig_pred_ms);
const fitNom = fitPhaseAndGammaForK(ep.pts, ep.period_d, ep.ecc, ep.arg_periastron_deg, ep.k1_3sig_pred_ms * 1.45);
if (!Number.isFinite(fitNom.f0) || !Number.isFinite(fitNom.gammaKms)) { console.error("REFIT_NAN"); process.exit(1); }
if (Math.abs(fit3s.gammaKms - fitNom.gammaKms) < 1e-4 && Math.abs(fit3s.f0 - fitNom.f0) < 1e-4) {
  console.error("REFIT_STATIC", fit3s, fitNom); process.exit(1);
}
console.log(JSON.stringify({ naiveCorrupt, safeCorrupt: safeBad.length, k1, fit3s, fitNom }));
"""
        proc = subprocess.run(
            ["node", "-e", node_code, app_js, json.dumps(ids), json.dumps(hd9540_ep)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"Node test failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
        out = json.loads(proc.stdout.strip())
        self.assertEqual(out["safeCorrupt"], 0)
        self.assertGreaterEqual(out["naiveCorrupt"], 20)

    def test_v012_dual_solution_provenance_and_full_precision_period(self) -> None:
        by_id = {r["source_id"]: r for r in self.census}
        r300 = by_id["300151143781106304"]
        self.assertEqual(r300["sol_type"], "Orbital")
        self.assertAlmostEqual(r300["sig"], 5.0265, places=3)
        self.assertAlmostEqual(r300["period_d"], 17.202584392808856, places=10)
        self.assertAlmostEqual(r300["arg_periastron_deg"], 319.3237, delta=0.05)

        r343 = by_id["3436111623648911360"]
        self.assertEqual(r343["sol_type"], "Orbital")
        self.assertAlmostEqual(r343["sig"], 5.7768, places=3)
        self.assertAlmostEqual(r343["period_d"], 17.240640707190387, places=10)

        # Full-precision period_d avoids 0.01144 / 0.00292 cycle phase drift!
        self.assertAlmostEqual(by_id["4879850208590379904"]["period_d"], 1.5771152824688834, places=10)
        self.assertAlmostEqual(by_id["5038817840251308288"]["period_d"], 4.545631570513515, places=10)
        self.assertAlmostEqual(self.epochs["4879850208590379904"]["period_d"], 1.5771152824688834, places=10)
        self.assertAlmostEqual(self.epochs["5038817840251308288"]["period_d"], 4.545631570513515, places=10)
        with (DATA / "dr4_31_flagged.csv").open(encoding="utf-8") as f:
            csv_map = {row["source_id"]: row for row in csv.DictReader(f)}
        self.assertAlmostEqual(float(csv_map["4879850208590379904"]["period_d"]), 1.5771152824688834, places=10)
        self.assertAlmostEqual(float(csv_map["5038817840251308288"]["period_d"]), 4.545631570513515, places=10)

    def test_v012_cov_stress_and_no_legacy_constants_or_hd9540_aat(self) -> None:
        cov = json.loads((DATA / "dr4_24_cov_stress.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cov), 24)
        cmap = {r["source_id"]: r for r in cov}
        self.assertEqual(sum(1 for r in cov if r["min_dchi2_dm3_roche"] < 9.0), 7)
        self.assertEqual(sum(1 for r in cov if r["min_dchi2_dm3_roche"] < 25.0), 13)
        self.assertEqual(sum(1 for r in cov if r["min_dchi2_dm3_roche"] >= 25.0), 11)
        for r in cov:
            self.assertIn("cov_space", r)
            self.assertIn("best_u_std", r)
            self.assertLessEqual(r["best_dm"], 3.005, r["source_id"])
        self.assertLess(cmap["3804464717784239488"]["min_dchi2_dm3_roche"], 0.0)
        self.assertLess(cmap["1454399316541848576"]["min_dchi2_dm3_roche"], 0.0)
        self.assertLess(cmap["1538570814298529664"]["min_dchi2_dm3_roche"], 0.0)
        self.assertLess(cmap["531542648596241792"]["min_dchi2_dm3_roche"], 0.0)
        self.assertLess(cmap["1491634483976350720"]["min_dchi2_dm3_roche"], 9.0)
        self.assertGreater(cmap["4879850208590379904"]["min_dchi2_dm3_roche"], 7000.0)
        self.assertLess(cmap["4879850208590379904"]["min_dchi2_dm3_roche"], 8000.0)
        self.assertGreater(cmap["5038817840251308288"]["min_dchi2_dm3_roche"], 6000.0)
        # Ensure inverted >= lower-bound claims on optimizer upper bounds are gone from active docs/UI
        for rel in ("README.md", "web/index.html", "web/app.js", "paper/rnaas_draft.md", "launch/ESA_NASA_TICKETS.md", "launch/SHOW_HN_LINKEDIN_X.md"):
            txt = (REPO / rel).read_text(encoding="utf-8")
            for bad in ("≥125.0σ", "≥66.5σ", "≥86.1σ", "≥81.6σ", "≥86.2σ", "≥83.9σ", "everywhere inside d_M", "everywhere sampled"):
                self.assertNotIn(bad, txt, f"Found inverted bound wording '{bad}' in {rel}")

        # No stale hardcoded K1 / mass-ratio constants in executable code
        for rel in ("src/gaia_dr4_rv_vet/vet.py", "scripts/build_bundle.py", "web/app.js"):
            code_lines = "\n".join(
                ln for ln in (REPO / rel).read_text(encoding="utf-8").splitlines()
                if not ln.lstrip().startswith(("#", "//"))
            )
            # Strip trailing inline comments
            code_only = re.sub(r"(?:#|//).*$", "", code_lines, flags=re.M)
            for bad_pat in (r"\b28\.4144\b", r"\b28\.4329\b", r"\b1047\.56\b"):
                self.assertIsNone(re.search(bad_pat, code_only), f"Found stale literal /{bad_pat}/ in {rel}")

        # HD 9540 MUST have no AAT external RV corroboration
        hd9540 = next(r for r in self.census if r["source_id"] == "5038817840251308288")
        self.assertEqual(hd9540["external_rv"], "")
        # Ensure Butler+01 / Jenkins+06 / AAT 10.4 only ever appear in explicit removal/erratum context
        for rel in (
            "README.md",
            "scripts/build_bundle.py",
            "web/index.html",
            "paper/rnaas_draft.md",
            "launch/ESA_NASA_TICKETS.md",
            "launch/SHOW_HN_LINKEDIN_X.md",
        ):
            for ln in (REPO / rel).read_text(encoding="utf-8").splitlines():
                if "10.4" in ln and "AAT" in ln:
                    self.assertTrue(
                        any(k in ln.lower() for k in ("removed", "misattributed", "hd 17051")),
                        f"Unsanitized HD 9540 AAT 10.4 line in {rel}: {ln}",
                    )

        # Version sync check
        self.assertEqual(__version__, "0.1.9")
        self.assertEqual(self.summary["version"], "0.1.9")
        self.assertEqual(self.summary["n_rv_total_346"], 13456)
        self.assertEqual(self.summary["n_rv_total_346"], sum(r["n_rv"] for r in self.census))
        pyproject_txt = (REPO / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "0.1.9"', pyproject_txt)
        self.assertIn('license = "MIT"', pyproject_txt)
        self.assertIn('setuptools>=77', pyproject_txt)
        self.assertNotIn("License :: OSI Approved", pyproject_txt)
        self.assertEqual(json.loads((REPO / ".zenodo.json").read_text(encoding="utf-8"))["version"], "0.1.9")
        self.assertIn("version: 0.1.9", (REPO / "CITATION.cff").read_text(encoding="utf-8"))
        html = (REPO / "web" / "index.html").read_text(encoding="utf-8")
        app_js = (REPO / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("./app.js?v=0.1.9", html)
        self.assertIn("./styles.css?v=0.1.9", html)
        self.assertIn("./data/dr4_31_flagged.csv?v=0.1.9", html)
        self.assertIn('const DATA_VERSION = "0.1.9";', app_js)
        for stale in ("?v=0.1.1", "?v=0.1.2", "?v=0.1.3", "?v=0.1.4", "?v=0.1.5", "?v=0.1.6", "?v=0.1.7", "?v=0.1.8"):
            self.assertNotIn(stale, html)
            self.assertNotIn(stale, app_js)

    def test_v012_rnaas_word_limits_and_ls_peak(self) -> None:
        s = self.summary
        self.assertAlmostEqual(s["ls_peak_p_d"], 2.8460513533, places=8)
        self.assertAlmostEqual(s["ls_peak_k_ms"], 161.67, delta=0.05)
        self.assertAlmostEqual(s["max_ls_dchi2_4x"], 23.1852, delta=0.005)
        self.assertAlmostEqual(s["ls_peak_chi2_red_const"], 1.0229, delta=0.002)

        draft = (REPO / "paper" / "rnaas_draft.md").read_text(encoding="utf-8")
        m_abs = re.search(r"## Abstract\s+(.*?)\s+## 1\.", draft, flags=re.S)
        self.assertIsNotNone(m_abs)
        abs_words = len(m_abs.group(1).split())
        self.assertLessEqual(abs_words, 150, f"Abstract too long: {abs_words} words")
        # Full word count from line 1 (Title through References, incl. 16-word Title)
        total_words = len(draft.split())
        self.assertLessEqual(total_words, 1500, f"Total RNAAS Title..Refs too long: {total_words} words")

    def test_v012_js_tap_field_validation(self) -> None:
        # Ensure queryLiveESA validates required fields without silent || defaults (m2 allowed null per DR4 nss_masses)
        js = (REPO / "web" / "app.js").read_text(encoding="utf-8")
        for col in (
            "period",
            "m1",
            "m2_lower",
            "rv_nb_transits",
            "rv_amplitude_robust",
            "rv_mean_of_errors_robust",
            "rv_chisq_pvalue",
            "rv_time_duration",
        ):
            self.assertIn(f'requireFinite("{col}"', js, f"Missing strict validation for {col}")
        self.assertIn('rawM2 === null || rawM2 === undefined || rawM2 === "" ? null : requireFinite("m2"', js)
        self.assertIn("resp.text()", js)
        self.assertIn("parseJsonBigIntSafe(rawText)", js)
        self.assertIn('requireFinite("inclination"', js)
        self.assertIn('requireFinite("inclination_error"', js)
        # Execute real queryLiveESA in Node against null + semantic edge cases
        node_code = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.argv[1], "utf8").replace(/\ninit\(\);\s*$/, "\n");
const noopEl = () => ({ textContent: "", disabled: false, value: "", addEventListener() {}, append() {}, replaceChildren() {}, setAttribute() {}, classList: { toggle() {}, add() {}, remove() {} }, style: {}, dataset: {}, scrollIntoView() {} });
const statusEl = noopEl();
const ctx = {
  console, Math, Number, String, Array, Object, BigInt, JSON, RegExp, Infinity, NaN, URL, Blob, Promise, encodeURIComponent,
  document: { querySelector: (s) => s === "#status-msg" ? statusEl : noopEl(), querySelectorAll: () => [], createElement: noopEl, createElementNS: noopEl, createTextNode: () => ({}) },
  window: { innerWidth: 1280, innerHeight: 800 }, fetch: null, setTimeout, navigator: {},
};
vm.runInNewContext(src + "\n;globalThis.__ex = { queryLiveESA, state };", ctx);
const { queryLiveESA, state } = ctx.__ex;
(async () => {
  const cols = ["source_id","solution_type","period","eccentricity","arg_periastron","inclination","inclination_error","rv_used","significance","combination_method","m1","m2","m2_lower","rv_nb_transits","rv_amplitude_robust","rv_mean_of_errors_robust","rv_chisq_pvalue","rv_time_duration"];
  const base = ["5038817840251308288","OrbitalAlternative",4.545631570513515,0.6615,7.26,96.83,5.60,3,5.01,"ORBITAL_M1",0.908,0.057,0.0445,57,0.7827,0.1668,0.427,1912.0];
  const mk = (arr) => async () => ({ ok: true, status: 200, text: async () => `{"metadata":[${cols.map(c=>`{"name":"${c}"}`).join(",")}],"data":[[${arr.map((v,i)=>i===0?String(v):(typeof v==="string"?`"${v}"`:(v===null?"null":String(v)))).join(",")}]]}` });
  ctx.fetch = mk(base); state.selected = null;
  await queryLiveESA("Gaia DR4 5038817840251308288");
  if (!state.selected || state.selected.source_id !== "5038817840251308288") { console.error("HAPPY_FAIL"); process.exit(1); }
  const bads = [
    ["null_period", (r) => r[2] = null], ["null_m1", (r) => r[10] = null], ["zero_m2", (r) => r[11] = 0], ["neg_m2", (r) => r[11] = -0.01],
    ["null_m2_lo", (r) => r[12] = null], ["null_n_rv", (r) => r[13] = null], ["null_amp", (r) => r[14] = null],
    ["null_err", (r) => r[15] = null], ["null_p", (r) => r[16] = null], ["null_dur", (r) => r[17] = null],
    ["rv_p_gt_1", (r) => r[16] = 1.5], ["n_rv_0", (r) => r[13] = 0], ["n_rv_frac", (r) => r[13] = 12.5],
    ["ecc_gt_1", (r) => r[3] = 1.1], ["ecc_neg", (r) => r[3] = -0.1], ["inc_null", (r) => r[5] = null],
    ["ierr_neg", (r) => r[6] = -1], ["m2lo_gt_m2", (r) => r[12] = 0.2], ["sol_null", (r) => r[1] = null],
    ["sid_null", (r) => r[0] = "null"], ["sid_mismatch", (r) => r[0] = "5038817840251308000"],
  ];
  for (const [name, fn] of bads) {
    const r = [...base]; fn(r); ctx.fetch = mk(r); state.selected = null;
    await queryLiveESA("5038817840251308288");
    if (state.selected !== null) { console.error("GUARD_FAILED:", name); process.exit(1); }
  }
  console.log("TAP_GUARDS_OK=" + bads.length);
})();
"""
        proc = subprocess.run(["node", "-e", node_code, str(REPO / "web" / "app.js")], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, f"Node TAP test failed:\n{proc.stdout}\n{proc.stderr}")
        self.assertIn("TAP_GUARDS_OK=21", proc.stdout)

    def test_v013_post_tag_invariants_and_readme_anchors(self) -> None:
        from decimal import Decimal, ROUND_HALF_UP

        def r1_half_up(val: float) -> str:
            return str(Decimal(str(val)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

        # 1. Zenodo metadata & CITATION.cff version DOI coverage
        zenodo_desc = json.loads((REPO / ".zenodo.json").read_text(encoding="utf-8"))["description"]
        for req in ("7/24", "13/24", "11/24"):
            self.assertIn(req, zenodo_desc)
        self.assertNotIn("3/24 < 3 sigma", zenodo_desc)
        self.assertNotIn("3/24 <3", zenodo_desc)

        cff = (REPO / "CITATION.cff").read_text(encoding="utf-8")
        for doi_suffix in ("25400847", "25400848", "25401483", "25410020", "25411049", "25417057", "25421009", "25447970", "25448856", "25454739"):
            self.assertIn(f"10.5281/zenodo.{doi_suffix}", cff)

        # 2. README anchor-table numbers cannot drift from JSON datasets
        cen = {r["source_id"]: r for r in self.census}
        cov = {r["source_id"]: r for r in json.loads((DATA / "dr4_24_cov_stress.json").read_text(encoding="utf-8"))}
        readme_rows = [ln for ln in (REPO / "README.md").read_text(encoding="utf-8").splitlines() if ln.startswith("| **")]
        self.assertEqual(len(readme_rows), 7)
        for ln in readme_rows:
            cols = [c.strip() for c in ln.strip("|").split("|")]
            m_sid = re.search(r"`(\d{15,20})`", cols[0])
            self.assertIsNotNone(m_sid, f"Missing source_id in README row: {ln}")
            sid = m_sid.group(1)
            r, e, c = cen[sid], self.epochs[sid], cov[sid]
            m_pt = re.search(r"`([\d.]+) / ([\d.]+) / ([\d.]+)σ`", cols[3])
            self.assertIsNotNone(m_pt, f"Missing pt-est triple in README row: {ln}")
            self.assertEqual(m_pt.group(1), r1_half_up(e["rej_sigma_fixw"]), f"fixw drift on {sid}")
            self.assertEqual(m_pt.group(2), r1_half_up(e["rej_sigma_exact_t0w"]), f"exact_t0w drift on {sid}")
            self.assertEqual(m_pt.group(3), r1_half_up(e["rej_sigma_free"]), f"free drift on {sid}")
            m_dc = re.search(r"≤(-?[\d,]+\.?\d*)", cols[4])
            self.assertIsNotNone(m_dc, f"Missing cov dchi2 in README row: {ln}")
            parsed_dc = float(m_dc.group(1).replace(",", ""))
            self.assertAlmostEqual(parsed_dc, c["min_dchi2_dm3_roche"], delta=0.6, msg=f"cov dchi2 drift on {sid}")
            m_p = re.search(r"`([\d.]+)`", cols[2])
            self.assertIsNotNone(m_p)
            self.assertAlmostEqual(float(m_p.group(1)), r["period_d"], delta=0.01, msg=f"period drift on {sid}")

        # 3. Invoke real #lookup-form submit listener with 'Gaia DR4 <source_id>' prefix
        node_code = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.argv[1], "utf8").replace(/\ninit\(\);\s*$/, "\n");
const census = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const epochs = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const covList = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const rmap = JSON.parse(fs.readFileSync(process.argv[5], "utf8"));
const handlers = {};
const inputEl = { value: "Gaia DR4 5038817840251308288" };
const shardInputEl = { value: "" };
const statusEl = { textContent: "", classList: { toggle() {}, add() {}, remove() {} } };
const noopEl = () => ({ textContent: "", value: "", addEventListener() {}, append() {}, replaceChildren() {}, setAttribute() {}, classList: { toggle() {}, add() {}, remove() {} }, style: {}, dataset: {} });
const qmap = {
  "#lookup-form": { addEventListener: (ev, fn) => { if (ev === "submit") handlers.submit = fn; } },
  "#lookup-input": inputEl,
  "#shard-input": shardInputEl,
  "#status-msg": statusEl,
};
const ctx = {
  console, Math, Number, String, Array, Object, BigInt, JSON, RegExp, Infinity, NaN, URL, Blob, Promise,
  document: { querySelector: (s) => qmap[s] || noopEl(), querySelectorAll: () => [], createElement: noopEl, createElementNS: noopEl, createTextNode: () => ({}) },
  window: { innerWidth: 1280, innerHeight: 800 },
  fetch: (url) => {
    let data = {};
    if (url.includes("summary.json")) data = { n_flagged_nominal: 31, n_refuted_3sig: 24, n_tested_unique: 346, n_refuted_orbital_alt: 18, n_orbital_alt: 231, n_refuted_orbital: 6, n_orbital: 115, n_refuted_strict: 5, n_strict: 195, n_refuted_ec: 3, n_ec: 67 };
    else if (url.includes("dr4_346_census.json")) data = census;
    else if (url.includes("dr4_24_epochs.json")) data = epochs;
    else if (url.includes("dr4_24_cov_stress.json")) data = covList;
    else if (url.includes("killed_hypotheses.json")) data = [];
    else if (url.includes("companion_findings.json")) data = [];
    else if (url.includes("cdn_region_map.json")) data = rmap;
    return Promise.resolve({ ok: true, json: async () => data, text: async () => "" });
  },
  setTimeout, navigator: {},
};
vm.runInNewContext(src + "\n;globalThis.__ex = { init, state };", ctx);
(async () => {
  await ctx.__ex.init();
  ctx.__ex.state.selected = null;
  handlers.submit({ preventDefault() {} });
  if (!ctx.__ex.state.selected || ctx.__ex.state.selected.source_id !== "5038817840251308288") {
    console.error("LOOKUP_PREFIX_FAILED", ctx.__ex.state.selected?.source_id, statusEl.textContent);
    process.exit(1);
  }
  console.log("LOOKUP_PREFIX_OK");
})();
"""
        proc = subprocess.run(
            [
                "node", "-e", node_code,
                str(REPO / "web" / "app.js"),
                str(DATA / "dr4_346_census.json"),
                str(DATA / "dr4_24_epochs.json"),
                str(DATA / "dr4_24_cov_stress.json"),
                str(DATA / "cdn_region_map.json"),
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, f"Node lookup check failed:\n{proc.stdout}\n{proc.stderr}")
        self.assertIn("LOOKUP_PREFIX_OK", proc.stdout)

    def test_v014_best_u_std_forward_replay_all_24(self) -> None:
        """Independently replay best_u_std (10 dp) in pure stdlib Python across all 24 stars."""
        cov_list = json.loads((DATA / "dr4_24_cov_stress.json").read_text(encoding="utf-8"))
        inputs = json.loads((REPO / "tests" / "fixtures" / "dr4_24_cov_inputs.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cov_list), 24)
        self.assertEqual(sum(1 for r in cov_list if r["min_dchi2_dm3_roche"] >= 25.0), 11)
        self.assertEqual(sum(1 for r in cov_list if r["min_dchi2_dm3_roche"] < 25.0), 13)
        self.assertEqual(sum(1 for r in cov_list if r["min_dchi2_dm3_roche"] < 9.0), 7)

        au_m = 1.495978707e11
        r_sun_m = 6.957e8
        tp_offset = 2739.375

        def unpack_col_major(corr: list[float], n: int) -> list[list[float]]:
            m = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
            idx = 0
            for j in range(n):
                for i in range(j):
                    m[i][j] = m[j][i] = corr[idx]
                    idx += 1
            return m

        def solve_linear(a_in: list[list[float]], b_in: list[float]) -> list[float]:
            n = len(b_in)
            a = [row[:] + [b_in[i]] for i, row in enumerate(a_in)]
            for col in range(n):
                piv = max(range(col, n), key=lambda r: abs(a[r][col]))
                a[col], a[piv] = a[piv], a[col]
                d = a[col][col]
                for j in range(col, n + 1):
                    a[col][j] /= d
                for r in range(n):
                    if r != col:
                        fac = a[r][col]
                        for j in range(col, n + 1):
                            a[r][j] -= fac * a[col][j]
            return [a[i][n] for i in range(n)]

        def abfg_to_campbell(a: float, b: float, f: float, g: float) -> tuple[float, float, float]:
            u = 0.5 * (a * a + b * b + f * f + g * g)
            v = a * g - b * f
            a0 = math.sqrt(max(u + math.sqrt(max(u * u - v * v, 0.0)), 1e-30))
            cosi = max(-1.0, min(1.0, v / (a0 * a0)))
            inc_deg = math.degrees(math.acos(cosi))
            wpo = math.atan2(b - f, a + g)
            wmo = math.atan2(-(b + f), a - g)
            w = (0.5 * (wpo + wmo)) % (2.0 * math.pi)
            om = (0.5 * (wpo - wmo)) % (2.0 * math.pi)
            if om >= math.pi:
                w = (w + math.pi) % (2.0 * math.pi)
            return a0, inc_deg, math.degrees(w)

        def solve_m2_a_rsun(p_d: float, a0_mas: float, plx_mas: float, m1: float) -> tuple[float, float]:
            if (
                not (math.isfinite(p_d) and math.isfinite(a0_mas) and math.isfinite(plx_mas) and math.isfinite(m1))
                or a0_mas <= 0.0
                or plx_mas <= 0.0
                or p_d <= 0.0
                or m1 <= 0.0
            ):
                return 0.0, 0.0
            p_yr = p_d / 365.25
            a1_au = a0_mas / plx_mas
            mf = (a1_au ** 3) / (p_yr ** 2)
            # f(m2) = m2^3 - mf*(m1 + m2)^2 is <0 at m2=0 and crosses 0 once from below for m2>0.
            lo = 0.0
            hi = max(m1, (mf * m1 * m1) ** (1.0 / 3.0), mf, 1.0)
            while hi ** 3 - mf * (m1 + hi) ** 2 < 0.0:
                hi *= 2.0
                if not math.isfinite(hi):
                    return 0.0, 0.0
            for _ in range(100):
                mid = 0.5 * (lo + hi)
                if mid ** 3 - mf * (m1 + mid) ** 2 < 0.0:
                    lo = mid
                else:
                    hi = mid
                if hi - lo <= 1e-13 * max(hi, 1e-12):
                    break
            m2 = 0.5 * (lo + hi)
            a_au = ((m1 + m2) * p_yr * p_yr) ** (1.0 / 3.0)
            return m2, a_au * au_m / r_sun_m

        # Regression: extreme mass-function point (4452725881486785280 OrbitalAlternative) where Newton overshot
        m2_ext, _ = solve_m2_a_rsun(11.74392, 0.674183, 7.903634, 1.015211)
        self.assertAlmostEqual(m2_ext, 1.602202, places=5)
        self.assertEqual(solve_m2_a_rsun(0.0, 1.0, 1.0, 1.0), (0.0, 0.0))
        self.assertEqual(solve_m2_a_rsun(10.0, float("nan"), 1.0, 1.0), (0.0, 0.0))

        def solve_kepler_scalar(ma: float, e: float) -> float:
            ea = ma
            if e > 0.8:
                ea = min(ma + 0.85 * e, math.pi) if ma < math.pi else max(ma - 0.85 * e, math.pi)
            for _ in range(30):
                step = (ea - e * math.sin(ea) - ma) / (1.0 - e * math.cos(ea))
                ea -= step
                if abs(step) < 1e-12:
                    break
            return ea

        max_dchi2_err = 0.0
        max_dm = 0.0
        min_rp = float("inf")
        substellar_crossers = set()

        for rec in cov_list:
            sid = rec["source_id"]
            self.assertGreaterEqual(rec["best_omega_deg"], 0.0, sid)
            self.assertLess(rec["best_omega_deg"], 360.0, sid)
            o = inputs[sid]
            m1 = float(o["m1"])
            r_star = float(o["r_star_rsun"])
            space = rec["cov_space"]
            u_map = rec["best_u_std"]

            if space == "TI_8D":
                m_corr = unpack_col_major(o["correlations"], 17)
                idx = [2, 5, 6, 7, 8, 9, 10, 11]
                names = ["plx", "A", "B", "F", "G", "e", "P", "tp"]
                mu = [o["parallax"], o["a_thiele_innes"], o["b_thiele_innes"], o["f_thiele_innes"], o["g_thiele_innes"], o["eccentricity"], o["period"], o["t_periastron"]]
                sig = [o["parallax_error"], o["a_thiele_innes_error"], o["b_thiele_innes_error"], o["f_thiele_innes_error"], o["g_thiele_innes_error"], o["eccentricity_error"], o["period_error"], o["t_periastron_error"]]
            elif space == "Campbell_5D_circ_free_phase":
                m_corr = unpack_col_major(o["correlations"], 17)
                idx = [2, 12, 15, 9, 10]
                names = ["plx", "a0", "inc", "e", "P"]
                mu = [o["parallax"], o["semi_major_axis"], o["inclination"], o["eccentricity"], o["period"]]
                sig = [o["parallax_error"], o["semi_major_axis_error"], o["inclination_error"], o["eccentricity_error"], o["period_error"]]
            elif space == "Campbell_5D_circ":
                m_corr = unpack_col_major(o["correlations"], 12)
                idx = [2, 5, 8, 10, 11]
                names = ["plx", "a0", "inc", "P", "tp"]
                mu = [o["parallax"], o["semi_major_axis"], o["inclination"], o["period"], o["t_periastron"]]
                sig = [o["parallax_error"], o["semi_major_axis_error"], o["inclination_error"], o["period_error"], o["t_periastron_error"]]
            else:
                m_corr = unpack_col_major(o["correlations"], 12)
                idx = [2, 5, 6, 8, 9, 10, 11]
                names = ["plx", "a0", "w", "inc", "e", "P", "tp"]
                mu = [o["parallax"], o["semi_major_axis"], o["arg_periastron"], o["inclination"], o["eccentricity"], o["period"], o["t_periastron"]]
                sig = [o["parallax_error"], o["semi_major_axis_error"], o["arg_periastron_error"], o["inclination_error"], o["eccentricity_error"], o["period_error"], o["t_periastron_error"]]

            u_vec = [float(u_map[k]) for k in names]
            r_sub = [[m_corr[i][j] for j in idx] for i in idx]
            sol = solve_linear(r_sub, u_vec)
            dm_val = math.sqrt(sum(uv * sv for uv, sv in zip(u_vec, sol)))
            max_dm = max(max_dm, dm_val)
            self.assertLessEqual(dm_val, 3.0001, f"{sid}: d_M={dm_val}")

            v = [mv + sv * uv for mv, sv, uv in zip(mu, sig, u_vec)]
            if space == "TI_8D":
                plx, a_ti, b_ti, f_ti, g_ti, e, p_d, tp = v
                a0, inc_deg, w_deg = abfg_to_campbell(a_ti, b_ti, f_ti, g_ti)
                free_phase = False
            elif space == "Campbell_5D_circ_free_phase":
                plx, a0, inc_deg, e, p_d = v
                w_deg, tp = 0.0, 0.0
                free_phase = True
            elif space == "Campbell_5D_circ":
                plx, a0, inc_deg, p_d, tp = v
                e, w_deg = 0.0, 0.0
                free_phase = False
            else:
                plx, a0, w_deg, inc_deg, e, p_d, tp = v
                free_phase = False

            m2, a_rs = solve_m2_a_rsun(p_d, a0, plx, m1)
            if m2 >= 0.08:
                substellar_crossers.add(sid)
            rp_rs = a_rs * (1.0 - e) / r_star
            min_rp = min(min_rp, rp_rs)
            self.assertGreaterEqual(rp_rs, 1.9999, f"{sid}: r_p/R_*={rp_rs}")

            k_ms = kepler_k1_ms(p_d, m1, m2, e, math.sin(math.radians(inc_deg)))
            k_kms = k_ms / 1000.0
            s1, s2 = math.sqrt(1.0 + e), math.sqrt(1.0 - e)

            pts = [pt for pt in self.epochs[sid]["pts"] if pt[3] == 1]
            t = [pt[0] for pt in pts]
            y = [pt[1] for pt in pts]
            w_wt = [1.0 / (pt[2] * pt[2]) for pt in pts]
            w_sum = sum(w_wt)
            yc = sum(wi * yi for wi, yi in zip(w_wt, y)) / w_sum
            chi2_0 = sum(wi * (yi - yc) ** 2 for wi, yi in zip(w_wt, y))

            if free_phase:
                t_min = min(t)
                om_list = (0.0,) if e < 1e-4 else (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)
                best_dc = float("inf")
                for g in range(60):
                    f0 = g / 60.0
                    nus = []
                    for ti in t:
                        ma = (2.0 * math.pi * ((ti - t_min) / p_d - f0)) % (2.0 * math.pi)
                        ea = solve_kepler_scalar(ma, e)
                        nus.append(2.0 * math.atan2(s1 * math.sin(0.5 * ea), s2 * math.cos(0.5 * ea)))
                    for om_d in om_list:
                        om = math.radians(om_d)
                        res = [yi - k_kms * (math.cos(nu + om) + e * math.cos(om)) for yi, nu in zip(y, nus)]
                        gam = sum(wi * ri for wi, ri in zip(w_wt, res)) / w_sum
                        dc = sum(wi * (ri - gam) ** 2 for wi, ri in zip(w_wt, res)) - chi2_0
                        if dc < best_dc:
                            best_dc = dc
                dc_replay = best_dc
            else:
                nus = []
                for ti in t:
                    ma = (2.0 * math.pi * (ti - (tp + tp_offset)) / p_d) % (2.0 * math.pi)
                    ea = solve_kepler_scalar(ma, e)
                    nus.append(2.0 * math.atan2(s1 * math.sin(0.5 * ea), s2 * math.cos(0.5 * ea)))
                best_dc = float("inf")
                for tw in (0.0, 180.0):
                    om = math.radians(w_deg + tw)
                    res = [yi - k_kms * (math.cos(nu + om) + e * math.cos(om)) for yi, nu in zip(y, nus)]
                    gam = sum(wi * ri for wi, ri in zip(w_wt, res)) / w_sum
                    dc = sum(wi * (ri - gam) ** 2 for wi, ri in zip(w_wt, res)) - chi2_0
                    if dc < best_dc:
                        best_dc = dc
                dc_replay = best_dc

            err = abs(dc_replay - rec["min_dchi2_dm3_roche"])
            max_dchi2_err = max(max_dchi2_err, err)
            self.assertLess(err, 0.01, f"{sid}: replay={dc_replay:.4f} vs stored={rec['min_dchi2_dm3_roche']:.4f} (err={err:.4f})")

        self.assertIn("679518806105902720", substellar_crossers)
        self.assertIn("4281151936694232192", substellar_crossers)
        self.assertEqual(len(substellar_crossers), 2)
        for rec in cov_list:
            self.assertEqual(rec["e_max_2rstar_nom"], rec["e_max_2rstar"], rec["source_id"])
            self.assertEqual(rec["crosses_substellar_0p08"], rec["source_id"] in substellar_crossers, rec["source_id"])
        self.assertLessEqual(max_dm, 3.0001)
        self.assertGreaterEqual(min_rp, 1.9999)
        self.assertLess(max_dchi2_err, 0.01)

    def test_v014_dr3_rejection_and_dr4_normalization(self) -> None:
        self.assertEqual(normalize_dr4_source_id("Gaia DR4 5038817840251308288"), "5038817840251308288")
        self.assertEqual(normalize_dr4_source_id("  gaia   dr4   04879850208590379904  "), "4879850208590379904")
        for dr4_variant in (
            "GaiaDR4 5038817840251308288",
            "DR4 5038817840251308288",
            "DR4:5038817840251308288",
            "Gaia DR4: 5038817840251308288",
        ):
            self.assertEqual(normalize_dr4_source_id(dr4_variant), "5038817840251308288", dr4_variant)
            self.assertEqual(cli_main(["check", dr4_variant]), 0, dr4_variant)
        for dr3_variant in (
            "Gaia DR3 2421123474787861120",
            "  Gaia\tDR3  2421123474787861120",
            "GaiaDR3 2421123474787861120",
            "Gaia DR3: 2421123474787861120",
            "DR3 2421123474787861120",
            "DR3-2421123474787861120",
            "DR3_2421123474787861120",
            "Gaia-DR3 2421123474787861120",
            "GDR3 2421123474787861120",
            "Gaia DR4 DR3 2421123474787861120",
            "GDR3",
            "Gaia DR3",
        ):
            with self.assertRaisesRegex(ValueError, "dr3_neighbourhood", msg=dr3_variant):
                normalize_dr4_source_id(dr3_variant)
            self.assertEqual(cli_main(["check", dr3_variant]), 2, dr3_variant)
            self.assertEqual(cli_main(["shard", dr3_variant]), 2, dr3_variant)
        with self.assertRaisesRegex(ValueError, "dr3_neighbourhood"):
            locate_region("gaia dr3 2421123474787861120", self.rmap)
        with self.assertRaises(ValueError):
            normalize_dr4_source_id("18446744073709551616")  # uint64 max + 1
        with self.assertRaises(ValueError):
            normalize_dr4_source_id("not-a-number")
        # CLI integration: DR4 succeeds, DR3 fails cleanly with exit code 2
        self.assertEqual(cli_main(["shard", "Gaia DR4 5038817840251308288", "--sql"]), 0)
        self.assertEqual(cli_main(["check", "Gaia DR4 05038817840251308288"]), 0)
        self.assertEqual(cli_main(["epochs", "Gaia DR3 2421123474787861120"]), 2)
        # vet.py si <= 0 guard
        with self.assertRaises(ValueError):
            fit_free_phase_sinusoid([1.0, 2.0, 3.0, 4.0], [0.0, 0.1, 0.0, -0.1], [0.1, 0.0, 0.1, 0.1], 2.0)

        # Node JS DR3 variants + leading-zero lookup + DR4 stripping + arg_periastron_deg live TAP + substellar note
        node_code = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.argv[1], "utf8").replace(/\ninit\(\);\s*$/, "\n");
const rmap = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const census = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const epochs = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const covList = JSON.parse(fs.readFileSync(process.argv[5], "utf8"));
const handlers = {};
const inputEl = { value: "" };
const shardInputEl = { value: "" };
const statusEl = { textContent: "", classList: { toggle() {}, add() {}, remove() {} } };
const extNoteEl = { textContent: "" };
const noopEl = () => ({ textContent: "", disabled: false, value: "", addEventListener() {}, append() {}, replaceChildren() {}, setAttribute() {}, classList: { toggle() {}, add() {}, remove() {} }, style: {}, dataset: {}, scrollIntoView() {} });
const qmap = {
  "#lookup-form": { addEventListener: (ev, fn) => { if (ev === "submit") handlers.submit = fn; } },
  "#lookup-input": inputEl,
  "#shard-input": shardInputEl,
  "#status-msg": statusEl,
  "#ext-note": extNoteEl,
};
const ctx = {
  console, Math, Number, String, Array, Object, BigInt, JSON, RegExp, Infinity, NaN, URL, Blob, Promise, encodeURIComponent,
  document: { querySelector: (s) => qmap[s] || noopEl(), querySelectorAll: () => [], createElement: noopEl, createElementNS: noopEl, createTextNode: () => ({}) },
  window: { innerWidth: 1280, innerHeight: 800 },
  fetch: (url) => Promise.resolve({ ok: true, json: async () => url.includes("summary") ? {} : url.includes("census") ? census : url.includes("epochs") ? epochs : url.includes("cov") ? covList : url.includes("cdn") ? rmap : [] }),
  setTimeout, navigator: {},
};
vm.runInNewContext(src + "\n;globalThis.__ex = { init, normalizeDr4SourceId, locateRegion, queryLiveESA, selectStar, state };", ctx);
const { init, normalizeDr4SourceId, locateRegion, queryLiveESA, selectStar, state } = ctx.__ex;
(async () => {
  await init();
  if (normalizeDr4SourceId("Gaia DR4 05038817840251308288").clean !== "5038817840251308288") process.exit(1);
  for (const v of ["Gaia DR3 2421123474787861120", "GaiaDR3 2421123474787861120", "Gaia DR3: 2421123474787861120", "DR3 2421123474787861120", "Gaia DR3"]) {
    const dr3 = locateRegion(v);
    if (!dr3.error || !dr3.error.includes("dr3_neighbourhood")) { console.error("DR3_LOC_FAIL", v, dr3); process.exit(2); }
    state.selected = null; statusEl.textContent = ""; inputEl.value = v;
    handlers.submit({ preventDefault() {} });
    if (state.selected !== null || !statusEl.textContent.includes("dr3_neighbourhood")) {
      console.error("DR3_LOOKUP_FAIL", v, statusEl.textContent); process.exit(2);
    }
  }
  for (const lz of ["05038817840251308288", "Gaia DR4 05038817840251308288"]) {
    state.selected = null; statusEl.textContent = ""; inputEl.value = lz;
    handlers.submit({ preventDefault() {} });
    if (!state.selected || state.selected.source_id !== "5038817840251308288") {
      console.error("LEADING_ZERO_LOOKUP_FAIL", lz, state.selected?.source_id, statusEl.textContent); process.exit(6);
    }
  }
  const crosser = census.find((r) => r.source_id === "679518806105902720");
  selectStar(crosser);
  if (!extNoteEl.textContent.includes("0.08 M_sun boundary")) { console.error("CROSSER_NOTE_FAIL", extNoteEl.textContent); process.exit(7); }
  const over = normalizeDr4SourceId("18446744073709551616");
  if (!over.error) { console.error("UINT64_FAIL", over); process.exit(3); }
  let fetchCalled = false;
  ctx.fetch = async () => { fetchCalled = true; throw new Error("should not fetch"); };
  state.selected = null;
  await queryLiveESA("Gaia DR3 2421123474787861120");
  if (fetchCalled || state.selected !== null || !statusEl.textContent.includes("dr3_neighbourhood")) {
    console.error("DR3_TAP_FAIL", fetchCalled, statusEl.textContent); process.exit(4);
  }
  const cols = ["source_id","solution_type","period","eccentricity","arg_periastron","inclination","inclination_error","rv_used","significance","m1","m2","m2_lower","rv_nb_transits","rv_amplitude_robust","rv_mean_of_errors_robust","rv_chisq_pvalue","rv_time_duration"];
  const base = ["5038817840251308288","OrbitalAlternative",4.545631570513515,0.6615,7.26,96.83,5.60,3,5.01,0.908,0.057,0.0445,57,0.7827,0.1668,0.427,1912.0];
  ctx.fetch = async () => ({ ok: true, status: 200, text: async () => `{"metadata":[${cols.map(c=>`{"name":"${c}"}`).join(",")}],"data":[[${base.map((v,i)=>i===0?String(v):(typeof v==="string"?`"${v}"`:String(v))).join(",")}]]}` });
  await queryLiveESA("Gaia DR4 5038817840251308288");
  if (!state.selected || state.selected.arg_periastron_deg !== 7.26 || state.selected.external_rv !== "" || !state.selected.source_note) {
    console.error("TAP_ARGPERI_OR_NOTE_FAIL", state.selected); process.exit(5);
  }
  console.log("JS_DR3_DR4_OK");
})();
"""
        proc = subprocess.run(
            [
                "node", "-e", node_code,
                str(REPO / "web" / "app.js"),
                str(DATA / "cdn_region_map.json"),
                str(DATA / "dr4_346_census.json"),
                str(DATA / "dr4_24_epochs.json"),
                str(DATA / "dr4_24_cov_stress.json"),
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, f"Node DR3/DR4 test failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
        self.assertIn("JS_DR3_DR4_OK", proc.stdout)

    def test_v014_metadata_assets_hygiene_and_citations(self) -> None:
        import struct

        # .zenodo.json ORCID + banned phrases
        zen = json.loads((REPO / ".zenodo.json").read_text(encoding="utf-8"))
        self.assertEqual(zen["creators"][0]["orcid"], "0009-0005-8991-2245")
        self.assertIn("890/893", zen["description"])
        self.assertIn("24 flagged stars", zen["description"])
        for banned in ("3/24 < 3 sigma", "3/24 <3", "HIRES/HARPS K ≤ 8.75"):
            self.assertNotIn(banned, zen["description"])

        # Helpdesk URL fixed (no HTTP 404 /helpdesk)
        tickets = (REPO / "launch" / "ESA_NASA_TICKETS.md").read_text(encoding="utf-8")
        self.assertIn("https://www.cosmos.esa.int/web/gaia/gaia-helpdesk", tickets)
        self.assertNotIn("https://www.cosmos.esa.int/web/gaia/helpdesk", tickets)
        self.assertIn("EASD-3472", tickets)
        self.assertIn("GAIASD-1346", tickets)

        # No private ops / password leak in launch copy + Jan 5 date accuracy + X/Threads char limits
        launch = (REPO / "launch" / "SHOW_HN_LINKEDIN_X.md").read_text(encoding="utf-8")
        for secret in ("Sherlock-V2-Pentest", "091670352", "Earthdata password", "Rotate NASA", "Two weeks ago"):
            self.assertNotIn(secret, launch)
        self.assertIn("Tue Jan 5, 2027, 14:30 UTC (8:00 PM IST)", launch)
        sec3 = launch.split("## 3. X / Twitter Thread")[1].split("## 4. Threads")[0]
        tweets = [ln.strip()[4:-1] for ln in sec3.splitlines() if ln.strip().startswith(("1. `", "2. `", "3. `"))]
        self.assertEqual(len(tweets), 3)
        for idx, tw in enumerate(tweets, 1):
            self.assertLessEqual(len(tw), 280, f"Tweet {idx} exceeds 280 chars ({len(tw)}): {tw}")
        sec4 = launch.split("## 4. Threads")[1].split("## 5.")[0]
        threads_body = "\n".join(ln.lstrip("> ").rstrip() for ln in sec4.splitlines() if ln.strip().startswith(">"))
        self.assertTrue(threads_body)
        self.assertLessEqual(len(threads_body), 500, f"Threads post exceeds 500 chars ({len(threads_body)})")

        # OG/Twitter tags + real 1200x630 PNG header (stdlib struct)
        html = (REPO / "web" / "index.html").read_text(encoding="utf-8")
        for tag in (
            'rel="canonical" href="https://gaia-dr4-rv-vet.vercel.app/"',
            'property="og:url" content="https://gaia-dr4-rv-vet.vercel.app/"',
            'property="og:image" content="https://gaia-dr4-rv-vet.vercel.app/og-image.png"',
            'property="og:image:width" content="1200"',
            'property="og:image:height" content="630"',
            'name="twitter:card" content="summary_large_image"',
            'name="twitter:image" content="https://gaia-dr4-rv-vet.vercel.app/og-image.png"',
        ):
            self.assertIn(tag, html, f"Missing meta tag: {tag}")
        png_bytes = (REPO / "web" / "og-image.png").read_bytes()
        self.assertEqual(png_bytes[:8], b"\x89PNG\r\n\x1a\n")
        w, h = struct.unpack(">II", png_bytes[16:24])
        self.assertEqual((w, h), (1200, 630))

        # CSV column epoch_rej_sigma_exact_t0w180
        with (DATA / "dr4_31_flagged.csv").open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            self.assertIn("epoch_rej_sigma_exact_t0w180", reader.fieldnames or [])
            rows = list(reader)
        ref_rows = [r for r in rows if r["status"] == "refuted_3sig"]
        self.assertEqual(len(ref_rows), 24)
        for r in ref_rows:
            self.assertTrue(r["epoch_rej_sigma_exact_t0w180"], r["source_id"])

        # Primary citations in README & RNAAS draft
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        draft = (REPO / "paper" / "rnaas_draft.md").read_text(encoding="utf-8")
        for doc_name, txt in (("README.md", readme), ("paper/rnaas_draft.md", draft)):
            self.assertIn("Ségransan", txt, doc_name)
            self.assertIn("2612.06171", txt, doc_name)
            self.assertIn("Sozzetti", txt, doc_name)
            self.assertIn("2612.15775", txt, doc_name)
            self.assertNotIn("HIRES/HARPS K ≤ 8.75", txt, doc_name)
        self.assertIn("0009-0005-8991-2245", draft)
        self.assertIn("## LLM Disclosure (AAS 9 Sep 2026 Policy)", draft)
        ack_section = draft.split("## Acknowledgments")[1].split("## LLM Disclosure")[0]
        self.assertNotIn("Astra", ack_section)
        # Ensure zero HIRES/HARPS K <= 8.75 leak in launch/data
        for rel in ("launch/SHOW_HN_LINKEDIN_X.md", "launch/ESA_NASA_TICKETS.md", "web/index.html", "data/dr4_346_census.json"):
            self.assertNotIn("HIRES/HARPS K ≤ 8.75", (REPO / rel).read_text(encoding="utf-8"), rel)

    def test_v015_all_1788_regions_python_and_node_plus_pkg_data_and_cli_alias(self) -> None:
        # 1. Exhaustive 1,788-region synthetic source_id test (including all 252 length-7 keys)
        keys = sorted(self.rmap.keys())
        self.assertEqual(len(keys), 1788)
        self.assertEqual(sum(1 for k in keys if len(k) == 7), 252)

        def synth_sid(key: str) -> int:
            bp = int(key[0], 16)
            sid = bp << 59
            for step, ch in enumerate(key[1:], 1):
                sid |= int(ch) << (59 - 2 * step)
            return sid

        pairs = [(k, str(synth_sid(k))) for k in keys]
        for k, sid_s in pairs:
            loc = locate_region(sid_s, self.rmap)
            self.assertEqual(loc["region"], k, f"Python locate_region failed for {k} (sid={sid_s}): got {loc['region']}")
        # Explicit real length-7 example from v0.1.5 bug report
        self.assertEqual(locate_region("4036351166030807040", self.rmap)["region"], "7000020")

        # Run identical 1,788-key + 4036351166030807040 test in Node against web/app.js locateRegion()
        node_code = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.argv[1], "utf8").replace(/\ninit\(\);\s*$/, "\n");
const rmap = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const pairs = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const noopEl = () => ({ textContent: "", value: "", addEventListener() {}, append() {}, replaceChildren() {}, setAttribute() {}, classList: { toggle() {}, add() {}, remove() {} }, style: {}, dataset: {} });
const ctx = {
  console, Math, Number, String, Array, Object, BigInt, JSON, RegExp, Infinity, NaN, URL, Blob, Promise, encodeURIComponent,
  document: { querySelector: noopEl, querySelectorAll: () => [], createElement: noopEl, createElementNS: noopEl, createTextNode: () => ({}) },
  window: { innerWidth: 1280, innerHeight: 800 }, fetch: () => Promise.reject(new Error("no fetch")), setTimeout, navigator: {},
};
vm.runInNewContext(src + "\n;globalThis.__ex = { locateRegion, state };", ctx);
ctx.__ex.state.regionMap = rmap;
const bad = [];
for (const [k, sid] of pairs) {
  const res = ctx.__ex.locateRegion(sid);
  if (res.error || res.region !== k) bad.push([k, sid, res.region || res.error]);
}
const real7 = ctx.__ex.locateRegion("4036351166030807040");
if (bad.length > 0 || real7.region !== "7000020") {
  console.error("NODE_REGION_FAIL", bad.length, bad.slice(0, 5), real7);
  process.exit(1);
}
console.log("NODE_ALL_REGIONS_OK=" + pairs.length);
"""
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(pairs, tf)
            tmp_pairs = Path(tf.name)
        try:
            proc = subprocess.run(
                ["node", "-e", node_code, str(REPO / "web" / "app.js"), str(DATA / "cdn_region_map.json"), str(tmp_pairs)],
                capture_output=True, text=True, check=False,
            )
        finally:
            tmp_pairs.unlink(missing_ok=True)
        self.assertEqual(proc.returncode, 0, f"Node 1788-region test failed:\n{proc.stdout}\n{proc.stderr}")
        self.assertIn("NODE_ALL_REGIONS_OK=1788", proc.stdout)

        # 2. src/gaia_dr4_rv_vet/data/ exact parity with data/ (real files, not symlink/junction)
        pkg_data = REPO / "src" / "gaia_dr4_rv_vet" / "data"
        self.assertTrue(pkg_data.is_dir())
        self.assertFalse(pkg_data.is_symlink())
        src_files = sorted(p.name for p in DATA.iterdir() if p.is_file() and p.suffix in {".json", ".csv"})
        pkg_files = sorted(p.name for p in pkg_data.iterdir() if p.is_file() and p.suffix in {".json", ".csv"})
        self.assertEqual(pkg_files, src_files)
        for name in src_files:
            self.assertEqual((pkg_data / name).read_bytes(), (DATA / name).read_bytes(), f"Mismatch in {name}")

        # 3. CLI exact-alias matching: reject empty, whitespace, and ambiguous/partial prefixes
        import contextlib
        import io
        self.assertEqual(cli_main(["check", ""]), 2)
        self.assertEqual(cli_main(["check", "   "]), 2)
        self.assertEqual(cli_main(["check", "HD 95"]), 2)
        err_buf = io.StringIO()
        with contextlib.redirect_stderr(err_buf):
            rc_ec = cli_main(["check", "Gaia-ASOI-019"])
        self.assertEqual(rc_ec, 2)
        self.assertIn("Gaia-ASOI-01949", err_buf.getvalue())
        self.assertEqual(cli_main(["check", "HD 9540"]), 0)
        self.assertEqual(cli_main(["check", "HD  9540"]), 0)
        self.assertEqual(cli_main(["check", "HIP 7235"]), 0)
        self.assertEqual(cli_main(["check", "TOI-1416"]), 0)
        self.assertEqual(cli_main(["check", "Gaia-ASOI-01949"]), 0)

        # 4. Show HN title <= 80 chars + r/dataengineering human-writing checklist + Zenodo v0.1.4/v0.1.5 DOIs
        launch = (REPO / "launch" / "SHOW_HN_LINKEDIN_X.md").read_text(encoding="utf-8")
        m_hn = re.search(r"^- \*\*Title\*\*: `([^`]+)`", launch, flags=re.M)
        self.assertIsNotNone(m_hn)
        self.assertLessEqual(len(m_hn.group(1)), 80, f"Show HN title too long ({len(m_hn.group(1))}): {m_hn.group(1)}")
        self.assertEqual(len(m_hn.group(1)), 76)
        self.assertIn("Rule 9", launch)
        cff_txt = (REPO / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("10.5281/zenodo.25417057", cff_txt)
        self.assertIn("10.5281/zenodo.25421009", cff_txt)
        self.assertIn("10.5281/zenodo.25421009", (REPO / "web" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("@RichardAtCT", (REPO / "README.md").read_text(encoding="utf-8"))
        self.assertIn("UNCORROBORATED", (REPO / "README.md").read_text(encoding="utf-8"))

    def test_v016_web_correctness_and_doc_invariants(self) -> None:
        # 1. Doc/launch/metadata invariants
        launch = (REPO / "launch" / "SHOW_HN_LINKEDIN_X.md").read_text(encoding="utf-8")
        sec3 = launch.split("## 3. X / Twitter Thread")[1].split("## 4. Threads")[0]
        tweet1_line = next(ln for ln in sec3.splitlines() if ln.strip().startswith("1. `"))
        self.assertIn("346 unique short-period orbits (24 flagged)", tweet1_line)
        self.assertIn("24 flagged stars only", tweet1_line)
        self.assertLessEqual(len(tweet1_line.strip()[4:-1]), 280)

        tickets = (REPO / "launch" / "ESA_NASA_TICKETS.md").read_text(encoding="utf-8")
        self.assertNotIn("(`v0.1.4`)", tickets.splitlines()[0])
        self.assertIn("(`v0.1.9`)", tickets.splitlines()[0])

        cff = (REPO / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("10.5281/zenodo.25421009", cff)
        self.assertIn("10.5281/zenodo.25447970", cff)
        self.assertIn("10.5281/zenodo.25448856", cff)
        self.assertIn("10.5281/zenodo.25454739", cff)
        self.assertIn("What survived in `v0.1.9`:", launch)
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn("4` `CORAVEL` RVs", readme)
        self.assertNotIn("DACE: `0` (prior query)", readme)
        self.assertIn("PIONIER", readme)
        changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("2467805714845323904", changelog)
        self.assertIn("19.848", changelog)
        self.assertIn("clearSelectedStar", changelog)

        html = (REPO / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("10.5281/zenodo.25447970", html)
        self.assertIn("10.5281/zenodo.25448856", html)
        self.assertIn("10.5281/zenodo.25454739", html)
        for kh_rel in ("data/killed_hypotheses.json", "src/gaia_dr4_rv_vet/data/killed_hypotheses.json", "web/data/killed_hypotheses.json"):
            kh_txt = (REPO / kh_rel).read_text(encoding="utf-8")
            self.assertIn("99/115", kh_txt)
            self.assertIn("0/231", kh_txt)
            self.assertNotIn("99/346 (28.6%)", kh_txt)
        self.assertIn("omits browser CORS headers", html)
        m_tw = re.search(r'<meta name="twitter:description" content="([^"]+)">', html)
        self.assertIsNotNone(m_tw)
        self.assertIn("24 flagged stars only", m_tw.group(1))

        # Python solve_kepler convergence at extreme eccentricity (e = 0.99, 0.999)
        from gaia_dr4_rv_vet.vet import solve_kepler
        for ecc in (0.9525, 0.97, 0.99, 0.999):
            for idx in range(1, 500):
                ma = 2.0 * math.pi * idx / 500.0
                ea = solve_kepler(ma, ecc)
                self.assertLess(abs(ea - ecc * math.sin(ea) - ma), 1e-10, f"e={ecc}, M={ma}")

        # 2. Comprehensive Node regression tests for v0.1.6 web/app.js fixes
        node_code = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.argv[1], "utf8").replace(/\ninit\(\);\s*$/, "\n");
const census = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const epochs = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const covList = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const rmap = JSON.parse(fs.readFileSync(process.argv[5], "utf8"));

const handlers = {};
const inputEl = { value: "" };
const shardInputEl = { value: "" };
const statusEl = { textContent: "", classList: { toggle() {}, add() {}, remove() {} } };
const extNoteEl = { textContent: "" };
const plotTitleEl = { textContent: "" };
const plotSubtitleEl = { textContent: "" };
const verdictBadgeEl = { textContent: "", className: "" };
const dlBtnEl = { disabled: false, addEventListener: (ev, fn) => { if (ev === "click") handlers.receipt = fn; } };
const toggleBtnEl = { disabled: false, textContent: "", addEventListener() {} };
const copySqlBtnEl = { disabled: false, addEventListener() {} };
const kvChildren = [];
const kvGridEl = { replaceChildren(...args) { kvChildren.length = 0; kvChildren.push(...args); } };
let capturedBlobText = "";
let lastSvgPolylines = [];

const mkNode = (tag, attrs = {}) => {
  const n = {
    tag, attrs: { ...attrs }, textContent: "", children: [], disabled: false, value: "",
    addEventListener(ev, fn) { if (tag === "form" && ev === "submit") handlers.submit = fn; },
    append(...cs) { this.children.push(...cs); },
    replaceChildren(...cs) { this.children = [...cs]; },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    classList: { toggle() {}, add() {}, remove() {} },
    style: {}, dataset: {}, scrollIntoView() {}, click() {},
  };
  if (tag === "polyline") lastSvgPolylines.push(n);
  return n;
};
const noopEl = () => mkNode("div");
const qmap = {
  "#lookup-form": { addEventListener: (ev, fn) => { if (ev === "submit") handlers.submit = fn; } },
  "#lookup-input": inputEl,
  "#shard-input": shardInputEl,
  "#status-msg": statusEl,
  "#ext-note": extNoteEl,
  "#plot-title": plotTitleEl,
  "#plot-subtitle": plotSubtitleEl,
  "#verdict-badge": verdictBadgeEl,
  "#kv-grid": kvGridEl,
  "#download-receipt-btn": dlBtnEl,
  "#toggle-curve-btn": toggleBtnEl,
  "#copy-sql-btn": copySqlBtnEl,
};
class MockBlob {
  constructor(parts) { capturedBlobText = parts.join(""); }
}
const ctx = {
  console, Math, Number, String, Array, Object, BigInt, JSON, RegExp, Set, Infinity, NaN, Promise, encodeURIComponent,
  URL: { createObjectURL: () => "blob:mock", revokeObjectURL() {} },
  Blob: MockBlob,
  document: {
    querySelector: (s) => qmap[s] || noopEl(),
    querySelectorAll: () => [],
    createElement: (tag) => mkNode(tag),
    createElementNS: (_ns, tag) => mkNode(tag),
    createTextNode: (t) => String(t),
  },
  window: { innerWidth: 1280, innerHeight: 800 },
  fetch: (url) => Promise.resolve({
    ok: true,
    json: async () => url.includes("summary") ? {} : url.includes("census") ? census : url.includes("epochs") ? epochs : url.includes("cov") ? covList : url.includes("cdn") ? rmap : [],
    text: async () => "",
  }),
  setTimeout: () => 0,
  navigator: {},
};
vm.runInNewContext(src + "\n;globalThis.__ex = { init, normalizeDr4SourceId, locateRegion, queryLiveESA, selectStar, renderPhasePlot, solveKepler, state };", ctx);
const { init, normalizeDr4SourceId, locateRegion, queryLiveESA, selectStar, renderPhasePlot, solveKepler, state } = ctx.__ex;

(async () => {
  await init();

  // A. m2 = null replay on real gold_sample star 2701313569081832576 + ORBITAL_M1 dual-mass preference
  const cols = ["source_id","solution_type","period","eccentricity","arg_periastron","inclination","inclination_error","rv_used","significance","combination_method","m1","m2","m2_lower","rv_nb_transits","rv_amplitude_robust","rv_mean_of_errors_robust","rv_chisq_pvalue","rv_time_duration"];
  const rowSb1 = ["2701313569081832576","OrbitalAlternative",805.8573,0.9525,60.96,45.55,7.65,3,99.0,"SB1_M1",0.50,null,0.0500,28,4.303,1.184,0.525,1763.9];
  const rowOrb = ["2701313569081832576","OrbitalAlternative",805.8573,0.9525,60.96,45.55,7.65,3,4.64,"ORBITAL_M1",0.6282,null,0.07407,28,4.303,1.184,0.525,1763.9];
  const mkJson = (rows) => `{"metadata":[${cols.map(c=>`{"name":"${c}"}`).join(",")}],"data":[${rows.map(r=>`[${r.map((v,i)=>i===0?String(v):(typeof v==="string"?`"${v}"`:(v===null?"null":String(v)))).join(",")}]`).join(",")}]}`;
  ctx.fetch = async () => ({ ok: true, status: 200, text: async () => mkJson([rowSb1, rowOrb]) });
  state.selected = null; statusEl.textContent = ""; extNoteEl.textContent = "";
  await queryLiveESA("2701313569081832576");
  if (!state.selected) { console.error("M2_NULL_CRASH", statusEl.textContent); process.exit(1); }
  if (state.selected.m2_mjup !== null) { console.error("M2_MJUP_NOT_NULL", state.selected.m2_mjup); process.exit(2); }
  if (state.selected.m1_msun !== 0.6282 || state.selected.combination_method !== "ORBITAL_M1") {
    console.error("ORBITAL_M1_PREF_FAIL", state.selected.m1_msun, state.selected.combination_method); process.exit(3);
  }
  if (!statusEl.textContent.includes("nss_two_body_orbit_supp")) {
    console.error("SUPP_NOTE_MISSING", statusEl.textContent); process.exit(4);
  }

  // B. Unknown membership emits null (not false) & renders "unknown (not queried live)" in UI + receipt JSON
  for (const k of ["in_ec", "k1_strict", "k1_gold", "bits_49_54_55"]) {
    if (state.selected[k] !== null) { console.error("MEMBERSHIP_NOT_NULL", k, state.selected[k]); process.exit(5); }
  }
  if (!extNoteEl.textContent.includes("unknown (not queried live)")) {
    console.error("UI_UNKNOWN_MISSING", extNoteEl.textContent); process.exit(6);
  }
  const kvText = JSON.stringify(kvChildren);
  if (!kvText.includes("unknown (not queried live)")) {
    console.error("KV_UNKNOWN_MISSING", kvText); process.exit(7);
  }
  capturedBlobText = "";
  handlers.receipt();
  const receipt = JSON.parse(capturedBlobText);
  if (receipt.version !== "0.1.9" || receipt.record.in_ec !== null || receipt.record.k1_strict !== null || receipt.record.k1_gold !== null || receipt.record.bits_49_54_55 !== null || receipt.membership_status !== "unknown (not queried live)") {
    console.error("RECEIPT_UNKNOWN_FAIL", receipt.version, receipt.membership_status, receipt.record.in_ec); process.exit(8);
  }
  if (!JSON.stringify(kvChildren).includes("unconstrained")) {
    console.error("NULL_M2_FORMAT_FAIL", JSON.stringify(kvChildren)); process.exit(20);
  }
  // Verify clearSelectedStar clears state on out-of-slice submit, empty TAP, and failed TAP
  const hd9540 = census.find((r) => r.source_id === "5038817840251308288");
  selectStar(hd9540);
  if (dlBtnEl.disabled || toggleBtnEl.disabled || copySqlBtnEl.disabled) {
    console.error("SELECT_REENABLE_FAIL"); process.exit(21);
  }
  inputEl.value = "2701313569081832576";
  handlers.submit({ preventDefault() {} });
  if (state.selected !== null || !dlBtnEl.disabled || !toggleBtnEl.disabled || !copySqlBtnEl.disabled || verdictBadgeEl.textContent !== "UNLOADED" || plotSubtitleEl.textContent.includes("5038817840251308288")) {
    console.error("OUT_OF_SLICE_CLEAR_FAIL", state.selected, dlBtnEl.disabled, verdictBadgeEl.textContent, plotSubtitleEl.textContent); process.exit(22);
  }
  selectStar(hd9540);
  ctx.fetch = async () => { throw new Error("CORS blocked"); };
  await queryLiveESA("2701313569081832576");
  if (state.selected !== null || !dlBtnEl.disabled || verdictBadgeEl.textContent !== "UNLOADED" || !plotTitleEl.textContent.includes("2701313569081832576")) {
    console.error("TAP_ERR_CLEAR_FAIL", state.selected, dlBtnEl.disabled, plotTitleEl.textContent); process.exit(23);
  }
  selectStar(hd9540);
  ctx.fetch = async () => ({ ok: true, text: async () => JSON.stringify({ metadata: [], data: [] }) });
  await queryLiveESA("2701313569081832576");
  if (state.selected !== null || !dlBtnEl.disabled || verdictBadgeEl.textContent !== "UNLOADED") {
    console.error("TAP_EMPTY_CLEAR_FAIL", state.selected, dlBtnEl.disabled, verdictBadgeEl.textContent); process.exit(24);
  }
  // Verify bundled row is unaffected (boolean membership, DR3 preserved)
  selectStar(hd9540);
  if (typeof hd9540.in_ec !== "boolean" || extNoteEl.textContent.includes("unknown (not queried live)")) {
    console.error("BUNDLED_AFFECTED_FAIL", extNoteEl.textContent); process.exit(9);
  }
  if (hd9540.dr3_rv_p === null || hd9540.dr3_ruwe === null) {
    console.error("DR3_FIELDS_MISSING"); process.exit(10);
  }

  // C. Nullish coalescing in renderPhasePlot: ep missing arg_periastron_deg / ecc falls back to rec
  const fakeSid = "999999999999999999";
  const recFallback = { source_id: fakeSid, period_d: 10.0, ecc: 0.7, arg_periastron_deg: 90.0, two_k1_3sig_ms: 4000, two_k1_nom_ms: 4000, rv_amp_ms: 500 };
  state.useNominalCurve = false;
  state.epochs[fakeSid] = { period_d: 10.0, ecc: 0.7, arg_periastron_deg: 90.0, pts: [] };
  lastSvgPolylines = [];
  renderPhasePlot(recFallback);
  const refPts = lastSvgPolylines[0]?.attrs?.points;
  state.epochs[fakeSid] = { period_d: 10.0, pts: [] }; // missing ecc and arg_periastron_deg
  lastSvgPolylines = [];
  renderPhasePlot(recFallback);
  const fbPts = lastSvgPolylines[0]?.attrs?.points;
  if (!refPts || refPts !== fbPts) {
    console.error("NULLISH_COALESCE_FALLBACK_FAIL"); process.exit(11);
  }
  // Explicit 0 in ep must NOT fall back to rec (nullish ??, not ||)
  state.epochs[fakeSid] = { period_d: 10.0, ecc: 0, arg_periastron_deg: 0, pts: [] };
  lastSvgPolylines = [];
  renderPhasePlot(recFallback);
  const zeroPts = lastSvgPolylines[0]?.attrs?.points;
  if (!zeroPts || zeroPts === refPts) {
    console.error("NULLISH_ZERO_CLOBBERED"); process.exit(12);
  }
  delete state.epochs[fakeSid];

  // C2. solveKepler convergence at e = 0.99 and 0.999 + fixw_gamma_kms: null fallback + boolean m2 rejection
  for (const ecc of [0.9525, 0.97, 0.99, 0.999]) {
    for (let idx = 1; idx < 500; idx++) {
      const ma = (2 * Math.PI * idx) / 500;
      const ea = solveKepler(ma, ecc);
      const res = Math.abs(ea - ecc * Math.sin(ea) - ma);
      if (!(res < 1e-10)) { console.error("JS_KEPLER_DIVERGED", ecc, ma, res); process.exit(19); }
    }
  }
  let lastCircles = [];
  const origCreateElNS = ctx.document.createElementNS;
  ctx.document.createElementNS = (ns, tag) => {
    const n = origCreateElNS(ns, tag);
    if (tag === "circle") lastCircles.push(n);
    return n;
  };
  const epNullGamma = { period_d: 10.0, ecc: 0.0, arg_periastron_deg: 0.0, fixw_gamma_kms: null, gamma_kms: 10.0, pts: [[100.0, 10.0, 0.1, 1]] };
  state.epochs[fakeSid] = epNullGamma;
  renderPhasePlot(recFallback);
  const cyNull = lastCircles[0]?.attrs?.cy;
  lastCircles = [];
  state.epochs[fakeSid] = { ...epNullGamma, fixw_gamma_kms: 10.0 };
  renderPhasePlot(recFallback);
  const cyTen = lastCircles[0]?.attrs?.cy;
  ctx.document.createElementNS = origCreateElNS;
  delete state.epochs[fakeSid];
  if (!cyNull || cyNull !== cyTen) { console.error("GAMMA_NULL_FALLBACK_FAIL", cyNull, cyTen); process.exit(20); }
  const rowBoolM2 = [...rowOrb]; rowBoolM2[11] = true;
  ctx.fetch = async () => ({ ok: true, status: 200, text: async () => mkJson([rowBoolM2]) });
  state.selected = null;
  await queryLiveESA("2701313569081832576");
  if (state.selected !== null) { console.error("BOOL_M2_ACCEPTED"); process.exit(21); }

  // D. DR3 rejection variants & DR4 accepted prefixes
  const dr3Bad = [
    "GDR3 4879850208590379904", "DR3-4879850208590379904", "DR3_4879850208590379904",
    "Gaia-DR3 4879850208590379904", "Gaia DR3 4879850208590379904", "GaiaDR3 4879850208590379904",
    "Gaia DR3: 4879850208590379904", "DR3 4879850208590379904", "DR3", "Gaia DR3",
  ];
  for (const v of dr3Bad) {
    const n = normalizeDr4SourceId(v);
    if (!n.error || !n.error.includes("dr3_neighbourhood")) { console.error("DR3_NORM_FAIL", v, n); process.exit(13); }
    state.selected = null; statusEl.textContent = ""; inputEl.value = v;
    handlers.submit({ preventDefault() {} });
    if (state.selected !== null || !statusEl.textContent.includes("dr3_neighbourhood")) {
      console.error("DR3_SUBMIT_FAIL", v, statusEl.textContent); process.exit(14);
    }
  }
  const dr4Good = [
    "GaiaDR4 5038817840251308288", "DR4 5038817840251308288",
    "DR4:5038817840251308288", "Gaia DR4: 5038817840251308288",
  ];
  for (const v of dr4Good) {
    if (normalizeDr4SourceId(v).clean !== "5038817840251308288") { console.error("DR4_NORM_FAIL", v); process.exit(15); }
    state.selected = null; inputEl.value = v;
    handlers.submit({ preventDefault() {} });
    if (!state.selected || state.selected.source_id !== "5038817840251308288") {
      console.error("DR4_SUBMIT_FAIL", v, state.selected?.source_id, statusEl.textContent); process.exit(16);
    }
  }

  // E. Exact-token #lookup-form alias matching
  for (const badAlias of ["HD 95", "hd", "/", "Gaia-ASOI-019"]) {
    state.selected = null; statusEl.textContent = ""; inputEl.value = badAlias;
    handlers.submit({ preventDefault() {} });
    if (state.selected !== null) {
      console.error("PARTIAL_ALIAS_MATCHED", badAlias, state.selected.source_id); process.exit(17);
    }
  }
  for (const [goodAlias, expectedSid] of [
    ["HD  9540", "5038817840251308288"],
    ["HIP 7235", "5038817840251308288"],
    ["TOI-1416", "1491634483976350720"],
    ["Gaia-ASOI-01949", "1491634483976350720"],
  ]) {
    state.selected = null; inputEl.value = goodAlias;
    handlers.submit({ preventDefault() {} });
    if (!state.selected || state.selected.source_id !== expectedSid) {
      console.error("GOOD_ALIAS_FAIL", goodAlias, state.selected?.source_id); process.exit(18);
    }
  }
  console.log("V016_WEB_REGRESSIONS_OK");
})();
"""
        proc = subprocess.run(
            [
                "node", "-e", node_code,
                str(REPO / "web" / "app.js"),
                str(DATA / "dr4_346_census.json"),
                str(DATA / "dr4_24_epochs.json"),
                str(DATA / "dr4_24_cov_stress.json"),
                str(DATA / "cdn_region_map.json"),
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, f"v0.1.6 Node test failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
        self.assertIn("V016_WEB_REGRESSIONS_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
