"""Build clean, compact, zero-secret datasets for gaia-dr4-rv-vet (repo data/ + web/data/)."""
from __future__ import annotations

import csv
import json
import math
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO.parent / "raw_hunt_data"
DATA = REPO / "data"
WEB_DATA = REPO / "web" / "data"
DOCS_ASSETS = REPO / "docs" / "assets"

ALIASES = {
    "5038817840251308288": {"name": "HD 9540 / HIP 7235", "spec": "K0V", "external": "AAT 10.4 m/s RMS (Butler+01; Jenkins+06)", "dist_pc": 19.3, "g_mag": 6.80},
    "4879850208590379904": {"name": "HD 31560 / HIP 22907 / GJ 2037", "spec": "K3/K4V", "external": "HIRES/HARPS K ≤ 8.75 m/s (corroborated: Ajinkya Mulay, skydex.org/gaia-dr4-bdasoi-00278-00101-refuted, Dec 2026)", "dist_pc": 18.2, "g_mag": 7.80},
    "31251045334952960": {"name": "HIP 14614", "spec": "G8V", "external": None, "dist_pc": 39.9, "g_mag": 7.71},
    "2359289449102200192": {"name": "HIP 4801", "spec": "K2/K3III", "external": None, "dist_pc": 93.6, "g_mag": 6.15},
    "1491634483976350720": {"name": "TOI-1416 / HIP 70705", "spec": "K0V", "external": "HARPS-N 1.07 d super-Earth K=2.52 m/s (Deeg+23; NASA EA)", "dist_pc": 55.1, "g_mag": 9.68},
    "6610000744953155456": {"name": "HIP 113161", "spec": None, "external": None, "dist_pc": 87.5, "g_mag": 11.06},
    "4735187463722707968": {"name": "HIP 15255", "spec": "G6V", "external": None, "dist_pc": 57.5, "g_mag": 8.92},
}


def k1_ms(p_d: float, m1: float, m2: float, e: float, sin_i: float) -> float:
    return (
        28.4144
        * (p_d / 365.25) ** (-1.0 / 3.0)
        * (m2 * 1047.56 * abs(sin_i))
        * ((m1 + m2) ** (-2.0 / 3.0))
        / math.sqrt(max(1.0 - e * e, 1e-6))
    )


