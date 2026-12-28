# Official Curator Tickets (`v0.1.9`)

Status tracker for curator submissions. **Submitted items** (`EASD-3472` open/submitted; `GAIASD-1346` closed Dec 21, 2026) were sent manually by the author; **optional drafts** below remain **LOCAL — UNSENT**.

---

## 1. ESA Gaia Helpdesk — CLOSED (Dec 21, 2026): **`GAIASD-1346`** (`https://www.cosmos.esa.int/web/gaia/gaia-helpdesk`)

*Status: Submitted manually on activated portal; **closed Dec 21, 2026** (`GAIASD-1346`). Helpdesk classed these under documented GDR4 caveats—triples, twins, or spurious/aliased orbits (Ch. 11.2.5, 11.3.1, 11.3.5)—noting non-Gaia data lies outside DPAC's remit. Original submitted snapshot preserved verbatim below. Note: ESA Helpdesk closed Dec 24, 2026 – Jan 3, 2027.*

- **Subject**: `Gaia DR4 data-consistency note: 24/346 P<200 d substellar astrometric orbits show epoch-RV discrepancies (11/24 robust under DR4 covariance, rv_used=3)`
- **Body**:
  > Dear Gaia Helpdesk team,
  >
  > Thank you for Gaia DR4. While running a consistency check across `gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_masses`, and `gaiadr4.all_source_rvs` for `P < 200 d`, `M2 < 0.08 Msun`, `rv_nb_transits >= 15` (`346` unique `Orbital%` sources, `13,456` RVS summary transits, keeping highest `significance`; `300151143781106304` = `Orbital` `sig=5.0265`, `3436111623648911360` = `Orbital` `sig=5.7768`), we found `31` (`9.0%`) violating RV constancy at `m2_lower` (16th percentile, 1-sigma) and `24` (`6.9%`: `6 Orbital`, `18 OrbitalAlternative`, `3 gaia_exoplanet_candidates`, `5 k1_a0 strict_sample`, `0/346 gold_sample` due to double structural non-overlap `300 <= P < 3000 d` + `OrbitalAlternative`-only per Ségransan et al. 2026 `arXiv:2612.06171`) surviving a worst-case `i +/- 3 sigma_i` inclination floor.
  >
  > All `24/24` carry `rv_used = 3`. These 24 catalog solutions exhibit strong discrepancies with `RvsEpochParametersSingle` epoch RVs (`890/893` valid transits covering only those 24 flagged stars, `0` SB2) under adopted point-estimate orbital parameters (`6.2-183.1 sigma` at published `arg_periastron`, floating `T0`; `9.18-184.23 sigma` at exact `(T0, omega)` [`21/24 >= 11`]; `8.00-184.86 sigma` at exact `(T0, omega+180 deg)` [`20/24 >= 11`]). Note that RV-summary selection and epoch-RV confirmation reuse the same underlying Gaia measurements (statistically dependent), and robustness under correlated orbital uncertainty varies: unpacking DR4's column-major upper-triangle `correlations` vector in native correlation-scaled coordinates (`TI_8D` for 17 non-circular `OrbitalAlternative`, `Campbell_7D`/`5D` otherwise) inside `d_M <= 3.0` with `omega <-> omega+180 deg` symmetry and physical periastron cap `r_p >= 2 R_*` leaves `11/24` at `Delta chi^2 >= 25` across sampled points, while `7/24` drop below `Delta chi^2 = 9` via face-on TI shifts or sparse eccentric periastron hiding (e.g. `3804464717784239488`: `<= -7.82`; `1454399316541848576`: `<= -1.69` at `i=1.9 deg`; `TOI-1416`: `<= 8.72` / `2.95 sigma`, independently noted as spurious by Sozzetti et al. 2026 `arXiv:2612.15775` p. 14). Values are optimizer upper bounds on true global `min Delta chi^2`.
  >
  > Most robust examples:
  > - `4879850208590379904` (`HD 31560 / HIP 22907`, `strict_sample=true`, `P=1.577115 d`, `e=0.231`): `183.1 sigma` point-estimate, `TI_8D` opt `min Delta chi^2 <= 7,436` (`86.2 sigma`, `e_max(2R*, nom)=0.705`, `61/61` epochs; `v0.1.3` submitted snapshot: `<=7,407 / 86.1 sigma`; independently corroborated by Mulay 2026: `HIRES K <= 8.75 m/s`, `HARPS <= 137.71 m/s`).
  > - `5038817840251308288` (`HD 9540 / HIP 7235`, `P=4.545632 d`, `e=0.662`): `103.5 sigma` point-estimate, `TI_8D` opt `min Delta chi^2 <= 7,047` (`83.9 sigma`, `e_max(2R*, nom)=0.851`, `57/57` epochs, `DR3 p=0.606`; `v0.1.3` submitted snapshot: `<=6,667 / 81.6 sigma`).
  > - `2359289449102200192` (`HIP 4801`, `K2/K3III`, `Orbital`): `33.2 sigma` point-estimate, `Campbell_7D` opt `min Delta chi^2 <= 531.3` (`23.0 sigma`, `R_* ~ 11.7 R_sun`).
  >
  > Full reproducible code, CSV, correlated-covariance JSON (10-dp `best_u_std` forward-replay verified), erratum changelog, and DuckDB Parquet locator: `https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet` (concept DOI: `https://doi.org/10.5281/zenodo.25400847`).
  > Could you confirm whether this is expected for astrometric-only solutions (`n_k1 = 0` on `Orbital`/`OrbitalAlternative`) or worth noting in DR4 Known Issues?
  >
  > Best regards,
  > Kartik Hulmukh

