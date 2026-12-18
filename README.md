# gaia-dr4-rv-vet

> **Check if a Gaia DR4 astrometric orbit contradicts its own radial velocities.**  
> *Software that shows its work — zero sign-up live web verifier, deterministic Python CLI, and exact ESA CDN Parquet shard locator.*

[![CI](https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/actions/workflows/ci.yml/badge.svg)](https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25400848.svg)](https://doi.org/10.5281/zenodo.25400848)
[![License: MIT](https://img.shields.io/badge/License-MIT-f1efe9.svg)](LICENSE)
[![Gaia DR4](https://img.shields.io/badge/Data-Gaia%20DR4%20(2026--12--02)-ef4444.svg)](https://www.cosmos.esa.int/gaia)

![Gaia DR4 short-period substellar orbits refuted by DR4's own epoch RVs](docs/assets/fig1_gaia_dr4_refuted_orbits.png)

## Why this exists

In **Gaia DR4** (released **December 2, 2026**), purely astrometric `Orbital` (`3,411,353` rows) and `OrbitalAlternative` (`132,616` rows) solutions carry **null `semi_amplitude_primary`** across the entire `nss_two_body_orbit` table. At short orbital periods (`P < 200 d`), brown-dwarf-mass companions (`M₂ ~ 20–80 M_Jup`) require multi-km/s primary radial-velocity (RV) motion easily detectable by Gaia's Radial Velocity Spectrometer (RVS).

Running a 4-condition consistency veto against `gaiadr4.all_source_rvs` across **346 unique** `P < 200 d`, `M₂ < 0.08 M_sun`, `n_rv ≥ 15` orbits flags:

- **31 / 346 (9.0%)** under conservative `m2_lower` masses (`7/115` `Orbital`, `24/231` `OrbitalAlternative`; `5/67` `gaia_exoplanet_candidates`; `7/195` `k1_a0 strict_sample`).
- **24 / 346 (6.9%)** surviving a worst-case **`i ± 3σ_i` inclination floor** (`6/115` `Orbital`, `18/231` `OrbitalAlternative`; `3/67` `gaia_exoplanet_candidates`; `5/195` `k1_a0 strict_sample`; **`0 / 346` enter `gold_sample`**).
- **24 / 24 refuted at `7.5σ–225.7σ`** (`21/24 ≥ 11.0σ`, `max_phase_gap = 0.09–0.30`, `max Lomb–Scargle Δχ² = 17.8`) using **890 / 893 valid real `RvsEpochParametersSingle` epoch RVs** streamed directly from ESA's official Parquet CDN via DuckDB HTTP Range requests.
- **22 / 24 (91.7%)** were already RV-constant (`p > 0.05`) in **Gaia DR3** (`0 / 24` DR3 `nss_two_body_orbit` hits).

### Anchor stars

| Star (`DR4 source_id`) | Solution | `P` (d) | `2K₁,₃σ` (m/s) | DR4 Epoch `K_fit` (3σ UL) | Rejection | Independent Context |
| --- | --- | ---: | ---: | --- | ---: | --- |
| **HD 9540 / HIP 7235** (`5038817840251308288`) | `OrbitalAlternative` | `4.55` | `14,431` | `61 ± 32` (`156`) m/s | **`225.7σ`** | DR3 `p=0.606`; AAT `10.4 m/s` RMS (Butler+01; Jenkins+06) |
| **HD 31560 / HIP 22907** (`4879850208590379904`, `strict`) | `OrbitalAlternative` | `1.58` | `13,103` | `12 ± 34` (`115`) m/s | **`192.0σ`** | DR3 `p=0.132`; HIRES/HARPS `K ≤ 8.8 m/s` (`skydex/findings`, Dec 2026) |
| **HIP 14614** (`31251045334952960`) | `Orbital` | `29.22` | `3,880` | `52 ± 45` (`186`) m/s | **`42.0σ`** | DR3 `p=0.201`, `RUWE=0.789` |
| **HIP 4801** (`2359289449102200192`, `G=6.15` giant) | `Orbital` | `51.32` | `2,869` | `69 ± 36` (`179`) m/s | **`37.4σ`** | DR3 `p=0.602`, `RUWE=0.966` |
| **TOI-1416 / HIP 70705** (`1491634483976350720`, `EC`) | `Orbital` | `12.50` | `4,779` | `206 ± 109` (`532`) m/s | **`20.1σ`** | HARPS-N `1.07 d` super-Earth `K=2.52 m/s` (Deeg+23; NASA EA) |

*(As of December 19, 2026: **0 hits** on ESA's `dr4-known-issues` page and **0 hits** on `arXiv` for this catalog-wide contradiction.)*

## Cracking ESA's Parquet CDN Sharding (No DataLink Timeouts!)

DataLink and mirrors frequently time out post-release. Across all `2,160` shards (`1,788` regions) under `https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/`, the partition key encodes:

- `region[0]`: hex HEALPix base pixel `'0'..'B'` (`source_id >> 59`)
- `region[1:]`: nested base-4 quadtree digits `'0'..'3'` (`shift = 59 - 2 * (len(region) - 1)`)

This repository ships the full `1,788`-region lookup (`data/cdn_region_map.json`) so you can stream **any single star's epoch RVs via DuckDB HTTP Range requests** without downloading terabytes.

## Quickstart

```bash
git clone https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet.git
cd gaia-dr4-rv-vet

# Run deterministic regression tests (zero network, stdlib only)
python -m unittest discover -s tests -v

# Check the 346/31/24 summary, a single star, or generate DuckDB SQL
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli audit
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli check "HD 9540"
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli shard 5038817840251308288 --sql

# Optional: stream live epoch RVs straight from ESA's Parquet CDN
pip install duckdb
PYTHONPATH=src python -m gaia_dr4_rv_vet.cli epochs 5038817840251308288

# Run the zero-signup web verifier locally
python -m http.server -d web 8080
# -> http://localhost:8080
```

## Deploy the Web App (Vercel / GitHub Pages)

- **Vercel**: Import this repository directly — `vercel.json` already sets `"outputDirectory": "web"` and security headers (`CSP`, `nosniff`, `DENY`). Zero environment variables required.
- **GitHub Pages**: Serve `web/` via static artifact deploy.

## What We Killed (Explicit Boundaries)

Every flashy lead that failed raw-pixel or baseline-control verification was discarded and documented in `data/killed_hypotheses.json`:

- **2 Chandra `500 s` "fast X-ray transients"** (`M33`, `NGC 253`) → 1-pixel, 6-consecutive-frame, `grade=6` monotonic-decay cosmic-ray afterglows.
- **`Gaia-BHOI-072` "2019 X-ray turn-off"** → target sat off-chip (`min_dist = 61.7″`).
- **`flags` bits `49, 54, 55`** (`0xc2000000000000`) → `99/346` (`28.6%`) baseline vs `5/24` (`20.8%`) outliers (not diagnostic).
- **`Magellan F-BIDR` `max DN = 251` spike** → 4-byte VAX line prefixes parsed as pixels (dropped to `99` after stripping).
- **`Korpezhe` 7 fainter omitted methane plumes** → `0 px > 3σ` in real NASA `EMIT` GeoTIFFs (`1.04–2.60σ`, below the `280.1 ppm·m` floor). Only **`tan-...-C` (`681.9 kg/h`, `5.89σ`, `12` px `>3σ`)** is a proven catalog miss!

## Companion Audits (`docs/assets/`)

- **`Gaia-14 AB b`**: NASA Exoplanet Archive `pscomppars` stores the photocentre semi-major axis (`0.0336 AU` / `1,744 K`) instead of the relative orbit (`2.629 AU` / `197 K`, `1,547 K` delta).
- **`Korpezhe EMIT × Tanager-1` (`Δt = 5.17 min`)**: see [`docs/assets/fig2_korpezhe_emit_real_pixels.png`](docs/assets/fig2_korpezhe_emit_real_pixels.png) — `tan-...-C` (`681.9 kg/h`, `5.89σ`, `p = 7.27×10⁻²²`) omitted from `EMITL2BCH4PLM v002`.
- **`NGC 253` `2CXO J004734.2-251703`**: `ObsID 20343` (`p = 9.47×10⁻⁴⁰` flare) unlinked from all 4 `CSC 2.2` stacks (`vi_intra = 2`).

## Acknowledgments, Prior-Art Credit & LLM Disclosure

This work has made use of data from the European Space Agency (ESA) mission Gaia (`https://www.cosmos.esa.int/gaia`), processed by the Gaia Data Processing and Analysis Consortium (DPAC, `https://www.cosmos.esa.int/web/gaia/dpac/consortium`). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement.

**Prior-art credit**: `github.com/skydex/findings` (Dec 2026) independently refuted `HD 31560` / `GJ 2037` (`Gaia-BDASOI-00278`) using ground-based HIRES/HARPS RVs (`K ≤ 8.8 m/s`).

**LLM Disclosure**: Generative AI coding and writing assistants were used under direct author supervision solely for script drafting, UI scaffolding, plotting boilerplate, and copy-editing. All astronomical retrieval, Keplerian calculations, DuckDB Parquet queries, statistical tests, and figure inspections were executed deterministically on official ESA and NASA files, and the author assumes full responsibility for all contents.

## License

[MIT](LICENSE) · Author: [Kartik Hulmukh](https://kartik24hulmukh.github.io/) (*"Software that shows its work."*)
