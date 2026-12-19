# Internal Radial-Velocity Vetting Flags 24 Short-Period Substellar Astrometric Orbits in Gaia DR4: Point-Estimate vs. Correlated-Covariance Robustness

*Submission-ready draft for **Research Notes of the AAS (RNAAS)** — hold until submissions reopen in **January 2027** (paused 2026 Dec 18). `$0` APC, CC-BY 4.0. Fill `[Author Email]`, `[ORCID]`, and exact AI tool/version before uploading.*

- **Author**: Kartik Hulmukh (`Independent / Rajiv Gandhi Institute of Technology, Mumbai`; `[ORCID]`; `[Author Email]`)
- **Limits check**: `≤150`-word abstract, `≤1,500` total words, **1 figure** (`../docs/assets/fig1_gaia_dr4_refuted_orbits.png`), **0 tables**, no line numbers.

## Abstract

Cross-checking purely astrometric `Gaia DR4` orbits against `all_source_rvs` summaries and `RvsEpochParametersSingle` epoch radial velocities (RVs) identifies 24 catalog solutions exhibiting strong discrepancies under adopted point-estimate orbital parameters; robustness under correlated orbital uncertainty varies. Among 346 unique short-period (`P<200 d`), substellar (`M_2<0.08 M_sun`) `Orbital`/`OrbitalAlternative` sources with `≥15` RVS transits, 31 (9.0%) violate RV constancy at `m2_lower` (ESA's 16th percentile, 1σ), and 24 (6.9%: 6 `Orbital`, 18 `OrbitalAlternative`; 0 in `gold_sample`) survive a worst-case `i±3σ_i` inclination floor; all 24 carry `rv_used=3`. Point-estimate eccentric Keplerian fits to `890/893` valid epoch RVs yield `6.2σ–183.1σ` discrepancies under published `arg_periastron`. However, RV-summary selection and epoch checks share underlying Gaia measurements, and optimizing native DR4 correlated covariance (`d_M≤3`, `r_p≥2R_*`) drops `7/24` below `3σ` while `11/24` remain `≥5σ` across sampled points.

## 1. Motivation and Data

Purely astrometric `Gaia DR4` `Orbital` (`3,411,353` rows) and `OrbitalAlternative` (`132,616` rows) solutions carry null `semi_amplitude_primary` across `nss_two_body_orbit`. At `P<200 d`, brown-dwarf-mass companions (`20–80 M_Jup`) imply multi-km/s primary RV amplitudes accessible to Gaia's RVS, yet ESA's `dr4-known-issues` page (checked 2026 December 19) lists zero entries for this internal check.

I queried ESA Gaia TAP for `Orbital%` solutions with `P<200 d`, `M_2<0.08 M_sun`, non-null `m2_lower`, and `rv_nb_transits≥15` (346 unique `source_id`s keeping highest `significance`: 115 `Orbital`, 231 `OrbitalAlternative`, including `300151143781106304` `Orbital` `sig=5.0265` and `3436111623648911360` `Orbital` `sig=5.7768`; `nss_masses` yields 1 row per `source_id` for all 24). Because `m2_lower` is ESA's 16th percentile (1σ, not 3σ), the veto applies the minimum `|sin i|` on `[i−3σ_i, i+3σ_i]` (flooring 34 orbits spanning `0°`/`180°`) and flags `rv_chisq_pvalue>0.05`, `rv_time_duration>1.5 P`, `2K_1≥1.5×rv_amplitude_robust`, and `SNR≥5.0`, using exact IAU 2015 `GM_sun=1.3271244×10^20` and `GM_jup=1.2668653×10^17 m^3 s^-2`. All 24 `RvsEpochParametersSingle` Parquet series were streamed from `cdn.gea.esac.esa.int` using full-precision `period` values. I evaluate three point-estimate eccentric Keplerian tiers (exact `(T_0,ω)`/`(T_0,ω+180°)`, published `ω` with floating `T_0`, and free `(T_0,ω)`), a 4×-oversampled floating-mean Lomb–Scargle scan (`P=0.5–200 d`), and a correlated-covariance stress test using DR4's column-major upper-triangle `correlations` vector in **native correlation-scaled coordinates** (`TI_8D` `[ϖ,A,B,F,G,e,P,t_p]` for the 17 non-circular `OrbitalAlternative`, TI↔Campbell Jacobian verified to `7.9×10^-7`; `Campbell_5D_circ_free_phase` for circular `6703413844099729408`; `Campbell_7D`/`5D` for `Orbital`) inside `d_M≤3.0` with `ω↔ω+180°` symmetry and physical periastron cap `r_p≥2R_*` (DR3 `radius_flame` for 22/24; CMD estimates for `HIP 4801` `11.7 R_sun` and `250437691903701760` `0.70 R_sun`). Because `all_source_rvs` and epoch RVs reuse the same Gaia measurements, the two stages are statistically dependent. Code and data are archived at `https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet` (concept DOI `https://doi.org/10.5281/zenodo.25400847`).

## 2. Results

Figure 1 summarizes the 346-orbit census and phase-folded eccentric comparisons for the two strongest anchors:

- **Catalog rates:** Under `m2_lower`, 31/346 (9.0%) flag (`7/115` `Orbital`, `24/231` `OrbitalAlternative`; `5/67` `gaia_exoplanet_candidates`; `7/195` `k1_a0` `strict_sample`). Under `i±3σ_i`, 24/346 (6.9%) survive (`6/115` `Orbital`, `18/231` `OrbitalAlternative`; `3/67` EC; `5/195` `strict_sample`; `0/346` `gold_sample`). All 24 carry `rv_used=3` (RV applied for perspective acceleration `μ_r`).
- **Point-estimate epoch tests:** Across `890/893` valid transits (`0` SB2, `max_phase_gap=0.09–0.30`), point-estimate discrepancies reach `8.0σ–184.9σ` at exact `(T_0,ω/ω+180°)` (`20–21/24≥11σ`), `6.2σ–183.1σ` at published `ω` with floating `T_0` (`16/24≥11σ`), and `≥5.7σ` for `23/24` freeing `(T_0,ω)` (`1630671234001136128`, `e=0.766`, drops to `2.9σ`). The highest 4× Lomb–Scargle peak is `HD 9540` at `P=2.8460513533 d`, `K=161.67 m s^-1`, `Δχ^2=23.1852`, `χ^2_red=1.0229` (approximate analytic exponential single-star `FAP=0.0352`, 24-star `0.5768`; Monte Carlo `0.0497` / `0.5527`).
- **Correlated-covariance robustness:** Varying native DR4 parameters (`TI_8D` `[ϖ,A,B,F,G,e,P,t_p]` for 17 non-circular `OrbitalAlternative`; `Campbell_5D_circ_free_phase` for circular `6703413844099729408`; `Campbell_7D`/`5D` for `Orbital`) inside the correlation-scaled `d_M≤3.0` ellipsoid with `r_p≥2R_*` yields **optimizer upper bounds** on `min Δχ^2`: `11/24` remain `Δχ^2≥25` across all sampled points, `13/24` dip below `25`, and **`7/24` drop below `9` (`<3.0σ`)** via face-on `TI_8D` shifts (`1454399316541848576`: `Δχ^2≤-1.69`, `i=1.9°`; `1538570814298529664`: `≤-5.28`; `531542648596241792`: `≤-1.44`) or eccentric periastron hiding (`3804464717784239488`: `≤-7.82`, `e=0.970`, `r_p=2.00 R_*`; `679518806105902720`: `≤2.38`; `250437691903701760`: `≤2.68`; `TOI-1416`: `≤8.72`, `2.95σ`).
- **Robust anchors (`dr3_neighbourhood` 1:1):** `HD 31560`/`HIP 22907`/`GJ 2037` (`4879850208590379904`, `strict_sample`, `P=1.58 d`, `e=0.231`, `e_max=0.705`): `183.1σ` point-estimate, **`min≤86.1σ` (`Δχ^2≤7,407`) in `TI_8D`** (`DR3 p=0.132`), independently corroborated by HIRES/HARPS (`K≤8.75 m s^-1`, Mulay 2026). `HD 9540`/`HIP 7235` (`5038817840251308288`, `P=4.55 d`, `e=0.662`, `e_max=0.851`): `103.5σ` point-estimate, **`min≤81.6σ` (`Δχ^2≤6,667`) in `TI_8D`** (`DR3 p=0.606`). `HIP 4801` (`2359289449102200192`, `K2/K3III`, `R_*≈11.7 R_sun`): `min≤23.0σ` (`≤531.3`). `HIP 14614` (`31251045334952960`): `min≤16.0σ` (`≤255.5`).
- **DR3 & null control:** Twenty-two of 24 were RV-flat (`p>0.05`) in DR3 (`0/24` DR3 NSS; exceptions `1630671234001136128` `p=0.0047`, `HIP 15255` `p=0.0277`). Quality-flag bits `49, 54, 55` occur in `99/346` baseline orbits (28.6%) vs. `5/24` flagged (20.8%).

![Figure 1: Gaia DR4 346-orbit audit and eccentric Keplerian phase-folds for HD 31560 and HD 9540](../docs/assets/fig1_gaia_dr4_refuted_orbits.png)

*Figure 1 (`matplotlib`, visually inspected). (a) Worst-case `2K_{1,3σ_i}` vs. `rv_amplitude_robust` for 346 unique `Gaia DR4` orbits. (b) Flagged counts by tier (`0/346` in `gold_sample`). (c–d) Real `RvsEpochParametersSingle` epoch RVs vs. published-`ω` eccentric Keplerian curves for `HD 31560` (`61/61`, `183.1σ` point-estimate, `min≤86.1σ` `TI_8D`) and `HD 9540` (`57/57`, `103.5σ` point-estimate, `min≤81.6σ` `TI_8D`).*

## 3. Conclusion

This lightweight RV self-consistency screen flags 24/346 short-period `Gaia DR4` substellar astrometric solutions outside `gold_sample` under point-estimate parameters, while native DR4 covariance stress-testing isolates the `11/24` remaining `≥5σ` across sampled points (`HD 31560`, `HD 9540`, `HIP 4801`, `HIP 14614`) from `7/24` dropping `<3σ` via face-on Thiele–Innes shifts or periastron hiding.

## Acknowledgments & LLM Disclosure

This work uses ESA Gaia data (`https://www.cosmos.esa.int/gaia`) processed by DPAC (funded by national institutions in the Gaia Multilateral Agreement), the NASA Exoplanet Archive, and VizieR (CfA). I thank GPT 6.3 Astra Persistent for the Dec 19, 2026 independent adversarial audit that removed an earlier misattributed `HD 9540` AAT `10.4 m s^-1` citation (actually `HD 17051`) and motivated the correlated-covariance analysis.

**LLM Disclosure (AAS `9 Sep 2026` Policy):** Generative AI assistants (`[insert exact model/tool names & versions]`) assisted under direct supervision with query drafting, debugging, plotting boilerplate, and copy-editing; all retrieval, orbital math, covariance tests, and figure checks executed deterministically on official ESA/NASA files.

## References

- Deeg, H. J., Georgieva, I. Y., Nowak, G., et al. 2023, *A&A*, 677, A12, doi:10.1051/0004-6361/202346370.
- Gaia Collaboration, Brown, A. G. A., Vallenari, A., et al. 2026, *A&A* (accepted), arXiv:2612.06191.
- Mulay, A. 2026, `skydex.org` (2026 Dec 10, `commit 314d71c`), `https://skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`.