---

## 2. NASA Exoplanet Archive Helpdesk — SUBMITTED: **`EASD-3472`** (`https://exoplanetarchive.ipac.caltech.edu/support/helpdesk/`)

*Status: Submitted manually (`EASD-3472`).*

- **Subject**: `Catalog value check: Gaia-14 AB b pl_orbsmax (0.0336 AU photocentre vs 2.62861 AU 3-mass relative orbit)`
- **Body**:
  > Hello Exoplanet Archive team,
  >
  > In `pscomppars`, `Gaia-14 AB b` lists `pl_orbsmax = 0.0336 AU` (with derived `pl_eqt = 1744.32 K`), and the public HTML page `science.nasa.gov/exoplanet-catalog/gaia-14-ab-b/` states `"is 0.0336 AU from its star"` (note `1,744 K` appears on `pscomppars`, not the public HTML page). That value matches the astrometric photocentre orbit (`0.03408 AU`) rather than the companion's relative semi-major axis from Kepler III:
  > - `M_A` alone (`0.987 M_sun`): **`2.37308 AU`**
  > - `M_A + M_p` (`1.0064 M_sun`): **`2.38853 AU`**
  > - 3-mass (`M_A = 0.987`, `M_B = 0.335`, `M_p = 0.0194`, `M_tot = 1.3414 M_sun`): **`2.62861 AU`** (implying `~197 K`)
  >
  > Could you verify whether `pl_orbsmax` and dependent irradiation/temperature columns should be updated or annotated?
  >
  > Thanks for maintaining this archive,
  > Kartik Hulmukh

---

## 3. [OPTIONAL — LOWEST PRIORITY, LOCAL — UNSENT] NASA EMIT / LP DAAC (`lpdaac@usgs.gov` / `https://earthdata.nasa.gov/forum`)

*Note: Optional / lowest-priority companion inquiry. Not asserting an official catalog omission.*

- **Subject**: `EMITL2BCH4PLM v002 processing-review candidate at Korpezhe (2025-04-20T07:30:59Z, tan-...-C)`
- **Body**:
  > Hello LP DAAC / EMIT team,
  >
  > Comparing `EMIT_L2B_CH4ENH_002_20250420T073059_2511005_013` and `EMIT_L2B_CH4UNCERT_002_20250420T073059_2511005_013` against Tanager-1 (`2025-04-20T07:36:09Z`, `5.17 min` later) over Korpezhe, I would like to submit **`tan20250420t073609c00s4001-C`** strictly as a **processing-review candidate** (not asserting a confirmed catalog miss):
  > - `tan-...-C`: `681.86 +/- 128.35 kg/h` (`emission_uncertainty_auto`), `Q/U = 79.6 g/m`, bearing/offset `C = 47 deg / 165 m`, `local50 = 57/10,080 = 0.0057` (for context, matched `tan-...-B` is `1,112.88 +/- 191.62 kg/h`, `B = 73 deg / 163 m`).
  > - Descriptive global scene rate (not a local null): `747/1,744,755 = 4.28e-4`.
  > - We explicitly do **not** claim `tan-...-AI` as corroboration (**AI withdrawn**: `local50 = 178/10,031 = 0.0177`, `0/3` pixel overlap).
  >
  > Could your team advise whether `tan-...-C` simply fell just below `EMITL2BCH4PLM v002` screening thresholds?
  >
  > Best regards,
  > Kartik Hulmukh