def min_sin_i_3sig(inc_deg: float, inc_err_deg: float) -> float:
    lo = inc_deg - 3.0 * inc_err_deg
    hi = inc_deg + 3.0 * inc_err_deg
    if lo <= 0.0 or hi >= 180.0:
        return 0.0
    return min(abs(math.sin(math.radians(lo))), abs(math.sin(math.radians(hi))))


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    DOCS_ASSETS.mkdir(parents=True, exist_ok=True)

    raw346 = json.loads((SRC / "hunt1p_all_346_dr4_substellar.json").read_text(encoding="utf-8"))
    h1n = json.loads((SRC / "hunt1n_31_dr4_3sigma_inc_stress_test.json").read_text(encoding="utf-8"))
    h1u = json.loads((SRC / "hunt1u_dr3_ground_and_mirrors.json").read_text(encoding="utf-8"))
    h1v = json.loads((SRC / "hunt1v_grvs_and_vizier_cfa.json").read_text(encoding="utf-8"))
    ep_raw = json.loads((SRC / "hunt1z_all24_real_dr4_epoch_rvs.json").read_text(encoding="utf-8"))
    kf_raw = json.loads((SRC / "hunt1z_epoch_rv_kepler_fits.json").read_text(encoding="utf-8"))
    emit_raw = json.loads((SRC / "korpezhe_emit_exact_snr.json").read_text(encoding="utf-8"))

    by31 = {str(r["sid"]): r for r in h1n["results"]}
    surv24_set = {str(r["sid"]) for r in h1n["results"] if r["survives_3sig_inc"]}
    dr3_map = {str(r["sid"]): r for r in h1u["dr3_vs_dr4_24"]}
    grvs_map = {str(r["source_id"]): float(r["external_apparent_grvs"]) for r in h1v["grvs_24"] if r.get("external_apparent_grvs")}
    fit_map = {str(r["sid"]): r for r in kf_raw["fits"]}

    # 1. Compact 346 census
    census = []
    for row in raw346:
        sid = str(row["source_id"])
        p_d = float(row["period"])
        e = float(row["eccentricity"]) if row.get("eccentricity") else 0.0
        inc = float(row["inclination"]) if row.get("inclination") else 90.0
        i_err = float(row["inclination_error"]) if row.get("inclination_error") else 0.0
        m1 = float(row["m1"])
        m2 = float(row["m2"])
        m2_lo = float(row["m2_lower"])
        n_rv = int(row["rv_nb_transits"])
        rv_amp = float(row["rv_amplitude_robust"]) * 1000.0
        rv_err = float(row["rv_mean_of_errors_robust"]) * 1000.0
        rv_p = float(row["rv_chisq_pvalue"]) if row.get("rv_chisq_pvalue") else 0.0
        rv_dur = float(row["rv_time_duration"]) if row.get("rv_time_duration") else 0.0
        sig = float(row["significance"]) if row.get("significance") else 0.0
        fv = int(row["flags"]) if row.get("flags") else 0
        sini_3s = min_sin_i_3sig(inc, i_err)
        k1_nom = k1_ms(p_d, m1, m2_lo, e, math.sin(math.radians(inc)))
        k1_3s = k1_ms(p_d, m1, m2_lo, e, sini_3s)
        snr_nom = (k1_nom / math.sqrt(2.0)) * math.sqrt(n_rv) / max(rv_err, 50.0)
        snr_3s = (k1_3s / math.sqrt(2.0)) * math.sqrt(n_rv) / max(rv_err, 50.0)
        if sid in surv24_set:
            cat = "refuted_3sig"
        elif sid in by31:
            cat = "nominal_only"
        elif sini_3s == 0.0:
            cat = "face_on_unconstrained"
        elif rv_p > 0.05:
            cat = "rv_const_unflagged"
        else:
            cat = "rv_variable"
        al = ALIASES.get(sid, {})
        fm = fit_map.get(sid, {})
        dr3 = dr3_map.get(sid, {})
        census.append({
            "source_id": sid,
            "alias": al.get("name") or row.get("known_system") or row.get("gaia_candidate_id") or "",
            "gaia_ec_id": row.get("gaia_candidate_id") or "",
            "known_system": row.get("known_system") or "",
            "spec_type": al.get("spec") or "",
            "external_rv": al.get("external") or "",
            "sol_type": row["solution_type"],
            "period_d": round(p_d, 4),
            "ecc": round(e, 3),
            "inc_deg": round(inc, 1),
            "inc_err_deg": round(i_err, 1),
            "min_sin_i_3sig": round(sini_3s, 3),
            "m1_msun": round(m1, 3),
            "m2_mjup": round(m2 * 1047.56, 2),
            "m2_lo_mjup": round(m2_lo * 1047.56, 2),
            "sig": round(sig, 2),
            "n_rv": n_rv,
            "rv_dur_d": round(rv_dur, 1),
            "rv_amp_ms": round(rv_amp, 1),
            "rv_err_ms": round(rv_err, 1),
            "rv_p": round(rv_p, 4),
            "two_k1_nom_ms": round(2.0 * k1_nom, 1),
            "two_k1_3sig_ms": round(2.0 * k1_3s, 1),
            "snr_nom": round(snr_nom, 1),
            "snr_3sig": round(snr_3s, 1),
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
        })

    census.sort(key=lambda r: (0 if r["status"] == "refuted_3sig" else 1 if r["status"] == "nominal_only" else 2, -(r["epoch_rej_sigma"] or r["snr_3sig"] or 0)))

    # 2. Slimmed real epoch RV arrays for ALL 24 refuted stars (only plotting columns!)
    epochs_slim = {}
    for sid, rec in ep_raw["stars"].items():
        fm = fit_map[sid]
        pts = []
        for ep in rec["epochs"]:
            if ep["obs_time_rv"] is None or ep["radial_velocity"] is None or ep["radial_velocity_error"] is None:
                continue
            pts.append([
                round(float(ep["obs_time_rv"]), 4),
                round(float(ep["radial_velocity"]), 4),
                round(float(ep["radial_velocity_error"]), 4),
                1 if ep["rv_validity_flag"] is True else 0,
            ])
        pts.sort(key=lambda p: p[0])
        epochs_slim[sid] = {
            "region": rec["region_tag"],
            "period_d": fm["P_d"],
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
            "ls_fap_1star": fm["ls_fap_1star"],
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

    # 4. Killed hypotheses ledger ("Inconclusive evidence stays inconclusive.")
    killed = [
        {"candidate": "M33 ObsID 6376 (500 s, 6/6 cts)", "looked_like": "Unreported fast X-ray transient (pf = 1.02e-4)", "killed_by": "1 unique chip pixel (422, 920), 6 consecutive frames, all grade=6, monotonic decay 3,200 -> 734 eV (cosmic-ray afterglow)."},
        {"candidate": "NGC 253 ObsID 20343 (500 s, 6/8 cts)", "looked_like": "Unreported fast X-ray transient (pf = 1.52e-4)", "killed_by": "1 unique chip pixel (295, 742), 6 consecutive frames, all grade=6, monotonic decay 2,332 -> 769 eV (cosmic-ray afterglow)."},
        {"candidate": "Gaia-BHOI-072 ObsID 21154 (0 cts)", "looked_like": "2019 X-ray turn-off after 14 cts in 2009", "killed_by": "Target sits off-chip / in a detector gap (min_dist = 61.7 arcsec, quad60 = [0,0,0,0])."},
        {"candidate": "Gaia DR4 flags bits 49, 54, 55", "looked_like": "Pipeline bug signature (shared by Orbital outliers)", "killed_by": "Baseline control: 99/346 (28.6%) overall vs 6/31 (19.4%) nominal and 5/24 (20.8%) 3-sigma outliers."},
        {"candidate": "Magellan F-BIDR max DN = 251 spike", "looked_like": "Near-saturated Venus radar scattering", "killed_by": "4-byte VAX line-prefix integers were read as pixels; stripping them dropped max DN from 251 -> 99."},
        {"candidate": "Korpezhe 7 faint omitted plumes (177-610 kg/h)", "looked_like": "Catalog screening misses across 9/13 plumes", "killed_by": "Real EMIT GeoTIFF pixels show 0 px > 3sigma (1.04-2.60sigma), genuinely buried beneath the 280.1 ppm*m noise floor."},
        {"candidate": "Gaia-BH10 / BHOI-111 / BHOI-072 'first X-ray'", "looked_like": "Novel dormant-BH X-ray detections", "killed_by": "Concurrent Dec 2026 arXiv / blackholeatlas.org / skydex.org audits already report these links (reproduced & sharpened only)."},
        {"candidate": "TOI-1260 / TOI-1533 / K2-284 'unannounced'", "looked_like": "Unpublished outer giants around transit hosts", "killed_by": "Concurrent Dec 2026 mutual-inclination preprints already cite Gaia-ASOI-00114 and Gaia-ASOI-00578."},
        {"candidate": "M51 / 17-galaxy Chandra 'unflagged QPEs'", "looked_like": "4.59B-trial blind flare sweep hits", "killed_by": "11/14 survivors are known vi=9-10 variables; 2/14 are cosmic rays; 1/14 is a known variable missing ObsID 20343 linkage."},
    ]

    # 5. Companion verified findings
    companions = [
        {
            "id": "gaia-14-ab-b",
            "title": "Gaia-14 AB b Orbit-Scale Catalog Error",
            "archive": "NASA Exoplanet Archive (pscomppars)",
            "metric": "0.0336 AU / 1,744 K vs. 2.629 AU / 197 K",
            "summary": "Photocentre semi-major axis recorded as relative orbit (3-mass Kepler III M_A=0.987, M_B=0.335, M_p=0.0194 M_sun -> 2.629 AU; 1,547 K delta in equilibrium temperature), unique among 17 astrometric planets checked.",
            "tag": "STRONG EVIDENCE",
            "next_step": "NASA Exoplanet Archive Helpdesk ticket",
        },
        {
            "id": "korpezhe-emit",
            "title": "Korpezhe EMIT x Tanager-1 Omitted Plume",
            "archive": "NASA EMIT L2B CH4ENH/UNCERT (5.17 min gap)",
            "metric": "tan-...-C: 681.9 kg/h · 5.89σ · 10 px (7×7) / 12 conn. > 3σ",
            "summary": "Real methane plume co-located 5.17 min after Tanager-1 (951 m crosswind from B across a -1.53σ valley), omitted from PLM v002. Empirical scene-wide null across 1,744,755 valid 7×7 windows (dx=0.31, dy=0.30 autocorr, SNR_MAD=0.685): p_emp = 4.28×10⁻⁴ (9-trial p = 3.85×10⁻³; replacing v0.1.0's invalid i.i.d. binomial). Q/U = 79.6 g/m; 7 fainter plumes sit below the 280.1 ppm·m floor.",
            "tag": "STRONG EVIDENCE",
            "next_step": "LP DAAC / Earthdata Forum report",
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

    summary = {
        "generated_at": "2026-12-19",
        "gaia_dr4_release": "2026-12-02",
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
        "n_epoch_valid": kf_raw["summary"]["tot_valid"],
        "n_epoch_total": kf_raw["summary"]["tot_epochs"],
        "n_rv_used_3": kf_raw["summary"]["rv_used_3_count"],
        "n_fixw_ge_5sig": kf_raw["summary"]["rej_fixw_ge_5sig"],
        "n_fixw_ge_11sig": kf_raw["summary"]["rej_fixw_ge_11sig"],
        "n_free_ge_5sig": kf_raw["summary"]["rej_free_ge_5sig"],
        "n_free_ge_11sig": kf_raw["summary"]["rej_free_ge_11sig"],
        "n_exact_ge_11sig": kf_raw["summary"]["rej_exact_ge_11sig"],
        "n_exact180_ge_11sig": kf_raw["summary"]["rej_exact180_ge_11sig"],
        "max_ls_dchi2_4x": kf_raw["summary"]["max_ls_dchi2_4x"],
        "ls_fap_24star": kf_raw["summary"]["ls_fap_24star"],
        "n_dr3_flat": sum(1 for r in h1u["dr3_vs_dr4_24"] if r["dr3_rv_p"] is not None and r["dr3_rv_p"] > 0.05),
        "n_dr3_nss": len(h1u["dr3_nss_hits"]),
        "cdn_regions": len(region_map),
        "cdn_shards": sum(len(v) for v in region_map.values()),
    }

    # Write canonical files to data/ and mirror compact web JSONs to web/data/
    def dump(name: str, obj, web_copy: bool = True) -> None:
        txt = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
        (DATA / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
        if web_copy:
            (WEB_DATA / name).write_text(txt, encoding="utf-8")

    dump("summary.json", summary)
    dump("dr4_346_census.json", census)
    dump("dr4_24_epochs.json", epochs_slim)
    dump("killed_hypotheses.json", killed)
    dump("companion_findings.json", companions)
    dump("cdn_region_map.json", region_map)

    # Also emit machine-readable CSV of the 31 nominal / 24 3-sigma rows
    cols = ["source_id", "alias", "gaia_ec_id", "sol_type", "status", "period_d", "ecc", "arg_periastron_deg", "inc_deg", "inc_err_deg", "m1_msun", "m2_mjup", "m2_lo_mjup", "sig", "rv_used", "n_rv", "rv_amp_ms", "rv_p", "two_k1_3sig_ms", "snr_3sig", "k1_strict", "k1_gold", "dr3_rv_p", "epoch_k_fit_kep_ms", "epoch_sig_k_kep_ms", "epoch_rej_sigma_fixw", "epoch_rej_sigma_exact_t0w", "epoch_rej_sigma_free", "epoch_rej_sigma_sin", "epoch_ls_max_dchi2", "epoch_max_gap", "epoch_region"]
    for dst in (DATA / "dr4_31_flagged.csv", WEB_DATA / "dr4_31_flagged.csv"):
        with dst.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in census:
                if r["status"] in ("refuted_3sig", "nominal_only"):
                    w.writerow({k: r.get(k, "") for k in cols})

    # Copy publication figures into docs/assets/
    for src_name, dst_name in [
        ("rnaas_dr4_smoking_gun_fig1.png", "fig1_gaia_dr4_refuted_orbits.png"),
        ("korpezhe_emit_exact_snr_fig.png", "fig2_korpezhe_emit_real_pixels.png"),
    ]:
        sp = SRC / src_name
        if sp.exists():
            shutil.copy2(sp, DOCS_ASSETS / dst_name)

    print("Exported bundle successfully:")
    for p in sorted(WEB_DATA.glob("*")):
        print(f"  web/data/{p.name:28s} {p.stat().st_size:>10,} bytes")
    print("SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
