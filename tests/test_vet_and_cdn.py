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
if (fmtNum(covSigmaFromDchi2(531.25, 23.05), 1) !== "23.0") { console.error("HIP4801_ROUND_FAIL"); process.exit(1); }
if (fmtNum(covSigmaFromDchi2(7407.34, 86.07), 1) !== "86.1") { console.error("HD31560_ROUND_FAIL"); process.exit(1); }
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
            for bad in ("≥125.0σ", "≥66.5σ", "≥86.1σ", "≥81.6σ", "everywhere inside d_M", "everywhere sampled"):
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
        self.assertEqual(__version__, "0.1.3")
        self.assertEqual(self.summary["version"], "0.1.3")
        self.assertIn('version = "0.1.3"', (REPO / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((REPO / ".zenodo.json").read_text(encoding="utf-8"))["version"], "0.1.3")
        self.assertIn("version: 0.1.3", (REPO / "CITATION.cff").read_text(encoding="utf-8"))
        html = (REPO / "web" / "index.html").read_text(encoding="utf-8")
        app_js = (REPO / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("./app.js?v=0.1.3", html)
        self.assertIn("./styles.css?v=0.1.3", html)
        self.assertIn("./data/dr4_31_flagged.csv?v=0.1.3", html)
        self.assertIn('const DATA_VERSION = "0.1.3";', app_js)
        for stale in ("?v=0.1.1", "?v=0.1.2"):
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
        # Body words (Abstract through References, excluding markdown meta header)
        body = draft[draft.index("## Abstract"):]
        body_words = len(body.split())
        self.assertLessEqual(body_words, 1500, f"Total RNAAS body too long: {body_words} words")

    def test_v012_js_tap_field_validation(self) -> None:
        # Ensure queryLiveESA validates all 9 required fields without silent || defaults
        js = (REPO / "web" / "app.js").read_text(encoding="utf-8")
        for col in (
            "period",
            "m1",
            "m2",
            "m2_lower",
            "rv_nb_transits",
            "rv_amplitude_robust",
            "rv_mean_of_errors_robust",
            "rv_chisq_pvalue",
            "rv_time_duration",
        ):
            self.assertIn(f'requireFinite("{col}"', js, f"Missing strict validation for {col}")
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
  const cols = ["source_id","solution_type","period","eccentricity","arg_periastron","inclination","inclination_error","rv_used","significance","m1","m2","m2_lower","rv_nb_transits","rv_amplitude_robust","rv_mean_of_errors_robust","rv_chisq_pvalue","rv_time_duration"];
  const base = ["5038817840251308288","OrbitalAlternative",4.545631570513515,0.6615,7.26,96.83,5.60,3,5.01,0.908,0.057,0.0445,57,0.7827,0.1668,0.427,1912.0];
  const mk = (arr) => async () => ({ ok: true, status: 200, text: async () => `{"metadata":[${cols.map(c=>`{"name":"${c}"}`).join(",")}],"data":[[${arr.map((v,i)=>i===0?String(v):(typeof v==="string"?`"${v}"`:(v===null?"null":String(v)))).join(",")}]]}` });
  ctx.fetch = mk(base); state.selected = null;
  await queryLiveESA("Gaia DR4 5038817840251308288");
  if (!state.selected || state.selected.source_id !== "5038817840251308288") { console.error("HAPPY_FAIL"); process.exit(1); }
  const bads = [
    ["null_period", (r) => r[2] = null], ["null_m1", (r) => r[9] = null], ["null_m2", (r) => r[10] = null],
    ["null_m2_lo", (r) => r[11] = null], ["null_n_rv", (r) => r[12] = null], ["null_amp", (r) => r[13] = null],
    ["null_err", (r) => r[14] = null], ["null_p", (r) => r[15] = null], ["null_dur", (r) => r[16] = null],
    ["rv_p_gt_1", (r) => r[15] = 1.5], ["n_rv_0", (r) => r[12] = 0], ["n_rv_frac", (r) => r[12] = 12.5],
    ["ecc_gt_1", (r) => r[3] = 1.1], ["ecc_neg", (r) => r[3] = -0.1], ["inc_null", (r) => r[5] = null],
    ["ierr_neg", (r) => r[6] = -1], ["m2lo_gt_m2", (r) => r[11] = 0.2], ["sol_null", (r) => r[1] = null],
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
        self.assertIn("TAP_GUARDS_OK=20", proc.stdout)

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
        for doi_suffix in ("25400847", "25400848", "25401483", "25410020", "25411049"):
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


if __name__ == "__main__":
    unittest.main()
