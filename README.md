# gaia-dr4-rv-vet

> **Check if a Gaia DR4 astrometric orbit contradicts its own radial velocities.**  
> *Software that shows its work — zero sign-up live web verifier, deterministic Python CLI, and exact ESA CDN Parquet shard locator.*

[![CI](https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/actions/workflows/ci.yml/badge.svg)](https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25400847.svg)](https://doi.org/10.5281/zenodo.25400847)
[![License: MIT](https://img.shields.io/badge/License-MIT-f1efe9.svg)](LICENSE)
[![Gaia DR4](https://img.shields.io/badge/Data-Gaia%20DR4%20(2026--12--02)-ef4444.svg)](https://www.cosmos.esa.int/gaia)

![Gaia DR4 short-period substellar orbits vs. DR4's own epoch RVs](docs/assets/fig1_gaia_dr4_refuted_orbits.png)

## Why this exists

In **Gaia DR4** (released **December 2, 2026**; Gaia Collaboration, Brown et al. 2026, `arXiv:2612.06191`), purely astrometric `Orbital` (`3,411,353` rows) and `OrbitalAlternative` (`132,616` rows) solutions carry **null `semi_amplitude_primary`** across the entire `nss_two_body_orbit` table. At short orbital periods (`P < 200 d`), brown-dwarf-mass companions (`M₂ ~ 20–80 M_Jup`) require multi-km/s primary radial-velocity (RV) motion potentially detectable by Gaia's Radial Velocity Spectrometer (RVS).

**Headline finding (`v0.1.9`):** *24 catalog solutions exhibit strong discrepancies with Gaia epoch radial velocities under adopted point-estimate orbital parameters; robustness under correlated orbital uncertainty varies.*

Running a 4-condition consistency veto against `gaiadr4.all_source_rvs` across **346 unique** `P < 200 d`, `M₂ < 0.08 M_sun`, `n_rv ≥ 15` orbits (`13,456` RVS summary transits total, keeping highest-significance `Orbital%` solution per `source_id`) flags:

- **31 / 346 (9.0%)** under `m2_lower` masses — **note:** `m2_lower` is ESA's **16th percentile (1σ, not 3σ)** per `gaiadr4.nss_masses` (`7/115` `Orbital`, `24/231` `OrbitalAlternative`; `5/67` `gaia_exoplanet_candidates`; `7/195` `k1_a0 strict_sample`).
- **24 / 346 (6.9%)** surviving a worst-case **`i ± 3σ_i` inclination floor** (`6/115` `Orbital`, `18/231` `OrbitalAlternative`; `3/67` `gaia_exoplanet_candidates`; `5/195` `k1_a0 strict_sample`). **`0 / 346` enter `gold_sample`** due to **double structural non-overlap**: `gold_sample` requires `300 ≤ P < 3000 d` **and** `OrbitalAlternative`-only (`1,760` rows in `nss_two_body_orbit`, `P = 300.37–2990.55 d`, plus `40` in `_supp`; Ségransan et al. 2026, `arXiv:2612.06171`).
- **All `24 / 24` carry `rv_used = 3`** (per ESA DR4 datamodel §25.10.12: `bit0` = RV available, `bit1` = used to correct perspective acceleration `μ_r`). This tracks Gaia's sharp `ϖ ≥ 5.0 mas` (`d ≤ 200 pc`) threshold (`182,016/182,200 = 99.90%` globally on `Orbital`, `P < 200 d`; sample `Orbital` flags `6/62` vs `0/53`, Fisher `p = 0.030`, vanishing once conditioned on `SNR_3σ`: Firth `p_PLRT = 0.885`, `OR = 0.76`; `m2 IS NULL` `0.08 ≤ m2_lower < 0.5` collapses via `rv_err` in `Orbital|bits` and `P` in `OrbitalAlternative` — **not** a causal pipeline bug). Across the 346-star denominator, `ORBITAL_M1 = 212` holds all `24/24` flags (`31/31` nominal), while `134/346` (`38.7%`) are joint/SB1/LIA mass solutions (`ASTROSPECTROSB1_M1 = 67`, `ORBITAL_SB1_M1 = 41`, `ORBITAL_LIA_M1 = 26`, all `rv_variable`, `0` flagged).
- **Statistical-dependence note:** RV-summary selection (`all_source_rvs`, `13,456` transits across `346`) and epoch-RV inspection (`RvsEpochParametersSingle`, `890/893` valid transits covering **only the 24 flagged stars**) reuse the same underlying Gaia RVS measurements.
- **Point-estimate eccentric Keplerian checks** on **890 / 893 valid real `RvsEpochParametersSingle` epoch RVs (24 flagged stars only; `0` SB2)** (`max_phase_gap = 0.09–0.30`; 4×-oversampled Lomb–Scargle peak `HD 9540` at **`P = 2.8460513533 d`**, **`K = 161.67 m/s`**, **`Δχ² = 23.1852`**, **`χ²_red = 1.0229`**, approximate analytic `FAP = 0.0352` / 24-star `0.5768`; MC check `0.0497` / `0.5527`):
  - **Exact DR4 `(T₀, ω)`:** `9.18–184.23σ` (`21/24 ≥ 11σ`)
  - **Exact DR4 `(T₀, ω+180°)`:** `8.00–184.86σ` (`20/24 ≥ 11σ`)
  - **Published DR4 `arg_periastron`, floating `T₀`:** `24/24 ≥ 6.22σ` (`16/24 ≥ 11σ`)
  - **Unconstrained free-`(T₀, ω)`:** `23/24 ≥ 5.65σ` (`14/24 ≥ 11σ`; `1630671234001136128`, `e = 0.766`, drops to `2.86σ`)
- **Correlated-covariance + Roche-cap (`r_p ≥ 2 R_*`) stress test (`data/dr4_24_cov_stress.json`):** Unpacking DR4's exact column-major upper-triangle `correlations` vector in **native correlation-scaled coordinates** (`TI_8D` = `[ϖ, A, B, F, G, e, P, t_p]` for the 17 non-circular `OrbitalAlternative` rows; `Campbell_5D_circ_free_phase` for circular `6703413844099729408`; `Campbell_7D` / `Campbell_5D_circ` for `Orbital`), checking both `ω` and `ω+180°`, and enforcing `r_p ≥ 2 R_*` (DR3 `radius_flame` for 22/24; CMD estimates for `HIP 4801` `11.7 R_sun` and `250437691903701760` `0.70 R_sun`) inside `d_M ≤ 3.0` (reported values are **optimizer upper bounds** on the true global `min Δχ²`, with `best_u_std` saved at **10 decimal places** and forward-replay verified across all 24 stars):
  - **`11 / 24`** remain **`Δχ² ≥ 25` (`≥5.0σ`)** across all sampled points inside `d_M ≤ 3.0` (`HD 31560`: **`Δχ² ≤ 7,436`, `86.2σ`**; `HD 9540`: **`≤ 7,047`, `83.9σ`**; `HIP 4801`: **`≤ 531.3`, `23.0σ`**; `HIP 14614`: **`≤ 255.5`, `16.0σ`**).
  - **`13 / 24`** dip below `Δχ² = 25` (`<5.0σ`), including **`7 / 24` below `Δχ² = 9` (`<3.0σ`)** via **face-on native Thiele–Innes shifts** (`1454399316541848576`: **`Δχ² ≤ -1.69`**, `i=1.9°`, `d_M=2.955`; `1538570814298529664`: **`≤ -5.28`**, `i=5.0°`; `531542648596241792`: **`≤ -1.44`**, `i=2.4°`) or **sparse eccentric periastron hiding** (`3804464717784239488`: **`≤ -7.82`** at `e=0.970`, `r_p=2.00 R_*`, `ω+180°`; `679518806105902720`: **`≤ 2.38`**; `250437691903701760`: **`≤ 2.68`**; `TOI-1416`: **`≤ 8.72`**, `2.95σ`). Note: `e_max_2rstar_nom` is computed at nominal `(a, M₂)`, and two orbits cross the `0.08 M_sun` substellar boundary inside `d_M ≤ 3.0` (`679518806105902720`: `0.08579 M_sun`; `4281151936694232192`: `0.08694 M_sun`). *(All 24 `min Δχ²` values are optimizer upper bounds; full nonlinear MCMC could dip lower.)*
- **Archival ground-based RV checks & external `TOI-1416` confirmation:**
  - **`HD 9540` (`5038817840251308288`):** `Rosenthal+21` (`J/ApJS/255/8/table6`, `34` Keck/HIRES RVs: `11` `k` + `23` `j`, `22.3 yr`) rules out `P=4.55 d`, `K₁,₃σ=7,215.38 m/s` at **`max(|K|+3σ) = 14.62 m/s` (`k/j` OLS, `493.5×` below)** / **`14.52 m/s` (WLS empirical jitter `6.87 m/s`, `496.9×` below)** / **`6.43 m/s` circular** (`72/72` injection-recovery; `j`-only `n=23` slope `-0.994 ± 0.193 m/s/yr`, `r(RV,S)=+0.832`, drops to **`-0.379 ± 0.234 m/s/yr` (`-1.62σ`)** after linear `S`-value decorrelation). ESO `ObsCore` (`0.02°` cone): `17` CORALIE (`1998–2024`), `3` FEROS (`2` `HD9540` `2003-12-12` + `1` `Gl59A` `2004-10-19`), `2` UVES (obs `2026-09-10`, proprietary until `2027-09-10`, `Prog 117.2AZW.001`), plus `1` `PIONIER` visibility (`2019-12-13`, `1'` cone); DACE: **`4` `CORAVEL` RVs** (`3,514 d` span, `err=280–310 m/s`).
  - **`HIP 14614` / `HD 19518` (`31251045334952960`):** `Trifonov+20` (`J/A+A/636/A74/rvbank`, `35` HARPS RVs: `28` `HARPS-03` + `7` `HARPS-15`) rules out `P=29.22 d`, `K₁,₃σ=1,940.21 m/s` at **`8.12 m/s` (post-split fiber offsets + common slope, `238.9×` below)** / **`7.56 m/s` (per-fiber slope, `256.6×`)** / **`26.49 m/s` (no slope, `73.2×`)** with **`72/72` post-split injection-recovery**. **Activity-confound caveat:** `HARPS-03` (`9.10 yr`) RV drift (`+4.242 ± 0.199 m/s/yr`, `+21.3σ`) correlates strongly with `FWHMDRS` (`r=+0.9465`) and `dLW` (`r=+0.7184`; `+0.9089` excl. single `dLW=+36.88` outlier at `BJD 2456558.88`); simultaneous OLS retains **`+2.794 ± 0.356 m/s/yr` (`+7.85σ`, `time+FWHMDRS`)**, **`+3.861 ± 0.246 m/s/yr` (`+15.70σ`, `time+dLW`)**, and **`+2.741 ± 0.385 m/s/yr` (`+7.12σ`, joint)**, whereas sequential 2-step (`RV~FWHMDRS` then `t`) falls to `+0.504 ± 0.258 m/s/yr` (`+1.96σ`, collinearity `r(FWHMDRS,t)=+0.905`). Meanwhile `HARPS-15` (`n=7`, `2.24 yr`) rises **`+6.496 ± 0.762 m/s/yr` (`+8.53σ`)** while `FWHMDRS` (`r=-0.562`) and `dLW` (`r=-0.690`) decline (joint `+8.713 ± 0.932 m/s/yr`, `+9.35σ`). DACE holds `40` RVs (`4` SOPHIE / `1` ELODIE, prior query); ESO `ObsCore` holds `35` public `HARPS` + `4` proprietary HARPS/NIRPS frames (obs `2026-11-05`, release **`2027-11-05`**, `Prog 117.2A94.002`).
  - **`HIP 4801` (`2359289449102200192`):** **`UNCORROBORATED`** on ground RVs (`1` single-epoch `III/252/table8` RV `-26.1 ± 0.7 km/s` + `2` DACE `HARPS15` frames `3.89 d` apart, `wrms = 3.23 m/s`).
  - **`TOI-1416` (`1491634483976350720`):** Independently flagged spurious by Sozzetti et al. (2026, `arXiv:2612.15775`, p. 14) and unrecovered by Richard Atkinson (`@RichardAtCT`, [`skydex.org/gaia-dr4-known-planet-hosts-census`](https://skydex.org/gaia-dr4-known-planet-hosts-census), Dec 15, 2026, `commit 2164fae`, `ΔlnL = 7.7`). Our independent check against `205` published RVs from Deeg et al. (2023, `A&A 677, A12`) recovers an injected `2,389.43 m/s` signal `72/72` times vs. real `|K_MLE| = 2.60–3.16 m/s` (`m₂ < 0.050 M_Jup`, `3σ`).
- **22 / 24 (91.7%)** were already RV-constant (`p > 0.05`) in **Gaia DR3** (`0 / 24` DR3 `nss_two_body_orbit` hits; exceptions `1630671234001136128` `p=0.0047` and `HIP 15255` `p=0.0277`). Per [ESA GDR4 Docs Ch. 21.3](https://gea.esac.esa.int/archive/documentation/GDR4/Catalogue_consolidation/chap_cu9dr3xm/sec_cu9dr3xm_quick_inspection/), **`54,667,271 (3.02%)`** probable DR3→DR4 matches changed `source_id`, so DR3 prefixes are explicitly rejected across CLI and web UI.
- **Frontier 1 extensions & 12/12 stratified false-negative control (`astra_dec20/`, read-only ESA TAP + DuckDB):**
  - **`200 ≤ P < 300 d` slice:** `174` rows / `120` unique (`84` `Orbital`, `90` `OrbitalAlternative`; `142` rows / `103` unique evaluable; `0` in `_supp`) → **`0` nominal and `0` `3σ` flags**.
  - **`gold_sample` (`1,800` unique):** `1,760` main (`1,780` joined rows) + `40` `nss_two_body_orbit_supp` (`20` dual-mass `ORBITAL_M1` + `SB1_M1` stars) → **`0` `3σ` flags** (`1` nominal before `n_rv≥15 & M2<0.08`, `0` after; `0` using nominal `m2`). High-eccentricity example `2701313569081832576` (`e=0.9525`, `P=805.86 d`, `m2=NULL`, `m2_lower=0.07407`) missed its `12.65 d` 50%-peak periastron spike (`0/28` epochs inside 50%, `3/28` inside 20%, `TI_8D ≤ -8.84`).
  - **12/12 stratified unflagged control (`P < 200 d`, 3 per stratum):** `rv_variable` (`3/3` negative `Δχ²`, `-1,895` to `-4,647`); `face_on_unconstrained` (`3/3` `0.0` at `3σ`, incl. `2183253892295409024` `chi2r=4.63`); top-tail `rv_const_unflagged` (**`0/3`** survive native DR4 covariance: `4820737405464238976` `≤0.09`, `6392918086903746176` `≤-10.73` [`R_*=1.00 R_sun` default], `1275250080234270336` `≤-3.88`); `nominal_only`: **`2467805714845323904`** stays **`≤+19.85 (4.46σ)`** across 5-restart DE (`e=0.32885`, `i=161.89°`, `r_p=19.27 R_*`, `d_M=3.0000`, `10`-dp `best_u_std` archived; matches baseline `20.04`), while **`1408047170490549888`** (`k1_strict=true`, missed cond. 3 at `2K₁,₃σ/rv_amp=1.459 < 1.50`) stays **`≤+78.45 (8.86σ)`** across 5-restart high-`e` DE (`e=0.2972`, `i=121.07°`, `r_p=64.98 R_*`, `d_M=3.0000`) — neither hidden by `e≈0.9+`.
- **Shifted-period ground-RV checks & DE covariance note (`astra_dec20/`):** Re-running `HD 9540` (`Rosenthal+21`) and `HIP 14614` (`Trifonov+20`, `DRVmlcnzp`) at covariance-shifted `(P_cov, e_cov, ω_cov)` still rules out both: `HD 9540` `cov_v015` `149.12 m/s` (`80.8×` below `12,045.8 m/s` OLS; `107.7×` w/ `j` `SVal`) and `DE_fixed_m1` `143.58 m/s` (`80.2×` below `11,508.6 m/s` OLS; `103.5×` w/ `j` `SVal`); `HIP 14614` `cov_v015` `55.94 m/s` (`112.1×` below `6,269.2 m/s` joint-activity) and `DE_fixed_m1` `55.64 m/s` (`112.9×` below `6,280.7 m/s`).

*(See [`CHANGELOG.md`](CHANGELOG.md) for the `v0.1.1` self-audit erratum, `v0.1.2` fixes crediting **GPT 6.3 Astra Persistent**'s Dec 19, 2026 automated LLM adversarial audit, `v0.1.3` native DR4 `TI_8D` covariance follow-up, `v0.1.4` DR3/DR4 prefix safety & 10-dp replay verification, `v0.1.5` `252`-region length-7 shard fix, wheel packaging, exact-alias CLI matching & archival ground-RV refutations, `v0.1.6` `web/app.js` correctness fixes, Frontier 1 / 12-star control persistence & ESA Ch. 21.3 / DE footnotes, `v0.1.7` Danby high-`e` Kepler fix, PEP 639 SPDX license migration, upfront CORS/503 UI hint & `2467805714845323904` 5-restart DE receipt, and `v0.1.8` `clearSelectedStar()` stale-chart/receipt fix, exact-bisection test replay & `HD 9540` `DACE`/`PIONIER` metadata update, and `v0.1.9` `GAIASD-1346` closure sync, `rv_used` `d ≤ 200 pc` threshold check, stratified `bits 49,54,55` parity, `ORBITAL_M1` denominator note, `GEODES III` context, `og-image.png` label fixes & `v0.1.8` DOI `10.5281/zenodo.25454739`.)*

### Anchor stars

| Star (`DR4 source_id`) | Solution (`e`, `ω`) | `P` (d) | Pt-est `fixω / ex / free` | Native Cov `min Δχ²` (`≤` opt bound) | Independent Context |
| --- | --- | ---: | --- | --- | --- |
| **HD 31560 / HIP 22907** (`4879850208590379904`, `strict`) | `OrbitalAlt` (`0.231`, `67.0°`) | `1.58` | `183.1 / 184.2 / 176.5σ` | **`≤7,436` (`86.2σ`)** | DR3 `p=0.132`; HIRES `K ≤ 8.75 m/s` / HARPS `≤ 137.71 m/s` (Mulay, Dec 10, 2026) |
| **HD 9540 / HIP 7235** (`5038817840251308288`) | `OrbitalAlt` (`0.662`, `7.3°`) | `4.55` | `103.5 / 174.9 / 100.0σ` | **`≤7,047` (`83.9σ`)** | DR3 `p=0.606`; `Rosenthal+21` `34` HIRES RVs `≤14.62 m/s` (`493×` below) *(AAT `10.4 m/s` removed in `v0.1.2`; belongs to `HD 17051`)* |
| **HIP 4801** (`2359289449102200192`, `K2/K3III`) | `Orbital` (`0.361`, `280.5°`) | `51.32` | `33.2 / 40.8 / 31.2σ` | **`≤531.3` (`23.0σ`)** | **`UNCORROBORATED`** on ground RVs (1 `III/252` + 2 `HARPS15` `3.89 d`); DR3 `p=0.602` (`R_* ≈ 11.7 R_sun`) |
| **HIP 14614** (`31251045334952960`) | `Orbital` (`0.235`, `128.0°`) | `29.22` | `39.1 / 44.0 / 36.6σ` | **`≤255.5` (`16.0σ`)** | DR3 `p=0.201`; `Trifonov+20` `35` HARPS RVs `≤8.12 m/s` (`239×`, `FWHMDRS` caveat) |
| **TOI-1416 / HIP 70705** (`1491634483976350720`, `EC`) | `Orbital` (`0.359`, `325.5°`) | `12.50` | `18.6 / 19.4 / 17.2σ` | **`≤8.72` (`2.95σ`)** | Spurious (Sozzetti+26 p. 14; `@RichardAtCT` `ΔlnL=7.7`); Deeg+23 `205` RVs: `|K_MLE|=2.60–3.16 m/s` |
| **DR4 `3804464717784239488`** (periastron-hiding showcase) | `OrbitalAlt` (`0.411`, `32.8°`) | `52.44` | `9.5 / 21.5 / 8.1σ` | **`≤-7.82` (`<1σ`)** | `e=0.970`, `r_p=2.00 R_*`, `ω+180°` twin |
| **DR4 `1454399316541848576`** (TI face-on showcase) | `OrbitalAlt` (`0.372`, `198.9°`) | `7.55` | `14.3 / 18.4 / 12.5σ` | **`≤-1.69` (`<1σ`)** | `i=1.9°`, `r_p=10.5 R_*`, `d_M=2.955` in native `TI_8D` |

*(Tightened nonlinear DE upper bounds from `astra_dec20/frontier2_nonlinear_results.json` — `HD 9540`: **`≤6,164.84 (78.5σ)`** fixed-`m1` [`joint_m1`: `≤6,169.01 / 78.5σ`]; `HIP 4801`: `≤530.24 / 23.0σ`; `HIP 14614`: `≤255.33 / 16.0σ`; `300151143781106304`: `≤27.12 / 5.21σ` `joint_m1` [`27.22 / 5.22σ` `fixed_m1`]; `3436111623648911360`: `≤32.34 / 5.69σ`. Because `frontier2_nonlinear_results.json` does not archive `best_u_std`, `data/dr4_24_cov_stress.json` intentionally retains `v0.1.5`'s verified 10-dp replayable `best_u_std` [`HD 9540 ≤7,047.10 / 83.9σ`] rather than fabricating coordinates.)*

*(As of December 23, 2026: **0 hits** on ESA's `dr4-known-issues` page [`37` entries] for this catalog-wide check; ESA Helpdesk ticket `GAIASD-1346` closed Dec 21, 2026 — classed under documented caveats [triples, twins, or spurious/aliased orbits; GDR4 Ch. 11.2.5, 11.3.1, 11.3.5], noting non-Gaia data lies outside DPAC's remit.)*

## Cracking ESA's Parquet CDN Sharding (No DataLink Timeouts!)

Across all `2,160` shards (`1,788` regions) under `https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/`, the partition key encodes:

- `region[0]`: hex HEALPix base pixel `'0'..'B'` (`source_id >> 59`)
- `region[1:]`: nested base-4 quadtree digits `'0'..'3'` (`shift = 59 - 2 * (len(region) - 1)`)

This repository ships the full `1,788`-region lookup (`data/cdn_region_map.json`, mirrored inside `src/gaia_dr4_rv_vet/data/` via `importlib.resources` for clean wheel installs; lengths `3..7`, fixing `v0.1.4`'s length-6 cap that missed `252 / 2,160` length-7 shards!) so you can stream **any single star's epoch RVs via DuckDB HTTP Range requests** without downloading terabytes. `normalize_dr4_source_id()` (Python, CLI, and JS) strips leading `Gaia DR4 ` prefixes and **explicitly rejects `Gaia DR3 ` IDs**, because cross-matching requires `gaiadr4.dr3_neighbourhood`. CLI `check` matches exact `source_id`, alias, or slash-separated token before rejecting ambiguous partial prefixes (e.g., `"HD 95"`).

## Quickstart

### Option A: Install the release wheel directly (no clone required)

```bash
pip install https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/releases/download/v0.1.9/gaia_dr4_rv_vet-0.1.9-py3-none-any.whl

# Optional DuckDB streaming extra for live ESA CDN Parquet queries
pip install "gaia-dr4-rv-vet[stream] @ https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/releases/download/v0.1.9/gaia_dr4_rv_vet-0.1.9-py3-none-any.whl"
```

### Option B: Run from source (bash / macOS / Linux & Windows PowerShell)

```bash
git clone https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet.git
cd gaia-dr4-rv-vet

# Run deterministic regression tests (Python unittest + 24-star 10-dp replay + Node checks)
python -m unittest discover -s tests -v

# Check the 346/31/24 summary, a single star, or generate DuckDB SQL (bash / macOS / Linux)
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli audit
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli check "HD 31560"
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli shard "Gaia DR4 4879850208590379904" --sql

# Optional: stream live epoch RVs straight from ESA's Parquet CDN
pip install duckdb
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli epochs 4879850208590379904

# Run the zero-signup web verifier locally
python -m http.server -d web 8080
```

**Windows PowerShell:**

```powershell
$env:PYTHONPATH = "src"
python -m gaia_dr4_rv_vet.cli audit
python -m gaia_dr4_rv_vet.cli check "HD 31560"
python -m gaia_dr4_rv_vet.cli shard "Gaia DR4 4879850208590379904" --sql
```

**Live deployment:** [`https://gaia-dr4-rv-vet.vercel.app`](https://gaia-dr4-rv-vet.vercel.app) (`vercel.json` serves `web/` with strict `CSP`, `nosniff`, and `DENY` headers). Note: `gea.esac.esa.int` omits browser `Access-Control-Allow-Origin` headers for this origin (and can return HTTP `503` post-DR4), so use the CLI / DuckDB SQL for unbundled live stars.

## What We Killed or Corrected (Explicit Boundaries)

Every flashy lead or prior error that failed audit is documented in `data/killed_hypotheses.json`:

- **`HD 9540` AAT `10.4 m/s` corroboration** (`v0.1.0–v0.1.1`) → misattributed from `2006MNRAS.372..163J` p. 171 (`10.4 m/s` belongs to `HD 17051 / ι Hor`). Removed in `v0.1.2`.
- **Universal `"≥6.2σ refuted"` wording** (`v0.1.1`) → `m2_lower` is 16th percentile (`1σ`), and native DR4 correlated covariance (`TI_8D` / `Campbell_7D` / `5D`) lets `7/24` drop `<3σ` (`13/24 < 5σ`) via face-on TI shifts or sparse eccentric periastron hiding.
- **`v0.1.3` `best_u_std` test-coverage wording** → corrected in `v0.1.4`: `v0.1.3` only checked key presence + scalar `best_dm <= 3.005`; `v0.1.4` saves 10-dp `best_u_std` and executes a full 24-star forward-replay test.
- **`Korpezhe tan-...-AI` corroboration** → withdrawn in `v0.1.2` (`local50 = 178/10,031 = 0.0177` **[unarchived / pre-repo computed; hardcoded in `scripts/build_bundle.py:254,281,282`, raw generator script absent]**, `0/3` pixel overlap).
- **2 Chandra `500 s` "fast X-ray transients"** (`M33`, `NGC 253`) → 1-pixel, 6-consecutive-frame, `grade=6` monotonic-decay cosmic-ray afterglows.
- **`Gaia-BHOI-072` "2019 X-ray turn-off"** → target sat off-chip (`min_dist = 61.7″`).
- **`flags` bits `49, 54, 55`** (`0xc2000000000000`) → split by `solution_type`: `99/115` (`86.1%`) `Orbital` (`5/6` flagged vs `94/109` unflagged) vs `0/231` `OrbitalAlternative` (`bit 40`: `1/18` flagged vs `13/213` unflagged — not diagnostic).
- **`Magellan F-BIDR` `max DN = 251` spike** → 4-byte VAX line prefixes parsed as pixels (dropped to `99` after stripping).
- **`Korpezhe` 7 fainter omitted plumes** → `0 px > 3σ` in real NASA `EMIT` GeoTIFFs (`1.04–2.60σ`, below the `280.1 ppm·m` floor).

## Companion Audits (`docs/assets/`)

- **`Gaia-14 AB b` (NASA ticket `EASD-3472`)**: NASA Exoplanet Archive `pscomppars` stores the photocentre semi-major axis (`0.0336 AU`; photocentre `0.03408 AU`) instead of the relative orbit (`M_A` alone `0.987 M_sun` = **`2.37308 AU`**, `M_A + M_p` = **`2.38853 AU`**, 3-mass = **`2.62861 AU`**). Public HTML `science.nasa.gov/exoplanet-catalog/gaia-14-ab-b/` states `"is 0.0336 AU from its star"`; `1,744 K` appears on `pscomppars`, not the public HTML page.
- **Quarantined non-Gaia companion note — `Korpezhe EMIT × Tanager-1` (`Δt = 5.17 min`)**: see [`docs/assets/fig2_korpezhe_emit_real_pixels.png`](docs/assets/fig2_korpezhe_emit_real_pixels.png) (quarantine banner stamped). Processing-review candidate only (not an official omission): `tan-...-C` (`681.86 ± 128.35 kg/h`, `local50 = 57/10,080 = 0.0057`, **unarchived / pre-repo computed; raw generator script absent**); `AI` withdrawn.
- **`NGC 253` `2CXO J004734.2-251703`**: `ObsID 20343` (`19`-bin `χ²=234.90 → p=9.46×10⁻⁴⁰`, `p_binom=3.94×10⁻²³`, `p_fwer=1.81×10⁻¹³`) unlinked from all 4 `CSC 2.2` stacks (`vi_intra = 2`).

## Acknowledgments, Prior-Art Credit & LLM Disclosure

This work has made use of data from the European Space Agency (ESA) mission Gaia (`https://www.cosmos.esa.int/gaia`), processed by the Gaia Data Processing and Analysis Consortium (DPAC, `https://www.cosmos.esa.int/web/gaia/dpac/consortium`). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement.

- **Prior-art & literature credit**:
  - Ajinkya Mulay (`@thehimalayanleo`, `macrogrants/skydex`, [`skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`](https://skydex.org/gaia-dr4-bdasoi-00278-00101-refuted), Dec 10, 2026, `commit 314d71c`) independently refuted `HD 31560` / `GJ 2037` (`Gaia-BDASOI-00278`) using ground-based RVs (`HIRES K ≤ 8.75 m/s`, `HARPS ≤ 137.71 m/s`).
  - Richard Atkinson (`@RichardAtCT`, `macrogrants/skydex`, [`skydex.org/gaia-dr4-known-planet-hosts-census`](https://skydex.org/gaia-dr4-known-planet-hosts-census), Dec 15, 2026, `commit 2164fae`) did not recover `TOI-1416`'s 12.5 d Gaia DR4 orbit (`ΔlnL = 7.7`).
  - Rosenthal et al. (2021, *ApJS* 255, 8, `J/ApJS/255/8`) — `34` Keck/HIRES RVs for `HD 9540`.
  - Trifonov et al. (2020, *A&A* 636, A74, `J/A+A/636/A74`) — `35` HARPS RVBank RVs for `HIP 14614` (`HD 19518`).
  - Gaia Collaboration, Ségransan et al. (2026, `arXiv:2612.06171`) — `gold_sample` definition (`300 ≤ P < 3000 d`, `OrbitalAlternative`-only) and `Gaia-14 AB b` discovery paper.
  - Gaia Collaboration, Sozzetti et al. (2026, `arXiv:2612.15775`, p. 14) — Gaia DR4 Exoplanet Candidate Catalogue (independently flagging `TOI-1416` as spurious).
  - Deeg et al. (2023, *A&A* 677, A12) — `205` published RVs for `TOI-1416`.
- **Automated LLM adversarial audit (`v0.1.2`, not a human reviewer)**: GPT 6.3 Astra Persistent (Dec 19, 2026) identified the misattributed `HD 9540` AAT `10.4 m/s`, IEEE-754 JS `source_id` rounding, correlated-covariance periastron hiding, `m2_lower` 16th-percentile definition, dual-solution provenance, `K₁` constant mismatch, `period_d` rounding, LS FAP approximation, `EMIT` `AI` withdrawal, and `Gaia-14 AB b` `M_A` alone scale.

**LLM Disclosure**: Generative AI coding and writing assistants were used under direct author supervision solely for script drafting, UI scaffolding, plotting boilerplate, copy-editing, and the automated LLM adversarial audit credited above. All astronomical retrieval, Keplerian calculations, DuckDB Parquet SQL generation, forward-replay regression tests, and figure inspections were executed deterministically on official ESA and NASA files, and the author assumes full responsibility for all contents.

## License

[MIT](LICENSE) · Author: [Kartik Hulmukh](https://kartik24hulmukh.github.io/) (ORCID: [`0009-0005-8991-2245`](https://orcid.org/0009-0005-8991-2245)) · *"Software that shows its work."* · Concept DOI: [`10.5281/zenodo.25400847`](https://doi.org/10.5281/zenodo.25400847)
