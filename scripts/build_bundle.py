"""Build clean, compact, zero-secret datasets for gaia-dr4-rv-vet (data/, src/gaia_dr4_rv_vet/data/, web/data/)."""
from __future__ import annotations

import csv
import json
import math
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
from gaia_dr4_rv_vet.vet import (  # noqa: E402
    GM_JUP_M3_S2,
    GM_SUN_M3_S2,
    K1_PREFACTOR_MS,
    M_SUN_OVER_M_JUP,
    kepler_k1_ms,
    min_abs_sin_i_3sigma,
    vet_orbit,
)

SRC = REPO.parent / "raw_hunt_data"
DATA = REPO / "data"
PKG_DATA = REPO / "src" / "gaia_dr4_rv_vet" / "data"
WEB_DATA = REPO / "web" / "data"
DOCS_ASSETS = REPO / "docs" / "assets"

ALIASES = {
    "5038817840251308288": {"name": "HD 9540 / HIP 7235", "spec": "K0V", "external": None, "dist_pc": 19.3, "g_mag": 6.80},
    "4879850208590379904": {"name": "HD 31560 / HIP 22907 / GJ 2037", "spec": "K3/K4V", "external": "HIRES K ≤ 8.75 m/s (HARPS ≤ 137.71 m/s) (corroborated: Ajinkya Mulay, skydex.org/gaia-dr4-bdasoi-00278-00101-refuted, commit 314d71c, Dec 10, 2026)", "dist_pc": 18.2, "g_mag": 7.80},
    "31251045334952960": {"name": "HIP 14614", "spec": "G8V", "external": None, "dist_pc": 39.9, "g_mag": 7.71},
    "2359289449102200192": {"name": "HIP 4801", "spec": "K2/K3III", "external": None, "dist_pc": 93.6, "g_mag": 6.15},
    "1491634483976350720": {"name": "TOI-1416 / HIP 70705", "spec": "K0V", "external": "HARPS-N 1.07 d super-Earth K=2.52 m/s (Deeg+23; NASA EA)", "dist_pc": 55.1, "g_mag": 9.68},
    "6610000744953155456": {"name": "HIP 113161", "spec": None, "external": None, "dist_pc": 87.5, "g_mag": 11.06},
    "4735187463722707968": {"name": "HIP 15255", "spec": "G6V", "external": None, "dist_pc": 57.5, "g_mag": 8.92},
}


def k1_ms(p_d: float, m1: float, m2: float, e: float, sin_i: float) -> float:
    return kepler_k1_ms(p_d, m1, m2, e, sin_i)


