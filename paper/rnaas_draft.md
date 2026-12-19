# Internal Radial-Velocity Vetting Refutes 24 Short-Period Substellar Astrometric Orbits in Gaia DR4 Using DR4's Own Epoch RVs

*Submission-ready draft for **Research Notes of the AAS (RNAAS)** — hold until submissions reopen in **January 2027** (paused 2026 Dec 18). `$0` APC, CC-BY 4.0. Fill `[Author Email]`, `[ORCID]`, and exact AI tool/version before uploading.*

- **Author**: Kartik Hulmukh (`Independent / Rajiv Gandhi Institute of Technology, Mumbai`; `[ORCID]`; `[Author Email]`)
- **Limits check**: `≤150`-word abstract, `≤1,500` total words, **1 figure** (`../docs/assets/fig1_gaia_dr4_refuted_orbits.png`), **0 tables**, no line numbers.

## Abstract

Cross-checking `Gaia DR4` astrometric orbits against `Gaia DR4`'s own `all_source_rvs` summaries and `RvsEpochParametersSingle` epoch radial velocities (RVs) exposes 24–31 contradictory short-period (`P < 200 d`), substellar (`M_2 < 0.08 M_sun`) `Orbital` and `OrbitalAlternative` solutions. Among 346 unique sources with `≥15` RVS transits, 31 (9.0%) violate RV constancy under conservative `m2_lower` masses; 24 (6.9%: 6 `Orbital`, 18 `OrbitalAlternative`) survive a worst-case `i ± 3σ_i` inclination floor, including 3 `gaia_exoplanet_candidates` (`TOI-1416`, `Gaia-ASOI-06699`, `Gaia-ASOI-07053`) and 5 `k1_a0` `strict_sample` solutions. All 24 carry `rv_used = 3` (RV available and used for perspective acceleration). Fitting eccentric Keplerian orbits to `890/893` valid real DR4 epoch RVs (`0` SB2) rejects all 24 at **`6.2σ–183.1σ`** under published DR4 `arg_periastron` (`8.0σ–184.8σ` at exact `T_0, ω`; `23/24 ≥ 5.7σ` unconstrained free-`ω`), led by `HD 31560` and `HD 9540`. Twenty-two of 24 were already RV-flat in `Gaia DR3`, and zero of 346 enter `gold_sample`.

## 1. Motivation and Data

Purely astrometric `Gaia DR4` `Orbital` (`3,411,353` rows) and `OrbitalAlternative` (`132,616` rows) solutions carry null `semi_amplitude_primary` values across the entire `nss_two_body_orbit` table (only `AstroSpectroSB1`, `SB1`, and `SB2` fit spectroscopic `K_1`). At `P < 200 d`, brown-dwarf-mass companions (`M_2 ~ 20–80 M_Jup`) require multi-km/s primary RV semi-amplitudes easily resolved by Gaia's Radial Velocity Spectrometer (RVS). Yet ESA's `dr4-known-issues` page (checked 2026 December 19; all 35 entries dated December 2) lists zero entries for this contradiction.

I queried ESA Gaia TAP for all `Orbital%` solutions with `P < 200 d`, `M_2 < 0.08 M_sun`, non-null `m2_lower`, and `rv_nb_transits ≥ 15` (431 rows, 346 unique `source_id`s keeping highest `significance`: 115 `Orbital`, 231 `OrbitalAlternative`). Using the minimum `|sin i|` on `[i − 3σ_i, i + 3σ_i]` (flooring `K_{1,3σ} = 0` for 34 orbits spanning `0°`/`180°`), a candidate is flagged when `rv_chisq_pvalue > 0.05`, `rv_time_duration > 1.5 P`, `2K_1 ≥ 1.5 × rv_amplitude_robust`, and expected SNR `≥ 5.0`. To bypass `DataLink` load and the documented `has_epoch_rv` bug (all 24 survivors satisfy `external_apparent_grvs < 14`), I streamed all 24 `RvsEpochParametersSingle` Parquet time series directly from `cdn.gea.esac.esa.int` (`region=` hex base pixel `0`–`B` plus base-4 quadtree prefix) and evaluated three eccentric Keplerian tests at `K = K_{1,3σ}` using the published `arg_periastron` and `t_periastron` columns: (A) exact catalog `(T_0, ω)` and `(T_0, ω+180°)`, (B) published `ω` with floating `T_0`, and (C) adversarial unconstrained free-`(T_0, ω)`. I also ran 4×-oversampled (`Δf = 1 / 4T`) floating-mean Lomb–Scargle scans over `P = 0.5–200 d`. Code, verification tables, and a live checker are archived at `https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet` (concept DOI `https://doi.org/10.5281/zenodo.25400847`).

