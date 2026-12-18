# Copy-Paste Official Curator Tickets (LOCAL — UNSENT)

Review and send politely yourself before public launch. **Nothing has been submitted automatically.**

---

## 1. ESA Gaia Helpdesk (`https://www.cosmos.esa.int/web/gaia/helpdesk`)

- **Subject**: `Gaia DR4 data-consistency note: 24/346 P<200 d substellar astrometric orbits refuted by DR4 epoch RVs`
- **Body**:
  > Dear Gaia Helpdesk team,
  >
  > Thank you for Gaia DR4. While running a consistency check across `gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_masses`, and `gaiadr4.all_source_rvs` for `P < 200 d`, `M2 < 0.08 Msun`, `rv_nb_transits >= 15` (`346` unique `Orbital%` sources), we found `31` (`9.0%`) that violate RV constancy under conservative `m2_lower` masses and `24` (`6.9%`: `6 Orbital`, `18 OrbitalAlternative`, `3 gaia_exoplanet_candidates`, `5 k1_a0 strict_sample`) that survive a worst-case `i +/- 3 sigma_i` inclination floor.
  >
  > Streaming all `24` `RvsEpochParametersSingle` time series from `cdn.gea.esac.esa.int` (`890/893` valid transits, `0` SB2) rejects every orbit at `7.5 sigma` to `225.7 sigma` (`max phase gap 0.09-0.30`). Top examples:
  > - `5038817840251308288` (`HD 9540 / HIP 7235`, `OrbitalAlternative`, `P=4.55 d`): `K1,3s = 7,216 m/s` vs `61 +/- 32 m/s` (`225.7 sigma`, `57/57` epochs, `DR3 p=0.606`).
  > - `4879850208590379904` (`HD 31560 / HIP 22907`, `strict_sample=true`, `P=1.58 d`): `6,552 m/s` vs `12 +/- 34 m/s` (`192.0 sigma`, `61/61` epochs).
  > - `1491634483976350720` (`TOI-1416 / Gaia-ASOI-01949`, `Orbital`, `P=12.50 d`): `2,390 m/s` vs `206 +/- 109 m/s` (`20.1 sigma`, `40/40` epochs).
  >
  > Full reproducible code, CSV, and DuckDB Parquet locator: `https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet` (archived DOI: `https://doi.org/10.5281/zenodo.25400848`)
  > Could you confirm whether this is expected for astrometric-only solutions (`n_k1 = 0` on `Orbital`/`OrbitalAlternative`) or worth flagging in DR4 Known Issues?
  >
  > Best regards,
  > Kartik Hulmukh

---

## 2. NASA Exoplanet Archive Helpdesk (`https://exoplanetarchive.ipac.caltech.edu/support/helpdesk/`)

- **Subject**: `Catalog value check: Gaia-14 AB b pl_orbsmax (0.0336 AU photocentre vs 2.629 AU relative orbit)`
- **Body**:
  > Hello Exoplanet Archive team,
  >
  > In `pscomppars`, `Gaia-14 AB b` lists `pl_orbsmax = 0.0336 AU` (with derived `pl_eqt = 1744.32 K`), which matches the astrometric photocentre orbit of the center of light rather than the companion's relative semi-major axis (~`2.63 AU` from Kepler III using the published period and masses, implying ~`197 K`). Could you verify whether `pl_orbsmax` and dependent irradiation/temperature columns should be updated or annotated?
  >
  > Thanks for maintaining this incredible archive,
  > Kartik Hulmukh

---

## 3. NASA EMIT / LP DAAC (`lpdaac@usgs.gov` / `https://earthdata.nasa.gov/forum`)

- **Subject**: `EMITL2BCH4PLM v002 omission check at Korpezhe (2025-04-20T07:30:59Z)`
- **Body**:
  > Hello LP DAAC / EMIT team,
  >
  > Comparing `EMIT_L2B_CH4ENH_002_20250420T073059_2511005_013` and `EMIT_L2B_CH4UNCERT_002_20250420T073059_2511005_013` against Tanager-1 (`2025-04-20T07:36:09Z`, `5.17 min` later) over Korpezhe: all `13/13` Tanager plumes fall inside the EMIT swath (`4/4 >= 1,112.9 kg/h` matched in `PLM v002`, `0/9 <= 681.9 kg/h`). At `tan-...-C` (`681.9 kg/h`, `38.49798, 54.19964`), EMIT `CH4ENH/UNCERT` shows a clear `5.89 sigma` peak (`1,827.4 ppm*m`, `12` connected `>3 sigma` pixels, scene `p0 = 0.0787%`, `p = 7.27e-22`), `653 m` outside `PLM 004152` and separated from `B` by a `-1.53 sigma` valley.
  >
  > Passing this along as a clean calibration/segmentation test case (the 7 fainter plumes `177-610 kg/h` all show `0 px > 3 sigma` in EMIT, as expected below the `280 ppm*m` floor).
  >
  > Best regards,
  > Kartik Hulmukh