def min_sin_i_3sig(inc_deg: float, inc_err_deg: float) -> float:
    return min_abs_sin_i_3sigma(inc_deg, inc_err_deg)


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    PKG_DATA.mkdir(parents=True, exist_ok=True)
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    DOCS_ASSETS.mkdir(parents=True, exist_ok=True)

    raw346 = json.loads((SRC / "hunt1p_all_346_dr4_substellar.json").read_text(encoding="utf-8"))
    h1u = json.loads((SRC / "hunt1u_dr3_ground_and_mirrors.json").read_text(encoding="utf-8"))
    h1v = json.loads((SRC / "hunt1v_grvs_and_vizier_cfa.json").read_text(encoding="utf-8"))
    h1ab = json.loads((SRC / "hunt1ab_dr4_24_full_cov_best_sig.json").read_text(encoding="utf-8"))
    ep_raw = json.loads((SRC / "hunt1z_all24_real_dr4_epoch_rvs.json").read_text(encoding="utf-8"))
    kf_raw = json.loads((SRC / "hunt1z_epoch_rv_kepler_fits.json").read_text(encoding="utf-8"))
    cov_raw = json.loads((SRC / "v012_cov_stress_test_24.json").read_text(encoding="utf-8"))

    dr3_map = {str(r["sid"]): r for r in h1u["dr3_vs_dr4_24"]}
    grvs_map = {str(r["source_id"]): float(r["external_apparent_grvs"]) for r in h1v["grvs_24"] if r.get("external_apparent_grvs")}
    fit_map = {str(r["sid"]): r for r in kf_raw["fits"]}
    cov_map = {str(r["source_id"]): r for r in cov_raw}
    best_orbits = h1ab["orbits"]
    best_masses = h1ab["masses"]

    # Sanity-check highest-significance Orbital% provenance for the 24 stars
    for sid, orb in best_orbits.items():
        if sid in fit_map:
            assert orb["solution_type"] == fit_map[sid]["sol"], f"Solution mismatch for {sid}: {orb['solution_type']} vs {fit_map[sid]['sol']}"

    # 1. Compact 346 census
    census = []
    for row in raw346:
        sid = str(row["source_id"])
        orb_override = best_orbits.get(sid)
        m_override = best_masses.get(sid)
        sol_type = orb_override["solution_type"] if orb_override else row["solution_type"]
        p_d = float(orb_override["period"]) if orb_override else float(row["period"])
        e = float(orb_override["eccentricity"]) if (orb_override and orb_override.get("eccentricity") is not None) else (float(row["eccentricity"]) if row.get("eccentricity") else 0.0)
        inc = float(orb_override["inclination"]) if (orb_override and orb_override.get("inclination") is not None) else (float(row["inclination"]) if row.get("inclination") else 90.0)
        i_err = float(orb_override["inclination_error"]) if (orb_override and orb_override.get("inclination_error") is not None) else (float(row["inclination_error"]) if row.get("inclination_error") else 0.0)
        m1 = float(m_override["m1"]) if m_override else float(row["m1"])
        m2 = float(m_override["m2"]) if m_override else float(row["m2"])
        m2_lo = float(m_override["m2_lower"]) if m_override else float(row["m2_lower"])
        n_rv = int(row["rv_nb_transits"])
        rv_amp = float(row["rv_amplitude_robust"]) * 1000.0
        rv_err = float(row["rv_mean_of_errors_robust"]) * 1000.0
        rv_p = float(row["rv_chisq_pvalue"]) if row.get("rv_chisq_pvalue") else 0.0
        rv_dur = float(row["rv_time_duration"]) if row.get("rv_time_duration") else 0.0
        sig = float(orb_override["significance"]) if (orb_override and orb_override.get("significance") is not None) else (float(row["significance"]) if row.get("significance") else 0.0)
        fv = int(row["flags"]) if row.get("flags") else 0
        sini_3s = min_sin_i_3sig(inc, i_err)
        k1_nom = k1_ms(p_d, m1, m2_lo, e, math.sin(math.radians(inc)))
        k1_3s = k1_ms(p_d, m1, m2_lo, e, sini_3s)
        snr_nom = (k1_nom / math.sqrt(2.0)) * math.sqrt(n_rv) / max(rv_err, 50.0)
        snr_3s = (k1_3s / math.sqrt(2.0)) * math.sqrt(n_rv) / max(rv_err, 50.0)
        v_res = vet_orbit(
            source_id=sid,
            period_d=p_d,
            ecc=e,
            inc_deg=inc,
            inc_err_deg=i_err,
            m1_msun=m1,
            m2_lower_msun=m2_lo,
            n_rv=n_rv,
            rv_amp_robust_kms=rv_amp / 1000.0,
            rv_mean_err_robust_kms=rv_err / 1000.0,
            rv_chisq_pvalue=rv_p,
            rv_time_duration_d=rv_dur,
        )
        cat = v_res.status
        al = ALIASES.get(sid, {})
        fm = fit_map.get(sid, {})
        cm = cov_map.get(sid, {})
        dr3 = dr3_map.get(sid, {})
        census.append({
            "source_id": sid,
            "alias": al.get("name") or row.get("known_system") or row.get("gaia_candidate_id") or "",
            "gaia_ec_id": row.get("gaia_candidate_id") or "",
            "known_system": row.get("known_system") or "",
            "spec_type": al.get("spec") or "",
            "external_rv": al.get("external") or "",
            "sol_type": sol_type,
            "period_d": p_d,  # Full precision; round only in display strings
            "ecc": round(e, 6),
            "inc_deg": round(inc, 4),
            "inc_err_deg": round(i_err, 4),
            "min_sin_i_3sig": round(sini_3s, 4),
            "m1_msun": round(m1, 5),
            "m2_mjup": round(m2 * M_SUN_OVER_M_JUP, 3),
            "m2_lo_mjup": round(m2_lo * M_SUN_OVER_M_JUP, 3),
            "sig": round(sig, 4),
            "n_rv": n_rv,
            "rv_dur_d": round(rv_dur, 3),
            "rv_amp_ms": round(rv_amp, 2),
            "rv_err_ms": round(rv_err, 2),
            "rv_p": round(rv_p, 6),
            "two_k1_nom_ms": round(2.0 * k1_nom, 2),
            "two_k1_3sig_ms": round(2.0 * k1_3s, 2),
            "snr_nom": round(snr_nom, 2),
            "snr_3sig": round(snr_3s, 2),
            "in_ec": bool(row.get("gaia_candidate_id")),
            "k1_strict": row.get("strict_sample") == "true",
            "k1_gold": row.get("gold_sample") == "true",
            "bits_49_54_55": all(((fv >> b) & 1) for b in (49, 54, 55)),
            "status": cat,
            "grvs_mag": round(grvs_map[sid], 2) if sid in grvs_map else None,
            "dr3_rv_p": dr3.get("dr3_rv_p"),
            "dr3_n_rv": dr3.get("dr3_n_rv"),
            "dr3_ruwe": dr3.get("dr3_ruwe"),
            "epoch_k_fit_ms": fm.get("K_fit_sin_ms"),
            "epoch_sig_k_ms": fm.get("sig_K_sin_ms"),
            "epoch_k_3sig_ul_ms": fm.get("K_3sig_ul_ms"),
            "epoch_k_fit_kep_ms": fm.get("K_fit_kep_ms"),
            "epoch_sig_k_kep_ms": fm.get("sig_K_kep_ms"),
            "epoch_rej_sigma": fm.get("rej_sigma_fixw"),
            "epoch_rej_sigma_fixw": fm.get("rej_sigma_fixw"),
            "epoch_rej_sigma_exact_t0w": fm.get("rej_sigma_exact_t0w"),
            "epoch_rej_sigma_exact_t0w180": fm.get("rej_sigma_exact_t0w180"),
            "epoch_rej_sigma_free": fm.get("rej_sigma_free"),
            "epoch_rej_sigma_sin": fm.get("rej_sigma_sin"),
            "arg_periastron_deg": fm.get("arg_periastron_deg"),
            "arg_periastron_err_deg": fm.get("arg_periastron_err_deg"),
            "rv_used": fm.get("rv_used"),
            "epoch_max_gap": fm.get("max_phase_gap"),
            "epoch_n_valid": fm.get("n_valid"),
            "epoch_n_tot": fm.get("n_tot"),
            "epoch_gamma_kms": fm.get("fixw_gamma_kms"),
            "epoch_ls_max_dchi2": fm.get("ls_max_dchi2"),
            "epoch_ls_fap_1star": fm.get("ls_fap_1star"),
            "epoch_region": ep_raw["stars"][sid]["region_tag"] if sid in ep_raw["stars"] else None,
            "cov_min_dchi2_dm3_roche": cm.get("min_dchi2_dm3_roche"),
            "cov_min_sigma_dm3_roche": cm.get("min_sigma_dm3_roche"),
            "cov_space": cm.get("cov_space"),
            "cov_best_dm": cm.get("best_dm"),
            "cov_best_ecc": cm.get("best_ecc"),
            "cov_e_max_2rstar": cm.get("e_max_2rstar"),
            "cov_e_max_2rstar_nom": cm.get("e_max_2rstar_nom", cm.get("e_max_2rstar")),
            "cov_crosses_substellar_0p08": cm.get("crosses_substellar_0p08"),
            "cov_r_star_rsun": cm.get("r_star_rsun"),
            "cov_roche_capped": cm.get("roche_capped"),
        })

    census.sort(key=lambda r: (0 if r["status"] == "refuted_3sig" else 1 if r["status"] == "nominal_only" else 2, -(r["epoch_rej_sigma"] or r["snr_3sig"] or 0)))

    # 2. Slimmed real epoch RV arrays for ALL 24 flagged stars (only plotting columns!)
    epochs_slim = {}
    for sid, rec in ep_raw["stars"].items():
        fm = fit_map[sid]
        pts = []
        for ep in rec["epochs"]:
            if ep["obs_time_rv"] is None or ep["radial_velocity"] is None or ep["radial_velocity_error"] is None:
                continue
            pts.append([
                float(ep["obs_time_rv"]),
                float(ep["radial_velocity"]),
                float(ep["radial_velocity_error"]),
                1 if ep["rv_validity_flag"] is True else 0,
            ])
        pts.sort(key=lambda p: p[0])
        epochs_slim[sid] = {
            "region": rec["region_tag"],
            "period_d": fm["P_d"],  # Full precision
            "ecc": fm["ecc"],
            "arg_periastron_deg": fm["arg_periastron_deg"],
            "arg_periastron_err_deg": fm["arg_periastron_err_deg"],
            "t_periastron_d": fm["t_periastron_d"],
            "rv_used": fm["rv_used"],
            "fixw_best_f0": fm["fixw_best_f0"],
            "fixw_gamma_kms": fm["fixw_gamma_kms"],
            "gamma_kms": fm["gamma_kms"],
            "k1_3sig_pred_ms": fm["K1_3sig_pred_ms"],
            "k_fit_ms": fm["K_fit_sin_ms"],
            "sig_k_ms": fm["sig_K_sin_ms"],
            "k_fit_kep_ms": fm["K_fit_kep_ms"],
            "sig_k_kep_ms": fm["sig_K_kep_ms"],
            "k_3sig_ul_ms": fm["K_3sig_ul_ms"],
            "rej_sigma": fm["rej_sigma_fixw"],
            "rej_sigma_fixw": fm["rej_sigma_fixw"],
            "rej_sigma_exact_t0w": fm["rej_sigma_exact_t0w"],
            "rej_sigma_exact_t0w180": fm["rej_sigma_exact_t0w180"],
            "rej_sigma_free": fm["rej_sigma_free"],
            "rej_sigma_sin": fm["rej_sigma_sin"],
            "max_phase_gap": fm["max_phase_gap"],
            "n_valid": fm["n_valid"],
            "n_total": fm["n_tot"],
            "ls_max_dchi2": fm["ls_max_dchi2"],
            "ls_best_p_d": fm["ls_best_P_d"],
            "ls_best_k_ms": fm["ls_best_K_ms"],
            "ls_fap_1star": fm["ls_fap_1star"],
            "chi2_red_const": fm["chi2_red_const"],
            "pts": pts,  # [obs_time_rv_bjd_offset, rv_kms, err_kms, valid_flag]
        }

    # 3. Exact ESA CDN Parquet region map (all 1,788 regions -> file list compressed!)
    cdn_txt = (SRC / "cdn_rvs_epoch_sizes.txt").read_text(encoding="utf-8")
    region_map: dict[str, list[str]] = {}
    for ln in cdn_txt.splitlines():
        if ".parquet" not in ln:
            continue
        p = ln.split("\t")[0].lstrip("./")
        m = re.search(r"region=([^/]+)", p)
        if m:
            region_map.setdefault(m.group(1), []).append(p)

    # 4. Killed / corrected hypotheses ledger ("Inconclusive evidence stays inconclusive.")
    killed = [
        {"candidate": "HD 9540 'AAT 10.4 m/s' corroboration (v0.1.0–v0.1.1)", "looked_like": "Independent ground-based RV corroboration for HD 9540", "killed_by": "Misattributed in Jenkins et al. (2006MNRAS.372..163J, p. 171): the 10.4 m/s Butler et al. (2001) RMS belongs to HD 17051 (ι Hor), NOT HD 9540 (Table 2 only, log R'_HK = -4.49). Removed in v0.1.2."},
        {"candidate": "Universal '≥6.2σ refuted' wording across all 24 DR4 orbits (v0.1.1)", "looked_like": "Every one of 24 orbits unconditionally ruled out at ≥6.2σ", "killed_by": "m2_lower is ESA's 16th percentile (1σ, not 3σ), and exact DR4 native correlated uncertainty (8D Thiele-Innes for non-circular OrbitalAlternative, 7D/5D Campbell otherwise) + ω↔ω+180° twin + r_p≥2R* lets 7/24 dip below Δχ²=9 (face-on TI shifts like 1454399316541848576 Δχ²≤-1.69, 1538570814298529664 ≤-5.28, 531542648596241792 ≤-1.44; and eccentric periastron hiding like 3804464717784239488 ≤-7.82, 679518806105902720 ≤2.38, 250437691903701760 ≤2.68, TOI-1416 ≤8.72) and 13/24 dip below Δχ²=25. Across sampled points, 11/24 remain ≥25 (optimizer upper bounds on true global min Δχ²)."},
        {"candidate": "Korpezhe tan-...-AI plume corroboration", "looked_like": "Second omitted EMIT methane plume", "killed_by": "Withdrawn in v0.1.2: local50 = 178/10,031 (0.0177, unarchived / pre-repo computed; raw generator script absent) with 0/3 pixel overlap. tan-...-C remains strictly a processing-review candidate (local50 = 57/10,080 = 0.0057, unarchived / pre-repo computed)."},
        {"candidate": "M33 ObsID 6376 (500 s, 6/6 cts)", "looked_like": "Unreported fast X-ray transient (pf = 1.02e-4)", "killed_by": "1 unique chip pixel (422, 920), 6 consecutive frames, all grade=6, monotonic decay 3,200 -> 734 eV (cosmic-ray afterglow)."},
        {"candidate": "NGC 253 ObsID 20343 (500 s, 6/8 cts)", "looked_like": "Unreported fast X-ray transient (pf = 1.52e-4)", "killed_by": "1 unique chip pixel (295, 742), 6 consecutive frames, all grade=6, monotonic decay 2,332 -> 769 eV (cosmic-ray afterglow)."},
        {"candidate": "Gaia-BHOI-072 ObsID 21154 (0 cts)", "looked_like": "2019 X-ray turn-off after 14 cts in 2009", "killed_by": "Target sits off-chip / in a detector gap (min_dist = 61.7 arcsec, quad60 = [0,0,0,0])."},
        {"candidate": "Gaia DR4 flags bits 49, 54, 55", "looked_like": "Pipeline bug signature (shared by Orbital outliers)", "killed_by": "Baseline control (split by solution_type; pooled 99/346 masked Simpson's paradox): AstroSpectroSBx F2-rejected bits 49,54,55 hit 99/115 (86.1%) Orbital (5/6 3-sigma flagged vs 94/109 unflagged; 6/7 nominal) and 0/231 (0.0%) OrbitalAlternative (0/18 3-sigma flagged, 0/213 unflagged; 0/24 nominal)."},
        {"candidate": "Magellan F-BIDR max DN = 251 spike", "looked_like": "Near-saturated Venus radar scattering", "killed_by": "4-byte VAX line-prefix integers were read as pixels; stripping them dropped max DN from 251 -> 99."},
        {"candidate": "Korpezhe 7 faint omitted plumes (177-610 kg/h)", "looked_like": "Catalog screening misses across 9/13 plumes", "killed_by": "Real EMIT GeoTIFF pixels show 0 px > 3sigma (1.04-2.60sigma), genuinely buried beneath the 280.1 ppm*m noise floor."},
        {"candidate": "Gaia-BH10 / BHOI-111 / BHOI-072 'first X-ray'", "looked_like": "Novel dormant-BH X-ray detections", "killed_by": "Concurrent Dec 2026 arXiv / blackholeatlas.org / skydex.org audits already report these links (reproduced & sharpened only)."},
        {"candidate": "TOI-1260 / TOI-1533 / K2-284 'unannounced'", "looked_like": "Unpublished outer giants around transit hosts", "killed_by": "Concurrent Dec 2026 mutual-inclination preprints already cite Gaia-ASOI-00114 and Gaia-ASOI-00578."},
        {"candidate": "M51 / 17-galaxy Chandra 'unflagged QPEs'", "looked_like": "4.59B-trial blind flare sweep hits", "killed_by": "11/14 survivors are known vi=9-10 variables; 2/14 are cosmic rays; 1/14 is a known variable missing ObsID 20343 linkage."},
    ]

    # 5. Companion findings (honestly scoped in v0.1.2)
    companions = [
        {
            "id": "gaia-14-ab-b",
            "title": "Gaia-14 AB b Orbit-Scale Catalog Error",
            "archive": "NASA Exoplanet Archive (pscomppars)",
            "metric": "0.0336 AU (photocentre 0.03408 AU) vs. 2.62861 AU (3-mass)",
            "summary": "Photocentre semi-major axis recorded as relative orbit: M_A alone (0.987 M_sun) = 2.37308 AU, M_A + M_p (1.0064 M_sun) = 2.38853 AU, 3-mass (M_A + M_B + M_p = 1.3414 M_sun) = 2.62861 AU; photocentre = 0.03408 AU. Public HTML page science.nasa.gov/exoplanet-catalog/gaia-14-ab-b/ states 'is 0.0336 AU from its star', while derived 1,744 K appears in pscomppars (not the public HTML page).",
            "tag": "STRONG EVIDENCE",
            "next_step": "NASA Exoplanet Archive Helpdesk ticket",
        },
        {
            "id": "korpezhe-emit",
            "title": "Korpezhe EMIT × Tanager-1 Processing-Review Candidate",
            "archive": "NASA EMIT L2B CH4ENH/UNCERT (5.17 min gap)",
            "metric": "tan-...-C: 681.86 ± 128.35 kg/h · local50 = 57/10,080 (0.0057, unarchived / pre-repo)",
            "summary": "Processing-review candidate only (NOT confirmed miss): tan-...-C (681.86 ± 128.35 kg/h, Q/U = 79.6 g/m, C = 47°/165 m) vs matched tan-...-B (1,112.88 ± 191.62 kg/h, B = 73°/163 m). Local 50-px null: 57/10,080 = 0.0057 [unarchived / pre-repo computed; raw generator script absent] (global 747/1,744,755 = 4.28×10⁻⁴ descriptive only). Prior AI plume corroboration is withdrawn (local50 = 178/10,031 = 0.0177 [unarchived / pre-repo computed], 0/3 pixel overlap).",
            "tag": "REVIEW CANDIDATE",
            "next_step": "LP DAAC / Earthdata Forum review inquiry",
        },
        {
            "id": "ngc253-csc22",
            "title": "NGC 253 Unlinked Flare in CSC 2.2",
            "archive": "Chandra Source Catalog 2.2 (ObsID 20343)",
            "metric": "2CXO J004734.2-251703 · χ² p = 9.46×10⁻⁴⁰",
            "summary": "5.5x hard X-ray surge (91.2% >= 2 keV, 133 unique pixels; 19-bin χ²=234.90, p_binom=3.94×10⁻²³, p_fwer=1.81×10⁻¹³) from a known vi_inter=8 variable whose ObsID 20343 is unlinked from all 4 CSC 2.2 stacks (leaving vi_intra=2).",
            "tag": "STRONG EVIDENCE",
            "next_step": "CXC completeness ticket",
        },
    ]

    # Exact LS4x peak record
    ls_peak = max(kf_raw["fits"], key=lambda r: r["ls_max_dchi2"])

    summary = {
        "generated_at": "2026-12-24",
        "version": "0.1.9",
        "gaia_dr4_release": "2026-12-02",
        "gm_sun_m3_s2": GM_SUN_M3_S2,
        "gm_jup_m3_s2": GM_JUP_M3_S2,
        "m_sun_over_m_jup": round(M_SUN_OVER_M_JUP, 6),
        "k1_prefactor_ms": round(K1_PREFACTOR_MS, 6),
        "m2_lower_definition": "16th percentile (1σ, not 3σ) per gaiadr4.nss_masses",
        "statistical_dependence_note": "RV-summary selection and epoch-RV confirmation reuse the same underlying Gaia RVS measurements (statistically dependent).",
        "n_orbital_total_no_k1": 3411353,
        "n_orbital_alt_total_no_k1": 132616,
        "n_tested_unique": len(census),
        "n_orbital": sum(1 for r in census if r["sol_type"] == "Orbital"),
        "n_orbital_alt": sum(1 for r in census if r["sol_type"] == "OrbitalAlternative"),
        "n_ec": sum(1 for r in census if r["in_ec"]),
        "n_strict": sum(1 for r in census if r["k1_strict"]),
        "n_gold": sum(1 for r in census if r["k1_gold"]),
        "n_flagged_nominal": sum(1 for r in census if r["status"] in ("refuted_3sig", "nominal_only")),
        "n_refuted_3sig": sum(1 for r in census if r["status"] == "refuted_3sig"),
        "n_refuted_orbital": sum(1 for r in census if r["status"] == "refuted_3sig" and r["sol_type"] == "Orbital"),
        "n_refuted_orbital_alt": sum(1 for r in census if r["status"] == "refuted_3sig" and r["sol_type"] == "OrbitalAlternative"),
        "n_refuted_ec": sum(1 for r in census if r["status"] == "refuted_3sig" and r["in_ec"]),
        "n_refuted_strict": sum(1 for r in census if r["status"] == "refuted_3sig" and r["k1_strict"]),
        "n_face_on_floored": sum(1 for r in census if r["min_sin_i_3sig"] == 0.0),
        "n_bits_all": sum(1 for r in census if r["bits_49_54_55"]),
        "n_bits_refuted": sum(1 for r in census if r["status"] == "refuted_3sig" and r["bits_49_54_55"]),
        "n_rv_total_346": sum(r["n_rv"] for r in census),
        "n_epoch_valid": kf_raw["summary"]["tot_valid"],
        "n_epoch_total": kf_raw["summary"]["tot_epochs"],
        "n_rv_used_3": kf_raw["summary"]["rv_used_3_count"],
        "n_fixw_ge_5sig": kf_raw["summary"]["rej_fixw_ge_5sig"],
        "n_fixw_ge_11sig": kf_raw["summary"]["rej_fixw_ge_11sig"],
        "n_free_ge_5sig": kf_raw["summary"]["rej_free_ge_5sig"],
        "n_free_ge_11sig": kf_raw["summary"]["rej_free_ge_11sig"],
        "n_exact_ge_11sig": kf_raw["summary"]["rej_exact_ge_11sig"],
        "n_exact180_ge_11sig": kf_raw["summary"]["rej_exact180_ge_11sig"],
        "n_cov_dm3_roche_lt9": sum(1 for r in cov_raw if r["min_dchi2_dm3_roche"] < 9.0),
        "n_cov_dm3_roche_lt25": sum(1 for r in cov_raw if r["min_dchi2_dm3_roche"] < 25.0),
        "n_cov_dm3_roche_ge25": sum(1 for r in cov_raw if r["min_dchi2_dm3_roche"] >= 25.0),
        "cov_stress_method": "Native DR4 correlation-scaled space (TI_8D for 17 non-circular OrbitalAlternative; Campbell_5D_circ_free_phase/Campbell_7D/Campbell_5D_circ otherwise), d_M<=3.0, r_p>=2R*. Values are optimizer upper bounds on true global min Δχ².",
        "max_ls_dchi2_4x": ls_peak["ls_max_dchi2"],
        "ls_peak_sid": ls_peak["sid"],
        "ls_peak_p_d": ls_peak["ls_best_P_d"],
        "ls_peak_k_ms": ls_peak["ls_best_K_ms"],
        "ls_peak_chi2_red_const": ls_peak["chi2_red_const"],
        "ls_fap_1star_analytic_approx": ls_peak["ls_fap_1star"],
        "ls_fap_24star": kf_raw["summary"]["ls_fap_24star"],
        "ls_fap_note": "Analytic exponential approximation (not full Baluev; HD 9540 MC check: single-star 0.0497 / 24-star family 0.5527).",
        "n_dr3_flat": sum(1 for r in h1u["dr3_vs_dr4_24"] if r["dr3_rv_p"] is not None and r["dr3_rv_p"] > 0.05),
        "n_dr3_nss": len(h1u["dr3_nss_hits"]),
        "cdn_regions": len(region_map),
        "cdn_shards": sum(len(v) for v in region_map.values()),
    }

    # Write canonical files to data/, mirror identically to src/gaia_dr4_rv_vet/data/, and compact web JSONs to web/data/
    def dump(name: str, obj, web_copy: bool = True) -> None:
        pretty = json.dumps(obj, indent=2, ensure_ascii=False)
        txt = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
        (DATA / name).write_text(pretty, encoding="utf-8")
        (PKG_DATA / name).write_text(pretty, encoding="utf-8")
        if web_copy:
            (WEB_DATA / name).write_text(txt, encoding="utf-8")

    dump("summary.json", summary)
    dump("dr4_346_census.json", census)
    dump("dr4_24_epochs.json", epochs_slim)
    dump("dr4_24_cov_stress.json", cov_raw)
    dump("killed_hypotheses.json", killed)
    dump("companion_findings.json", companions)
    dump("cdn_region_map.json", region_map)

    # Also emit machine-readable CSV of the 31 nominal / 24 3-sigma rows
    cols = [
        "source_id", "alias", "gaia_ec_id", "sol_type", "status", "period_d", "ecc",
        "arg_periastron_deg", "inc_deg", "inc_err_deg", "m1_msun", "m2_mjup", "m2_lo_mjup",
        "sig", "rv_used", "n_rv", "rv_amp_ms", "rv_p", "two_k1_3sig_ms", "snr_3sig",
        "k1_strict", "k1_gold", "dr3_rv_p", "epoch_k_fit_kep_ms", "epoch_sig_k_kep_ms",
        "epoch_rej_sigma_fixw", "epoch_rej_sigma_exact_t0w", "epoch_rej_sigma_exact_t0w180",
        "epoch_rej_sigma_free", "epoch_rej_sigma_sin", "cov_space", "cov_r_star_rsun",
        "cov_e_max_2rstar", "cov_e_max_2rstar_nom", "cov_crosses_substellar_0p08",
        "cov_min_dchi2_dm3_roche", "cov_min_sigma_dm3_roche", "cov_best_dm", "cov_best_ecc",
        "epoch_ls_max_dchi2", "epoch_max_gap", "epoch_region",
    ]
    for dst in (DATA / "dr4_31_flagged.csv", PKG_DATA / "dr4_31_flagged.csv", WEB_DATA / "dr4_31_flagged.csv"):
        with dst.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in census:
                if r["status"] in ("refuted_3sig", "nominal_only"):
                    w.writerow({k: r.get(k, "") for k in cols})

    # Copy publication figure 1 into docs/assets/ (do not overwrite stamped quarantine banner on fig2)
    fig1_src = SRC / "rnaas_dr4_smoking_gun_fig1.png"
    if fig1_src.exists():
        shutil.copy2(fig1_src, DOCS_ASSETS / "fig1_gaia_dr4_refuted_orbits.png")
    fig2_src = SRC / "korpezhe_emit_exact_snr_fig.png"
    fig2_dst = DOCS_ASSETS / "fig2_korpezhe_emit_real_pixels.png"
    if fig2_src.exists() and not fig2_dst.exists():
        shutil.copy2(fig2_src, fig2_dst)

    print("Exported bundle successfully:")
    for p in sorted(WEB_DATA.glob("*")):
        print(f"  web/data/{p.name:28s} {p.stat().st_size:>10,} bytes")
    print("SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