## 2. Results

Figure 1 summarizes the 346-orbit census and phase-folded eccentric Keplerian comparisons for the two strongest anchors:

- **Catalog rates:** Under nominal `m2_lower`, 31/346 (9.0%) fail (`7/115` `Orbital`, `24/231` `OrbitalAlternative`; `5/67` `gaia_exoplanet_candidates`; `7/195` `k1_a0` `strict_sample`). Under worst-case `i ± 3σ_i`, **24/346 (6.9%) survive** (`6/115` `Orbital`, 5.2%; `18/231` `OrbitalAlternative`, 7.8%; `3/67` `gaia_exoplanet_candidates`, 4.5%; `5/195` `strict_sample`, 2.6%), spanning `P = 1.58–91.69 d` and `significance = 3.86–9.72`. Zero of all 346 enter `gold_sample=true`. All 24 survivors carry `rv_used = 3`, indicating Gaia's astrometric pipeline both had an RV available (`bit0`) and applied it to correct perspective acceleration `μ_r` (`bit1`).
- **Epoch-level refutation:** Across `890/893` valid transits (`99.7%`, `0` SB2, `max_phase_gap = 0.09–0.30`), every orbit is rejected at `8.0σ–184.8σ` at exact `(T_0, ω / ω+180°)` (`20–21/24 ≥ 11σ`) and at `6.2σ–183.1σ` using published `arg_periastron` with floating `T_0` (`16/24 ≥ 11σ`). Even ignoring `ω` entirely in an unconstrained free-`(T_0, ω)` grid, `23/24` remain rejected at `5.7σ–176.5σ` (`14/24 ≥ 11σ`); only `1630671234001136128` (`e = 0.766`, `P = 91.69 d`, `ω = 72.0° ± 7.4°`, `DR3 p = 0.0047`) drops to `2.9σ` if `ω` is freed away from DR4's value (versus `9.6σ` at `ω = 72.0°`, `8.96–9.65σ` across `e ± 1σ, ω ± 1σ`). The 4×-oversampled Lomb–Scargle peak across all 24 stars is `Δχ² = 23.19` (`HD 9540` at `2.8461 d`, `K = 160.4 m s^-1`, single-star `FAP = 0.035`, 24-star `FAP = 0.577`).
- **Bright anchors (`dr3_neighbourhood` 10/10 1:1; Hipparcos via CfA VizieR):** `HD 31560`/`HIP 22907`/`GJ 2037` (`DR4 4879850208590379904`, `strict_sample=true`, `P = 1.58 d`, `e = 0.231`, `ω = 67.0°`): `61/61` epochs give `K = 11 ± 36 m s^-1` → **`183.1σ` fixed-`ω`** (`184.2σ` exact, `176.5σ` free-`ω`), `DR3 p = 0.132`, independently corroborated by HIRES/HARPS (`K ≤ 8.75 m s^-1` HIRES, Mulay 2026). `HD 9540`/`HIP 7235` (`DR4 5038817840251308288`, `P = 4.55 d`, `e = 0.662`, `ω = 7.3°`): `57/57` epochs give `-120 ± 71 m s^-1` → **`103.5σ` fixed-`ω`** (`174.9σ` exact, `100.0σ` free-`ω`), `DR3 p = 0.606`, AAT `10.4 m s^-1` RMS (Jenkins et al. 2006; Butler et al. 2001). `HIP 14614` (`31251045334952960`, `Orbital`): **`39.1σ` fixed-`ω`**. `HIP 4801` (`2359289449102200192`, `K2/K3III`, `Orbital`): **`33.2σ` fixed-`ω`**. `TOI-1416`/`HIP 70705` (`1491634483976350720`, `Orbital`, EC): **`18.6σ` fixed-`ω`**, matching HARPS-N `1.07 d` super-Earth `K = 2.52 m s^-1` (Deeg et al. 2023).
- **Two-release consistency & null controls:** All 24 match `Gaia DR3` (`0/24` DR3 NSS; `22/24` flat `p > 0.05`, exceptions `1630671234001136128` `p = 0.0047` and `HIP 15255` `p = 0.0277`). Flags bits `49, 54, 55` occur in `99/346` baseline orbits (28.6%) vs. `5/24` outliers (20.8%).

