# gaia-dr4-rv-vet

> **Check if a Gaia DR4 astrometric orbit contradicts its own radial velocities.**  
> *Software that shows its work — zero sign-up live web verifier, deterministic Python CLI, and exact ESA CDN Parquet shard locator.*

[![CI](https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/actions/workflows/ci.yml/badge.svg)](https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25400847.svg)](https://doi.org/10.5281/zenodo.25400847)
[![License: MIT](https://img.shields.io/badge/License-MIT-f1efe9.svg)](LICENSE)
[![Gaia DR4](https://img.shields.io/badge/Data-Gaia%20DR4%20(2026--12--02)-ef4444.svg)](https://www.cosmos.esa.int/gaia)

![Gaia DR4 short-period substellar orbits vs. DR4's own epoch RVs](docs/assets/fig1_gaia_dr4_refuted_orbits.png)

## Why this exists

In **Gaia DR4** (released **December 2, 2026**), purely astrometric `Orbital` (`3,411,353` rows) and `OrbitalAlternative` (`132,616` rows) solutions carry **null `semi_amplitude_primary`** across the entire `nss_two_body_orbit` table. At short orbital periods (`P < 200 d`), brown-dwarf-mass companions (`M₂ ~ 20–80 M_Jup`) require multi-km/s primary radial-velocity (RV) motion potentially detectable by Gaia's Radial Velocity Spectrometer (RVS).

**Headline finding (`v0.1.2`):** *24 catalog solutions exhibit strong discrepancies with Gaia epoch radial velocities under adopted point-estimate orbital parameters; robustness under correlated orbital uncertainty varies.*

Running a 4-condition consistency veto against `gaiadr4.all_source_rvs` across **346 unique** `P < 200 d`, `M₂ < 0.08 M_sun`, `n_rv ≥ 15` orbits (keeping highest-significance `Orbital%` solution per `source_id`) flags:

- **31 / 346 (9.0%)** under `m2_lower` masses — **note:** `m2_lower` is ESA's **16th percentile (1σ, not 3σ)** per `gaiadr4.nss_masses` (`7/115` `Orbital`, `24/231` `OrbitalAlternative`; `5/67` `gaia_exoplanet_candidates`; `7/195` `k1_a0 strict_sample`).
- **24 / 346 (6.9%)** surviving a worst-case **`i ± 3σ_i` inclination floor** (`6/115` `Orbital`, `18/231` `OrbitalAlternative`; `3/67` `gaia_exoplanet_candidates`; `5/195` `k1_a0 strict_sample`; **`0 / 346` enter `gold_sample`**).
- **All `24 / 24` carry `rv_used = 3`** (per ESA DR4 datamodel §25.10.12: `bit0` = RV available, `bit1` = used to correct perspective acceleration `μ_r`).
- **Statistical-dependence note:** RV-summary selection (`all_source_rvs`) and epoch-RV inspection (`RvsEpochParametersSingle`) reuse the same underlying Gaia RVS measurements.
- **Point-estimate eccentric Keplerian checks** on **890 / 893 valid real `RvsEpochParametersSingle` epoch RVs** (`max_phase_gap = 0.09–0.30`; 4×-oversampled Lomb–Scargle peak `HD 9540` at **`P = 2.8460513533 d`**, **`K = 161.67 m/s`**, **`Δχ² = 23.1852`**, **`χ²_red = 1.0229`**, approximate analytic `FAP = 0.0352` / 24-star `0.5768`; MC check `0.0497` / `0.5527`):
  - **Exact DR4 `(T₀, ω)` / `(T₀, ω+180°)`:** `24/24 ≥ 8.00σ` (`20–21/24 ≥ 11σ`)
  - **Published DR4 `arg_periastron`, floating `T₀`:** `24/24 ≥ 6.22σ` (`16/24 ≥ 11σ`)
  - **Unconstrained free-`(T₀, ω)`:** `23/24 ≥ 5.65σ` (`14/24 ≥ 11σ`; `1630671234001136128`, `e = 0.766`, drops to `2.86σ`)
- **Correlated-covariance + Roche-cap (`r_p ≥ 2 R_*`) stress test (`data/dr4_24_cov_stress.json`):** Unpacking DR4's exact column-major upper-triangle `correlations` vector (`OrbitalAlternative` `n=17`, `clen=136`, TI↔Campbell Jacobian verified to `2.07×10⁻⁷`; `Orbital` `n=12`, `clen=66`), checking both `ω` and `ω+180°`, and enforcing `r_p ≥ 2 R_*` (DR3 `radius_flame` for 22/24; CMD estimates for `HIP 4801` `11.7 R_sun` and `250437691903701760` `0.70 R_sun`) inside `d_M ≤ 3.0`:
  - **`11 / 24`** remain strongly discrepant (**`Δχ² ≥ 25`, `≥5.0σ`**) everywhere sampled inside `d_M ≤ 3.0` (`HD 31560`: **`≥125.0σ`**; `HD 9540`: **`≥66.5σ`**; `HIP 4801`: **`≥23.6σ`**; `HIP 14614`: **`≥16.3σ`**).
  - **`13 / 24`** dip below `Δχ² = 25` (`<5.0σ`) via correlated `(P, t_p, e, ω, a₀, ϖ, i)` shifts, including `TOI-1416` (`Δχ² = 11.00`, `3.32σ`).
  - **`3 / 24`** drop below `Δχ² = 9` (`<3.0σ`) via **sparse eccentric periastron hiding** (physically allowed `r_p ≥ 2 R_*`): `3804464717784239488` (**`Δχ² = -7.79`** at `e=0.958`, `r_p=2.76 R_*`, `d_M=2.94`, `ω+180°` twin), `210975940407741312` (`Δχ² = 3.14`), and `679518806105902720` (`Δχ² = 4.10`). *(Linearized Gaussian covariance; Monte Carlo upper bounds on `min Δχ²`.)*
- **22 / 24 (91.7%)** were already RV-constant (`p > 0.05`) in **Gaia DR3** (`0 / 24` DR3 `nss_two_body_orbit` hits; exceptions `1630671234001136128` `p=0.0047` and `HIP 15255` `p=0.0277`).

*(See [`CHANGELOG.md`](CHANGELOG.md) for both the `v0.1.1` self-audit erratum and `v0.1.2` fixes crediting **GPT 6.3 Astra Persistent**'s Dec 19, 2026 independent adversarial audit.)*

### Anchor stars

| Star (`DR4 source_id`) | Solution (`e`, `ω`) | `P` (d) | Pt-est `fixω / ex / free` | Cov `min Δχ²` (`d_M≤3, 2R_*`) | Independent Context |
| --- | --- | ---: | --- | --- | --- |
| **HD 31560 / HIP 22907** (`4879850208590379904`, `strict`) | `OrbitalAlt` (`0.231`, `67.0°`) | `1.58` | `183.1 / 184.2 / 176.5σ` | **`15,631` (`125.0σ`)** | DR3 `p=0.132`; HIRES/HARPS `K ≤ 8.75 m/s` (Mulay, Dec 10, 2026) |
| **HD 9540 / HIP 7235** (`5038817840251308288`) | `OrbitalAlt` (`0.662`, `7.3°`) | `4.55` | `103.5 / 174.9 / 100.0σ` | **`4,422` (`66.5σ`)** | DR3 `p=0.606` *(AAT `10.4 m/s` removed in `v0.1.2`; belongs to `HD 17051`)* |
| **HIP 4801** (`2359289449102200192`, `K2/K3III`) | `Orbital` (`0.361`, `280.5°`) | `51.32` | `33.2 / 40.8 / 31.2σ` | **`555.9` (`23.6σ`)** | DR3 `p=0.602`, `RUWE=0.966` (`R_* ≈ 11.7 R_sun`) |
| **HIP 14614** (`31251045334952960`) | `Orbital` (`0.235`, `128.0°`) | `29.22` | `39.1 / 44.0 / 36.6σ` | **`264.7` (`16.3σ`)** | DR3 `p=0.201`, `RUWE=0.789` |
| **TOI-1416 / HIP 70705** (`1491634483976350720`, `EC`) | `Orbital` (`0.359`, `325.5°`) | `12.50` | `18.6 / 19.4 / 17.2σ` | `11.00` (`3.32σ`) | HARPS-N `1.07 d` super-Earth `K=2.52 m/s` (Deeg+23; NASA EA) |
| **DR4 `3804464717784239488`** (periastron-hiding showcase) | `OrbitalAlt` (`0.411`, `32.8°`) | `52.44` | `9.5 / 21.5 / 8.1σ` | **`-7.79` (`<1σ`)** | `e=0.958`, `r_p=2.76 R_*`, `ω+180°` twin (`e_max=0.970`) |

*(As of December 19, 2026: **0 hits** on ESA's `dr4-known-issues` page for this catalog-wide check.)*

## Cracking ESA's Parquet CDN Sharding (No DataLink Timeouts!)

Across all `2,160` shards (`1,788` regions) under `https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/`, the partition key encodes:

- `region[0]`: hex HEALPix base pixel `'0'..'B'` (`source_id >> 59`)
- `region[1:]`: nested base-4 quadtree digits `'0'..'3'` (`shift = 59 - 2 * (len(region) - 1)`)

This repository ships the full `1,788`-region lookup (`data/cdn_region_map.json`) so you can stream **any single star's epoch RVs via DuckDB HTTP Range requests** without downloading terabytes.

## Quickstart

```bash
git clone https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet.git
cd gaia-dr4-rv-vet

# Run deterministic regression tests (Python unittest + Node 24-ID round-trip)
python -m unittest discover -s tests -v

# Check the 346/31/24 summary, a single star, or generate DuckDB SQL
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli audit
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli check "HD 31560"
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli shard 4879850208590379904 --sql

# Optional: stream live epoch RVs straight from ESA's Parquet CDN
pip install duckdb
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli epochs 4879850208590379904

# Run the zero-signup web verifier locally
python -m http.server -d web 8080
```

**Live deployment:** [`https://gaia-dr4-rv-vet.vercel.app`](https://gaia-dr4-rv-vet.vercel.app) (`vercel.json` serves `web/` with strict `CSP`, `nosniff`, and `DENY` headers).

## What We Killed or Corrected (Explicit Boundaries)

Every flashy lead or prior error that failed audit is documented in `data/killed_hypotheses.json`:

- **`HD 9540` AAT `10.4 m/s` corroboration** (`v0.1.0–v0.1.1`) → misattributed from `2006MNRAS.372..163J` p. 171 (`10.4 m/s` belongs to `HD 17051 / ι Hor`). Removed in `v0.1.2`.
- **Universal `"≥6.2σ refuted"` wording** (`v0.1.1`) → `m2_lower` is 16th percentile (`1σ`), and correlated DR4 covariance lets `3/24` drop `<3σ` (`13/24 < 5σ`) via sparse eccentric periastron hiding.
- **`Korpezhe tan-...-AI` corroboration** → withdrawn in `v0.1.2` (`local50 = 178/10,031 = 0.0177`, `0/3` pixel overlap).
- **2 Chandra `500 s` "fast X-ray transients"** (`M33`, `NGC 253`) → 1-pixel, 6-consecutive-frame, `grade=6` monotonic-decay cosmic-ray afterglows.
- **`Gaia-BHOI-072` "2019 X-ray turn-off"** → target sat off-chip (`min_dist = 61.7″`).
- **`flags` bits `49, 54, 55`** (`0xc2000000000000`) → `99/346` (`28.6%`) baseline vs `5/24` (`20.8%`) outliers (not diagnostic).
- **`Magellan F-BIDR` `max DN = 251` spike** → 4-byte VAX line prefixes parsed as pixels (dropped to `99` after stripping).
- **`Korpezhe` 7 fainter omitted plumes** → `0 px > 3σ` in real NASA `EMIT` GeoTIFFs (`1.04–2.60σ`, below the `280.1 ppm·m` floor).

## Companion Audits (`docs/assets/`)

- **`Gaia-14 AB b`**: NASA Exoplanet Archive `pscomppars` stores the photocentre semi-major axis (`0.0336 AU`; photocentre `0.03408 AU`) instead of the relative orbit (`M_A` alone `0.987 M_sun` = **`2.37308 AU`**, `M_A + M_p` = **`2.38853 AU`**, 3-mass = **`2.62861 AU`**). Public HTML `science.nasa.gov/exoplanet-catalog/gaia-14-ab-b/` states `"is 0.0336 AU from its star"`; `1,744 K` appears on `pscomppars`, not the public HTML page.
- **`Korpezhe EMIT × Tanager-1` (`Δt = 5.17 min`) — PROCESSING-REVIEW CANDIDATE ONLY**: see [`docs/assets/fig2_korpezhe_emit_real_pixels.png`](docs/assets/fig2_korpezhe_emit_real_pixels.png) — `tan-...-C` (`681.86 ± 128.35 kg/h`, `Q/U = 79.6 g/m`, `C = 47°/165 m`) vs matched `tan-...-B` (`1,112.88 ± 191.62 kg/h`, `B = 73°/163 m`). Local 50-px null: `local50 = 57/10,080 = 0.0057` (global `747/1,744,755 = 4.28×10⁻⁴` descriptive only). `AI` withdrawn (`local50 = 178/10,031 = 0.0177`, `0/3` pixel overlap).
- **`NGC 253` `2CXO J004734.2-251703`**: `ObsID 20343` (`19`-bin `χ²=234.90 → p=9.46×10⁻⁴⁰`, `p_binom=3.94×10⁻²³`, `p_fwer=1.81×10⁻¹³`) unlinked from all 4 `CSC 2.2` stacks (`vi_intra = 2`).

## Acknowledgments, Prior-Art Credit & LLM Disclosure

This work has made use of data from the European Space Agency (ESA) mission Gaia (`https://www.cosmos.esa.int/gaia`), processed by the Gaia Data Processing and Analysis Consortium (DPAC, `https://www.cosmos.esa.int/web/gaia/dpac/consortium`). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement.

- **Prior-art credit**: Ajinkya Mulay (`@thehimalayanleo`, [`skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`](https://skydex.org/gaia-dr4-bdasoi-00278-00101-refuted), Dec 10, 2026, `commit 314d71c`) independently refuted `HD 31560` / `GJ 2037` (`Gaia-BDASOI-00278`) using ground-based HIRES/HARPS RVs (`K ≤ 8.75 m/s` HIRES, `≤ 137.71 m/s` HARPS).
- **Independent adversarial audit (`v0.1.2`)**: GPT 6.3 Astra Persistent (Dec 19, 2026) identified the misattributed `HD 9540` AAT `10.4 m/s`, IEEE-754 JS `source_id` rounding, correlated-covariance periastron hiding, `m2_lower` 16th-percentile definition, dual-solution provenance, `K₁` constant mismatch, `period_d` rounding, LS FAP approximation, `EMIT` `AI` withdrawal, and `Gaia-14 AB b` `M_A` alone scale.

**LLM Disclosure**: Generative AI coding and writing assistants were used under direct author supervision solely for script drafting, UI scaffolding, plotting boilerplate, and copy-editing. All astronomical retrieval, Keplerian calculations, DuckDB Parquet queries, statistical tests, and figure inspections were executed deterministically on official ESA and NASA files, and the author assumes full responsibility for all contents.

## License

[MIT](LICENSE) · Author: [Kartik Hulmukh](https://kartik24hulmukh.github.io/) (*"Software that shows its work."*) · Concept DOI: [`10.5281/zenodo.25400847`](https://doi.org/10.5281/zenodo.25400847)
