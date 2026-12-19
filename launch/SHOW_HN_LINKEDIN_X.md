# Launch Copy Pack — Kartik Hulmukh (`gaia-dr4-rv-vet` `v0.1.4`)

> **Pre-launch checklist** (public-safe):
> 1. ORCID (`0009-0005-8991-2245`) and affiliation wired in `.zenodo.json`, `CITATION.cff`, and `paper/rnaas_draft.md`.
> 2. Live verifier deployed on Vercel (`https://gaia-dr4-rv-vet.vercel.app`) with `1200×630` `og-image.png` card; Zenodo concept DOI `10.5281/zenodo.25400847` active.
> 3. Curator tickets submitted: NASA Exoplanet Archive `EASD-3472` (`Gaia-14 AB b`) and ESA Gaia Helpdesk `GAIASD-1346` (portal closed Dec 24–Jan 3, 2027).

---

## 1. Hacker News — `Show HN` (Best: Tue Jan 5, 2027, 14:30 UTC (8:00 PM IST))

- **Title**: `Show HN: Gaia DR4 RV Veto – check if an astrometric orbit contradicts its own RVs`
- **URL**: `https://gaia-dr4-rv-vet.vercel.app`
- **First comment (paste within 60 s of posting)**:
  > Hi HN — I'm Kartik, a Computer Engineering student in Mumbai. Two weeks ago ESA dropped Gaia DR4, and DataLink kept timing out under post-release load. Worse, raw `JSON.parse` in JavaScript silently rounds **21 out of 24** real 64-bit Gaia `source_id`s (`5038817840251308288` → `5038817840251308000`).
  >
  > So I built a zero-signup client-side verifier + Python CLI (`gaia-dr4-rv-vet`, MIT) around four small data-engineering pieces:
  > - **ESA CDN Parquet shard locator across all 2,160 shards** (`1,788` regions): `region[0]` is hex base HEALPix pixel `sid >> 59`, and the rest are base-4 quadtree digits — giving copy-paste **DuckDB HTTP Range SQL** to stream one star without downloading terabytes.
  > - **BigInt-safe JSON parsing** (`resp.text()` quoting bare 15+ digit integers outside string literals before `JSON.parse`) + explicit **DR3 prefix rejection** (because DR3 and DR4 IDs aren't interchangeable without `gaiadr4.dr3_neighbourhood`).
  > - **Deterministic stdlib Kepler math** (zero numpy needed for core checks) + 10-decimal `best_u_std` forward-replay regression tests covering all 24 correlated-covariance stress-test points.
  > - **Public erratum ledger (`CHANGELOG.md`)**: every bug caught in `v0.1.1`–`v0.1.4` stays visible alongside the code, including a misattributed `HD 9540` AAT `10.4 m/s` citation (belongs to `HD 17051`) caught by an automated LLM adversarial audit (**GPT 6.3 Astra Persistent**, not a human reviewer).
  >
  > What came out of auditing `346` short-period (`P < 200 d`) substellar (`M2 < 0.08 Msun`) purely astrometric orbits (`13,456` RVS summary transits across `346`, `0/346` in `gold_sample` due to double structural non-overlap: `300 ≤ P < 3000 d` + `OrbitalAlternative`-only per Ségransan et al. 2026 `arXiv:2612.06171`):
  > - `31/346` flag at `m2_lower` (16th percentile, 1σ); `24/346` survive a worst-case `i ± 3σ_i` floor (all `rv_used = 3`).
  > - On **890/893 valid `RvsEpochParametersSingle` epoch RVs (covering only the 24 flagged stars)**, point-estimate fits disagree by `6.2σ–183.1σ` at published `ω` — note RV-summary selection shares those same underlying Gaia epochs.
  > - Varying native DR4 correlated covariance (`d_M ≤ 3.0`, `r_p ≥ 2 R_*`; optimizer upper bounds): **`11/24` stay `≥5σ` across sampled points**, while **`7/24` drop `<3σ`** via face-on Thiele–Innes shifts or eccentric periastron hiding (e.g., `TOI-1416` at `≤2.95σ`, independently confirmed spurious by Sozzetti et al. 2026 `arXiv:2612.15775` p. 14 and our `205`-RV `Deeg+23` check).
  > - Strongest anchor: `HD 31560` (`≤86.2σ` `TI_8D`, corroborated on ground RVs by Ajinkya Mulay: `HIRES K ≤ 8.75 m/s`, `HARPS ≤ 137.71 m/s`, `skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`).
  >
  > Source + MIT + tests: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet · DOI: https://doi.org/10.5281/zenodo.25400847
  > Transparency: AI coding/writing assistants drafted query/UI scaffolding and ran the automated adversarial audit; all orbital math, DuckDB streaming, forward-replay tests, and inspections are deterministic.

---

## 2. LinkedIn Post (Attach `docs/assets/fig1_gaia_dr4_refuted_orbits.png`!)

> I audited ESA's new Gaia DR4 catalog (Dec 2), built a zero-signup verification tool — and then let an automated LLM adversarial audit (**GPT 6.3 Astra Persistent**) tear my own `v0.1.1` apart before posting publicly.
>
> What survived in `v0.1.4`:
> • **24 / 346** short-period substellar DR4 orbits (`13,456` RVS summary transits; `0/346 gold_sample` — `P≥300 d`, `OrbitalAlternative`-only per Ségransan et al. 2026) show strong point-estimate discrepancies across **890/893 valid epoch RVs covering those 24 stars** (`rv_used = 3`).
> • Under native DR4 correlated covariance + `r_p ≥ 2 R_*` (`d_M ≤ 3.0`, optimizer upper bounds), **11 / 24 stay ≥ 5σ across sampled points** (`HD 31560`: `≤86.2σ` `TI_8D`, independently corroborated by Ajinkya Mulay — `HIRES K ≤ 8.75 m/s`, `HARPS ≤ 137.71 m/s`; `HD 9540`: `≤83.9σ`; `HIP 4801`: `≤23.0σ`; `HIP 14614`: `≤16.0σ`), while **7 / 24** drop `<3σ` via face-on TI shifts or eccentric periastron hiding (incl. `TOI-1416`, also flagged spurious in Sozzetti et al. 2026 `arXiv:2612.15775`).
> • **Data engineering**: client-side **ESA CDN Parquet shard locator** across all 2,160 shards (DuckDB HTTP Range SQL), **BigInt-safe JSON parsing** (fixing 21/24 silently rounded 64-bit IDs), explicit **DR3 prefix rejection**, and 10-dp forward-replay tests across all 24 covariance fits.
> • **Public erratum**: `CHANGELOG.md` logs every fix from `v0.1.1`–`v0.1.4`, including removing a misattributed `HD 9540` AAT `10.4 m/s` citation (belongs to `HD 17051`) caught by the automated LLM audit.
>
> Companion note: filed NASA Exoplanet Archive ticket `EASD-3472` (`Gaia-14 AB b` photocentre-vs-relative orbit) and ESA Gaia Helpdesk ticket `GAIASD-1346`.
>
> Software that shows its work. Live verifier, MIT repo, CSV, and `CHANGELOG.md` in the first comment.

---

## 3. X / Twitter Thread (3 Crisp Tweets)

1. `Gaia DR4 dropped Dec 2 with null K1 on astrometric orbits. I checked 346 short-period substellar rows (13,456 summary transits; 0/346 gold_sample) against 890/893 epoch RVs (24 flagged stars) + native DR4 covariance: 11/24 stay >=5σ sampled, 7/24 <3σ! [Attach Fig 1]`
2. `Three engineering bugs we squashed through v0.1.4: raw JS JSON.parse silently rounded 21/24 64-bit Gaia source_ids (BigInt-safe text quoting!), DR3 prefixes now hard-fail (need dr3_neighbourhood), and DuckDB HTTP Range SQL maps all 2,160 ESA CDN Parquet shards: https://gaia-dr4-rv-vet.vercel.app`
3. `Public erratum > silent edits. v0.1.4 adds 10-dp forward-replay tests for all 24 cov fits, logs every catch from GPT 6.3 Astra Persistent (automated LLM audit, incl. removing misattributed HD 9540 AAT 10.4 m/s -> HD 17051), and credits Ajinkya Mulay (skydex.org/gaia-dr4-bdasoi-00278-00101-refuted).`

---

## 4. Threads (Concise Single Post)

> Built an open-source Gaia DR4 orbit checker (`v0.1.4`) because raw JS `JSON.parse` silently corrupted 21/24 of my 64-bit star IDs and DataLink kept timing out. Now it maps all 2,160 ESA Parquet shards to copy-paste DuckDB HTTP Range SQL, blocks mismatched `Gaia DR3` prefixes, and tests 24 flagged orbits on 890/893 epoch RVs + native DR4 correlated covariance (`11/24 ≥5σ` sampled, `7/24 <3σ`; `HD 31560` corroborated by Ajinkya Mulay's `HIRES K ≤ 8.75 m/s` / `HARPS ≤ 137.71 m/s`). Full erratum log + MIT code: https://gaia-dr4-rv-vet.vercel.app

---

## 5. `r/DuckDB` / `r/dataengineering`

- **Title**: `Cracking ESA's 2,160-shard Gaia DR4 Parquet CDN layout for single-star DuckDB HTTP Range queries (plus catching IEEE-754 ID rounding)`
- **Body**:
  > When ESA released Gaia DR4 on Dec 2, DataLink timed out regularly, so I mapped the partition key across all **2,160 Parquet shards (`1,788` regions)** under `https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/`:
  > - `region[0]` = hex HEALPix base pixel (`source_id >> 59`, `'0'..'B'`)
  > - `region[1:]` = nested base-4 quadtree digits (`'0'..'3'`, `shift = 59 - 2 * (len(region) - 1)`)
  >
  > Shipping the tiny `1,788`-region lookup lets a static browser app generate exact **DuckDB `read_parquet([...]) WHERE source_id = ...` HTTP Range queries** for any single star — zero server, zero terabyte downloads.
  >
  > Two bonus bugs worth sharing with data engineers:
  > 1. Raw JS `JSON.parse` on ESA TAP JSON silently rounded **21/24** 64-bit `source_id`s (`5038817840251308288` → `5038817840251308000`). Fix: quote bare 15+ digit integers outside string literals on `resp.text()` before `JSON.parse`, verified by Node regression tests against all 24 real IDs.
  > 2. DR3 and DR4 `source_id`s look identical (`uint64`) but require `gaiadr4.dr3_neighbourhood` cross-matching, so `v0.1.4` hard-rejects `Gaia DR3 ` prefixes in Python, CLI, and JS.
  >
  > Scientific payload (890/893 epoch RVs covering the 24 flagged stars out of 346 / 13,456 summary transits; 11/24 stay `≥5σ` sampled under native DR4 covariance, 7/24 `<3σ`), MIT repo, and public erratum `CHANGELOG.md`: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet · Live tool: https://gaia-dr4-rv-vet.vercel.app