![Figure 1: Gaia DR4 346-orbit audit and eccentric Keplerian phase-folds for HD 31560 and HD 9540](../docs/assets/fig1_gaia_dr4_refuted_orbits.png)

*Figure 1 (generated with `matplotlib`, verified visually by the author). (a) Worst-case `2K_{1,3σ}` vs. `rv_amplitude_robust` for 346 unique `Gaia DR4` orbits. (b) Flagged counts and fractions by tier (`0/346` enter `gold_sample`). (c–d) Real `RvsEpochParametersSingle` epoch RVs compared with published-`ω` eccentric Keplerian curves for `HD 31560` (`n = 61/61`, `183.1σ`) and `HD 9540` (`n = 57/57`, `e = 0.662`, `103.5σ`).*

## 3. Conclusion

This four-line `all_source_rvs` consistency filter removes `7%–9%` of short-period `Gaia DR4` substellar astrometric candidates outside `gold_sample`, every one refuted at `≥6.2σ` under DR4's published `arg_periastron` by Gaia's own epoch RVs (`rv_used = 3`).

## Acknowledgments & LLM Disclosure

This work has made use of data from the European Space Agency (ESA) mission Gaia (`https://www.cosmos.esa.int/gaia`), processed by the Gaia Data Processing and Analysis Consortium (DPAC, `https://www.cosmos.esa.int/web/gaia/dpac/consortium`). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement. This research also used the NASA Exoplanet Archive (Caltech/IPAC) and VizieR (CfA mirror).

**LLM Disclosure (AAS `9 Sep 2026` Policy):** Generative AI coding and writing assistants (`[insert exact model/tool names & versions]`) were used under direct author supervision solely to assist with Python/DuckDB query drafting, debugging, plotting boilerplate, and copy-editing. All astronomical data retrieval, Keplerian calculations, periodograms, and figure checks were executed deterministically on official ESA Gaia and NASA archive files, and all references and numerical claims were independently verified by the author, who assumes full responsibility for this manuscript.

## References

- Butler, R. P., Tinney, C. G., Marcy, G. W., et al. 2001, *ApJ*, 555, 410–417, doi:10.1086/321467.
- Deeg, H. J., Georgieva, I. Y., Nowak, G., et al. 2023, *A&A*, 677, A12, arXiv:2305.18542, doi:10.1051/0004-6361/202346370.
- Gaia Collaboration, Brown, A. G. A., Vallenari, A., et al. 2026, *Gaia Data Release 4. Content and Properties*, *A&A* (accepted), arXiv:2612.06191, doi:10.48550/arXiv.2612.06191.
- Jenkins, J. S., Jones, H. R. A., Tinney, C. G., et al. 2006, *MNRAS*, 372, 163–173, doi:10.1111/j.1365-2966.2006.10811.x.
- Mulay, A. 2026, *Gaia DR4's two shortest-period brown dwarf candidates are not there*, `skydex.org` (posted 2026 Dec 10, `commit 314d71c`), `https://skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`.
