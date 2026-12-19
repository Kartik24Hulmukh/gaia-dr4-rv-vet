"""Deterministic regression tests reproducing all Gaia DR4 346/31/24 & 24/24 epoch-RV results."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from gaia_dr4_rv_vet import fit_free_phase_sinusoid, kepler_k1_ms, locate_region, min_abs_sin_i_3sigma, vet_orbit  # noqa: E402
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
                m2_lower_msun=r["m2_lo_mjup"] / 1047.56,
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
        # 1 M_Jup at 1 yr around 1 M_sun edge-on circular ~ 28.4 m/s
        self.assertAlmostEqual(kepler_k1_ms(365.25, 1.0, 1.0 / 1047.56, 0.0, 1.0), 28.4, delta=0.1)

    def test_cli_smoke(self) -> None:
        self.assertEqual(cli_main(["audit"]), 0)
        self.assertEqual(cli_main(["check", "HD 9540"]), 0)
        self.assertEqual(cli_main(["shard", "5038817840251308288", "--sql"]), 0)

    def test_web_data_in_sync_with_data(self) -> None:
        for name in ("summary.json", "dr4_346_census.json", "dr4_24_epochs.json", "killed_hypotheses.json", "companion_findings.json", "cdn_region_map.json"):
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


if __name__ == "__main__":
    unittest.main()