---

## 4. [OPTIONAL, LOCAL — UNSENT] NASA Exoplanet Archive — `K2-285` Table 3 Uncoupled `a/R*`

- **Subject**: `Catalog consistency check: K2-285 (Pallé et al. 2019 Table 3) uncoupled a/R* implies 5.84x stellar mass spread`
- **Body**:
  > Hello Exoplanet Archive team,
  >
  > While running a Kepler III consistency scan on `pscomppars`, I noticed `K2-285 b, c, d, e` (`Pallé et al. 2019`, Table 3) carry uncoupled `a/R*` values (`10.43`, `22.51`, `32.20`, `49.43`; `pscomppars` `a = 0.03817, 0.08240, 0.11780, 0.18041 AU`) that imply mutually inconsistent stellar densities and masses across the same `0.830 M_sun`, `0.787 R_sun` K-dwarf:
  > - `K2-285 b` (`P = 3.471745 d`, `a/R* = 10.43`, `a = 0.03817 AU`): `rho_* = 1.78 g/cm^3`, `M_imp(a) = 0.616 M_sun`
  > - `K2-285 c` (`P = 7.138048 d`, `a/R* = 22.51`, `a = 0.08240 AU`): `rho_* = 4.24 g/cm^3`, `M_imp(a) = 1.465 M_sun`
  > - `K2-285 d` (`P = 10.45582 d`, `a/R* = 32.20`, `a = 0.11780 AU`): `rho_* = 5.78 g/cm^3`, `M_imp(a) = 1.995 M_sun`
  > - `K2-285 e` (`P = 14.76289 d`, `a/R* = 49.43`, `a = 0.18041 AU`): `rho_* = 10.48 g/cm^3`, `M_imp(a) = 3.594 M_sun` (`3.624 M_sun` directly from `rho_*` and `R_* = 0.787 R_sun`)
  >
  > That is a `5.84x` spread in `M_imp(a)` (`0.616 -> 3.594 M_sun`), whereas a single `rho_* = 1.782 g/cm^3` circular refit matches all four planets cleanly. Could you confirm whether a note or joint-fit cross-reference is warranted?
  >
  > Best regards,
  > Kartik Hulmukh

---

## 5. [OPTIONAL, LOCAL — UNSENT] NASA Exoplanet Archive — `KOI-2513.01` `pl_orbsmax = 0.5000 AU`

- **Subject**: `Catalog value check: KOI-2513.01 default pl_orbsmax = 0.5000 AU (3.70x Kepler III outlier)`
- **Body**:
  > Hello Exoplanet Archive team,
  >
  > In `ps` (`default_flag = 1`, `Cañas et al. 2023`, `ApJS 265, 50`, `rowupdate = 2026-11-12`), `KOI-2513.01` lists `pl_orbsmax = 0.5000 AU` at `P = 19.00547 d` and `M_* = 0.910 M_sun`. From Kepler III (`a_K3 = 0.1351 AU`), `0.5000 AU` is a `3.70x` outlier, and all prior Kepler KOI table rows (`Q1-Q12` through `Q1-Q17 DR25`) list `0.1412 AU` (`Q1-Q8`: `0.1460 AU`).
  >
  > Could you check whether `pl_orbsmax = 0.5000 AU` reflects a source typo or ingestion placeholder in `Cañas et al. 2023` and whether a curator annotation is appropriate?
  >
  > Best regards,
  > Kartik Hulmukh
