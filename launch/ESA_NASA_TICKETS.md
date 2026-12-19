# Copy-Paste Official Curator Tickets (LOCAL — UNSENT, `v0.1.1`)

Review and send politely yourself. **Nothing has been submitted automatically.**

---

## 1. ESA Gaia Helpdesk (`https://www.cosmos.esa.int/web/gaia/helpdesk`)

- **Subject**: `Gaia DR4 data-consistency note: 24/346 P<200 d substellar astrometric orbits refuted by DR4 epoch RVs (rv_used=3)`
- **Body**:
  > Dear Gaia Helpdesk team,
  >
  > Thank you for Gaia DR4. While running a consistency check across `gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_masses`, and `gaiadr4.all_source_rvs` for `P < 200 d`, `M2 < 0.08 Msun`, `rv_nb_transits >= 15` (`346` unique `Orbital%` sources), we found `31` (`9.0%`) that violate RV constancy under conservative `m2_lower` masses and `24` (`6.9%`: `6 Orbital`, `18 OrbitalAlternative`, `3 gaia_exoplanet_candidates`, `5 k1_a0 strict_sample`, `0/346 gold_sample`) that survive a worst-case `i +/- 3 sigma_i` inclination floor.
  >
  > All `24/24` carry `rv_used = 3` (RV available and used for perspective acceleration `mu_r`). Streaming all `24` `RvsEpochParametersSingle` time series from `cdn.gea.esac.esa.int` (`890/893` valid transits, `0` SB2, `max phase gap 0.09-0.30`) and fitting eccentric Keplerian orbits with DR4's published `arg_periastron` and `t_periastron` rejects every orbit at `6.2-183.1 sigma` (floating `T0`) and `8.0-184.8 sigma` (exact `T0, omega / omega+180 deg`). Even ignoring `omega` entirely in a free-`(T0, omega)` grid, `23/24` remain rejected at `>= 5.7 sigma` (`1630671234001136128`, `e=0.766`, drops to `2.9 sigma` only if `omega` leaves `72.0 +/- 7.4 deg`, vs `9.6 sigma` fixed-`omega`). Top examples:
  > - `4879850208590379904` (`HD 31560 / HIP 22907`, `strict_sample=true`, `P=1.58 d`, `e=0.231`, `omega=67.0 deg`): `11 +/- 36 m/s` vs `K1,3s = 6,552 m/s` (`183.1 sigma` fixed-`omega`, `184.2 sigma` exact, `61/61` epochs; independently corroborated on HIRES/HARPS by Mulay 2026).
  > - `5038817840251308288` (`HD 9540 / HIP 7235`, `P=4.55 d`, `e=0.662`, `omega=7.3 deg`): `-120 +/- 71 m/s` vs `7,216 m/s` (`103.5 sigma` fixed-`omega`, `174.9 sigma` exact, `57/57` epochs, `DR3 p=0.606`).
  > - `1491634483976350720` (`TOI-1416 / Gaia-ASOI-01949`, `Orbital`, `P=12.50 d`, `e=0.359`, `omega=325.5 deg`): `-6 +/- 129 m/s` vs `2,390 m/s` (`18.6 sigma` fixed-`omega`, `40/40` epochs).
  >
  > Full reproducible code, CSV, erratum changelog, and DuckDB Parquet locator: `https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet` (concept DOI: `https://doi.org/10.5281/zenodo.25400847`).
  > Could you confirm whether this is expected for astrometric-only solutions (`n_k1 = 0` on `Orbital`/`OrbitalAlternative`) or worth noting in DR4 Known Issues?
  >
  > Best regards,
  > Kartik Hulmukh

---

## 2. NASA Exoplanet Archive Helpdesk (`https://exoplanetarchive.ipac.caltech.edu/support/helpdesk/`)

- **Subject**: `Catalog value check: Gaia-14 AB b pl_orbsmax (0.0336 AU photocentre vs 2.629 AU relative orbit)`
- **Body**:
  > Hello Exoplanet Archive team,
  >
  > In `pscomppars`, `Gaia-14 AB b` lists `pl_orbsmax = 0.0336 AU` (with derived `pl_eqt = 1744.32 K`), which matches the astrometric photocentre orbit of the center of light (`~0.0341 AU`) rather than the companion's relative semi-major axis (`2.629 AU` from 3-mass Kepler III using `M_A = 0.987 M_sun`, `M_B = 0.335 M_sun`, `M_p = 0.0194 M_sun`, `M_tot = 1.3414 M_sun`, implying `~197 K`; single-star `st_mass = 0.987 M_sun` alone gives `2.3885 AU`). Could you verify whether `pl_orbsmax` and dependent irradiation/temperature columns should be updated or annotated?
  >
  > Thanks for maintaining this archive,
  > Kartik Hulmukh

---

## 3. NASA EMIT / LP DAAC (`lpdaac@usgs.gov` / `https://earthdata.nasa.gov/forum`)

- **Subject**: `EMITL2BCH4PLM v002 omission check at Korpezhe (2025-04-20T07:30:59Z)`
- **Body**:
  > Hello LP DAAC / EMIT team,
  >
  > Comparing `EMIT_L2B_CH4ENH_002_20250420T073059_2511005_013` and `EMIT_L2B_CH4UNCERT_002_20250420T073059_2511005_013` against Tanager-1 (`2025-04-20T07:36:09Z`, `5.17 min` later) over Korpezhe: all `13/13` Tanager plumes fall inside the EMIT swath (`4/4 >= 1,112.9 kg/h` matched in `PLM v002`, `0/9 <= 681.9 kg/h`). At `tan-...-C` (`681.9 kg/h`, `Q/U = 79.6 g/m`, `38.49798, 54.19964`), EMIT `CH4ENH/UNCERT` shows a clear `5.89 sigma` peak (`1,827.4 ppm*m`, `10` px `>3 sigma` in a `7x7` box / `12` 8-connected px `>3 sigma`), `653 m` outside `PLM 004152` and separated from `B` by a `-1.53 sigma` valley.
  >
  > Accounting for spatial autocorrelation (`1-lag dx=0.31, dy=0.30`; `SNR_MAD = 0.685`), across all `1,744,755` full valid `7x7` windows in the scene, `>=10 px > 3 sigma` occurs in `1,830` windows (`p_emp = 1.05e-3`) and `>=10 px > 3 sigma` with peak `>= 5.89 sigma` occurs in `747` windows (`p_emp = 4.28e-4`; Sidak across 9 omitted plumes: `3.85e-3`). The 7 fainter plumes (`177-610 kg/h`) all show `0 px > 3 sigma` in EMIT, consistent with sitting below the `280 ppm*m` noise floor.
  >
  > Best regards,
  > Kartik Hulmukh
