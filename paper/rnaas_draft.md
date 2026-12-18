# Internal Radial-Velocity Vetting Refutes 24 Short-Period Substellar Astrometric Orbits in Gaia DR4 Using DR4's Own Epoch RVs

*Submission-ready draft for **Research Notes of the AAS (RNAAS)** — hold until submissions reopen in **January 2027** (paused 2026 Dec 18). `$0` APC, CC-BY 4.0. Fill `[Author Email]`, `[ORCID]`, and exact AI tool/version before uploading.*

- **Author**: Kartik Hulmukh (`Independent / Rajiv Gandhi Institute of Technology, Mumbai`; `[ORCID]`; `[Author Email]`)
- **Limits check**: `≤150`-word abstract, `≤1,500` total words, **1 figure** (`../docs/assets/fig1_gaia_dr4_refuted_orbits.png`), **0 tables**, no line numbers.

## Abstract

Cross-checking `Gaia DR4` astrometric orbits against `Gaia DR4`'s own `all_source_rvs` summaries and `RvsEpochParametersSingle` epoch radial velocities (RVs) exposes 24–31 contradictory short-period (`P < 200 d`), substellar (`M_2 < 0.08 M_sun`) `Orbital` and `OrbitalAlternative` solutions. Among 346 unique sources with `≥15` RVS transits, 31 (9.0%) violate RV constancy under conservative `m2_lower` masses; 24 (6.9%: 6 `Orbital`, 18 `OrbitalAlternative`) survive a worst-case `i ± 3σ_i` inclination floor, including 3 `gaia_exoplanet_candidates` (`TOI-1416`, `Gaia-ASOI-06699`, `Gaia-ASOI-07053`) and 5 `k1_a0` `strict_sample` solutions. Streaming all 24 epoch-RV series directly from ESA's Parquet archive (`890/893` valid transits, `0` SB2) rejects every single orbit at **`7.5σ–225.7σ`** with complete phase coverage (`max gap 0.09–0.30`), led by **`HD 9540`** (`225.7σ`) and **`HD 31560`** (`192.0σ`). Twenty-two of 24 were already RV-flat in `Gaia DR3`, and zero of 346 enter `gold_sample`.

## 1. Motivation and Data

Purely astrometric `Gaia DR4` `Orbital` (`3,411,353` rows) and `OrbitalAlternative` (`132,616` rows) solutions carry null `semi_amplitude_primary` values across the entire `nss_two_body_orbit` table (only `AstroSpectroSB1`, `SB1`, and `SB2` fit spectroscopic `K_1`). At `P < 200 d`, brown-dwarf-mass companions (`M_2 ~ 20–80 M_Jup`) require multi-km/s primary RV semi-amplitudes easily resolved by Gaia's Radial Velocity Spectrometer (RVS). Yet ESA's `dr4-known-issues` page (checked 2026 December 19) lists zero entries for this contradiction.

I queried ESA Gaia TAP for all `Orbital%` solutions with `P < 200 d`, `M_2 < 0.08 M_sun`, non-null `m2_lower`, and `rv_nb_transits ≥ 15` (431 rows, 346 unique `source_id`s keeping highest `significance`: 115 `Orbital`, 231 `OrbitalAlternative`). Using the minimum `|sin i|` on `[i − 3σ_i, i + 3σ_i]` (flooring `K_{1,3σ} = 0` for 34 orbits spanning `0°`/`180°`), a candidate is flagged when `rv_chisq_pvalue > 0.05`, `rv_time_duration > 1.5 P`, `2K_1 ≥ 1.5 × rv_amplitude_robust`, and expected SNR `≥ 5.0`. To bypass `DataLink` load and the documented `has_epoch_rv` bug (all 24 survivors satisfy `external_apparent_grvs < 14`), I streamed all 24 `RvsEpochParametersSingle` Parquet time series directly from `cdn.gea.esac.esa.int` (`region=` hex base pixel `0`–`B` plus base-4 quadtree prefix) and fitted weighted free-phase sinusoids `γ + A cos(2πt/P) + B sin(2πt/P)` plus 4,000-frequency Lomb–Scargle scans (`P = 0.5–200 d`). Code, verification tables, and a live checker are archived at `https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet` (`https://doi.org/10.5281/zenodo.25400848`).

## 2. Results

Figure 1 summarizes the 346-orbit census and phase-folded real DR4 epoch RVs for the two strongest anchors:

- **Catalog rates:** Under nominal `m2_lower`, 31/346 (9.0%) fail (`7/115` `Orbital`, `24/231` `OrbitalAlternative`; `5/67` `gaia_exoplanet_candidates`; `7/195` `k1_a0` `strict_sample`). Under worst-case `i ± 3σ_i`, **24/346 (6.9%) survive** (`6/115` `Orbital`, 5.2%; `18/231` `OrbitalAlternative`, 7.8%; `3/67` `gaia_exoplanet_candidates`, 4.5%; `5/195` `strict_sample`, 2.6%), spanning `P = 1.58–91.69 d` and `significance = 3.86–9.72`. Zero of all 346 enter `gold_sample=true`.
- **Epoch-level refutation (`24/24`):** Across `890/893` valid transits (`99.7%`, `0` SB2), all 24 orbits are ruled out at `7.5σ–225.7σ` (`21/24 ≥ 11.0σ`), with `max_phase_gap = 0.09–0.30` and `max Lomb–Scargle Δχ² = 17.8` across `[0.5, 200] d`. Epoch `p_const` reproduces `all_source_rvs.rv_chisq_pvalue` to three decimal places (`0.109–0.995`).
- **Bright anchors (`dr3_neighbourhood` 10/10 1:1; Hipparcos via CfA VizieR):** `HD 9540`/`HIP 7235` (`DR4 5038817840251308288`, `P = 4.55 d`, `K_{1,3σ} = 7,216 m s^-1`): `57/57` DR4 epochs yield `61 ± 32 m s^-1` (`3σ` UL `156`, **`225.7σ`**), `DR3` flat (`p = 0.606`), AAT `10.4 m s^-1` RMS (Jenkins et al. 2006; Butler et al. 2001). `HD 31560`/`HIP 22907`/`GJ 2037` (`DR4 4879850208590379904`, `strict_sample=true`, `P = 1.58 d`, `6,552 m s^-1`): `61/61` epochs give `12 ± 34 m s^-1` (**`192.0σ`**), `DR3` flat (`p = 0.132`), matching independent HIRES/HARPS refutation (`K ≤ 8.8 m s^-1`, `skydex/findings`, Dec 2026). `HIP 14614` (`31251045334952960`, `Orbital`, `P = 29.22 d`): `48/48` → **`42.0σ`**. `HIP 4801` (`2359289449102200192`, `K2/K3III`, `Orbital`, `P = 51.32 d`): `38/38` → **`37.4σ`**. `TOI-1416`/`HIP 70705` (`1491634483976350720`, `Orbital`, EC, `P = 12.50 d`): `40/40` → **`20.1σ`**, matching HARPS-N `1.07 d` super-Earth `K = 2.52 m s^-1` (Deeg et al. 2023).
- **Two-release consistency & null controls:** All 24 match `Gaia DR3` (`0/24` DR3 NSS; `22/24` already flat `p > 0.05`). Flags bits `49, 54, 55` occur in `99/346` baseline orbits (28.6%) vs. `5/24` outliers (20.8%).

*Figure 1 (generated with `matplotlib`, verified visually by the author). (a) Worst-case `2K_{1,3σ}` vs. `rv_amplitude_robust` for 346 unique `Gaia DR4` orbits. (b) Flagged counts and fractions by tier (`0/346` enter `gold_sample`). (c–d) Real `RvsEpochParametersSingle` epoch RVs phase-folded for `HD 9540` (`n = 57/57`, `225.7σ`) and `HD 31560` (`n = 61/61`, `192.0σ`).*

## 3. Conclusion

This four-line `all_source_rvs` consistency filter removes `7%–9%` of short-period `Gaia DR4` substellar astrometric candidates outside `gold_sample`, every one already refuted at `≥7.5σ` by Gaia's own epoch RVs.

## Acknowledgments & LLM Disclosure

This work has made use of data from the European Space Agency (ESA) mission Gaia (`https://www.cosmos.esa.int/gaia`), processed by the Gaia Data Processing and Analysis Consortium (DPAC, `https://www.cosmos.esa.int/web/gaia/dpac/consortium`). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement. This research also used the NASA Exoplanet Archive (Caltech/IPAC) and VizieR (CfA mirror).

**LLM Disclosure (AAS `9 Sep 2026` Policy):** Generative AI coding and writing assistants (`[insert exact model/tool names & versions]`) were used under direct author supervision solely to assist with Python/DuckDB query drafting, debugging, plotting boilerplate, and copy-editing. All astronomical data retrieval, Keplerian calculations, weighted sinusoid fits, and figure checks were executed deterministically on official ESA Gaia and NASA archive files, and all references and numerical claims were independently verified by the author, who assumes full responsibility for this manuscript.

## References

- Butler, R. P., Tinney, C. G., Marcy, G. W., et al. 2001, *ApJ*, 555, 410.
- Deeg, H. J., Georgieva, I. Y., Nowak, G., et al. 2023, *A&A*, 677, A12.
- Gaia Collaboration, Brown, A. G. A., et al. 2026, *Gaia Data Release 4. Content and Properties*, *A&A*.
- Jenkins, J. S., Jones, H. R. A., Tinney, C. G., et al. 2006, *MNRAS*, 372, 163.
- Concurrent note: `skydex/findings` (Dec 2026, `github.com/skydex/findings`).
