# Launch Copy Pack — Kartik Hulmukh (`gaia-dr4-rv-vet` `v0.1.3`)

> **Pre-launch P0 check** (before clicking Submit anywhere):
> 1. ~~Private/delete `Sherlock-V2-Pentest`~~ (done).
> 2. Delete duplicate LinkedIn `091670352`, fill GitHub bio/location, flip `Kartik24Hulmukh/Kartik24Hulmukh` back to Public, pin `gaia-dr4-rv-vet`, add ORCID + affiliation on Zenodo.
> 3. Rotate NASA Earthdata password.
> 4. ~~Deploy `web/` on Vercel~~ (live: `https://gaia-dr4-rv-vet.vercel.app`) & ~~Zenodo DOI~~ (concept `10.5281/zenodo.25400847`).
> 5. Send the 3 polite tickets in `ESA_NASA_TICKETS.md` first.

---

## 1. Hacker News — `Show HN` (Best: Tue Dec 29, 14:30 UTC; avoid Dec 24–26!)

- **Title**: `Show HN: Gaia DR4 RV Veto – check if an astrometric orbit contradicts its own RVs`
- **URL**: `https://gaia-dr4-rv-vet.vercel.app`
- **First comment (paste within 60 s of posting)**:
  > Hi HN — I'm Kartik, a Computer Engineering student in Mumbai. Gaia DR4 dropped on Dec 2, and purely astrometric `Orbital` (3.41M rows) and `OrbitalAlternative` (132k rows) solutions carry null `semi_amplitude_primary`.
  >
  > I built a zero-signup checker that cross-checks short-period (`P < 200 d`) substellar (`M2 < 0.08 Msun`) DR4 orbits against Gaia's own RVS summary stats and **890 real `RvsEpochParametersSingle` epoch RVs** — AND tests robustness against DR4's full correlated orbital covariance matrix + physical `r_p >= 2 R_*` periastron caps.
  >
  > Key honest numbers (deterministic Python/JS, zero LLM math):
  > - 31/346 flag at `m2_lower` (ESA's 16th percentile, 1σ); 24/346 survive a worst-case `i ± 3σ_i` floor (`6 Orbital`, `18 OrbitalAlternative`, `3 EC`, `5 strict_sample`, `0/346 gold_sample`; all `rv_used = 3`).
  > - Under point-estimate parameters, all 24 show strong epoch-RV discrepancies (`6.2σ–183.1σ` at published `ω`), but **robustness under correlated orbital uncertainty varies** (and RV-summary selection shares underlying Gaia epochs): inside `d_M ≤ 3.0` with `r_p ≥ 2 R_*` in native DR4 coordinates (`TI_8D` / `Campbell_7D` / `5D`), **11/24 stay `≥ 5σ` across sampled points**, while **7/24 drop `< 3σ`** via face-on TI shifts or sparse eccentric periastron hiding (e.g. `3804464717784239488`: `Δχ² ≤ -7.82`; `1454399316541848576`: `Δχ² ≤ -1.69` at `i=1.9°`).
  > - Rock-solid anchors (opt upper bounds on `min Δχ²`): `HD 31560` (`≤86.1σ` `TI_8D`, independently refuted on HIRES/HARPS by Ajinkya Mulay at `skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`), `HD 9540` (`≤81.6σ` `TI_8D`), `HIP 4801` (`≤23.0σ`), `HIP 14614` (`≤16.0σ`).
  >
  > **Fun data-engineering trick**: DataLink timed out post-DR4, so the app includes a client-side **ESA CDN Parquet shard locator** across all 2,160 files (`region[0]` = hex base pixel `sid >> 59`, rest = base-4 quadtree digits) + BigInt-safe JSON parsing for 64-bit Gaia `source_id`s (raw `JSON.parse` corrupts 21/24!).
  >
  > **Audit errata (`CHANGELOG.md`):** `v0.1.1` caught my `arg_periastron` bug and circular sinusoid shortcut; `v0.1.2` credits **GPT 6.3 Astra Persistent**'s Dec 19 independent adversarial audit for catching a misattributed `HD 9540` AAT `10.4 m/s` citation (belongs to `HD 17051`), IEEE-754 JS ID rounding, correlated-covariance periastron hiding, dual-solution provenance, and exact IAU 2015 `GM_sun/GM_jup` normalization; `v0.1.3` upgrades the stress test to native DR4 `TI_8D` coordinates (`7/24 <3σ`, `11/24 ≥5σ` sampled).
  >
  > Source + MIT + tests: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet · DOI: https://doi.org/10.5281/zenodo.25400847
  > Transparency: AI coding/writing assistants drafted queries/UI scaffolding; all orbital math, DuckDB streaming, and tests are deterministic.

---

## 2. LinkedIn Post (Attach `docs/assets/fig1_gaia_dr4_refuted_orbits.png`!)

> I audited ESA's brand-new Gaia DR4 catalog (Dec 2), built a live verification tool — and then let an independent adversarial audit tear my own `v0.1.1` apart before posting publicly.
>
> What survived in `v0.1.3`:
> • **24 / 346** short-period substellar DR4 orbits show strong point-estimate epoch-RV discrepancies (`rv_used = 3`, `0/346 gold_sample`) — AND under native DR4 correlated covariance + `r_p ≥ 2 R_*` Roche caps (`d_M ≤ 3`, opt upper bounds), **11 / 24 stay ≥ 5σ across sampled points** (`HD 31560`: `≤86.1σ` `TI_8D`, independently corroborated on HIRES/HARPS by Ajinkya Mulay; `HD 9540`: `≤81.6σ`; `HIP 4801`: `≤23.0σ`; `HIP 14614`: `≤16.0σ`), while **7 / 24** drop `<3σ` via face-on TI shifts or eccentric periastron hiding!
> • BigInt-safe zero-signup web verifier + **ESA CDN Parquet shard locator** (DuckDB HTTP Range streaming across 2,160 shards)
> • Companion audits: `Gaia-14 AB b` photocentre-vs-relative orbit error (`0.0336 AU` vs `2.62861 AU` 3-mass / `2.37308 AU` `M_A`-only) and `Korpezhe` `tan-...-C` flagged strictly as a processing-review candidate (`local50 = 57/10,080`; `AI` withdrawn).
>
> What I fixed in `v0.1.2`–`v0.1.3` (crediting GPT 6.3 Astra Persistent's Dec 19 audit): removed a misattributed `HD 9540` AAT `10.4 m/s` citation (actually `HD 17051`), fixed JS IEEE-754 64-bit `source_id` rounding (21/24 IDs!), upgraded correlated-covariance stress tests to native DR4 `TI_8D` coordinates, enforced exact IAU 2015 constants, and fixed dual-solution provenance.
>
> Software that shows its work. Live app, MIT repo, CSV, and `CHANGELOG.md` in the first comment.

---

## 3. X / Twitter Thread (3 Crisp Tweets)

1. `Gaia DR4 dropped Dec 2 with null K1 on astrometric Orbital/OrbitalAlternative rows. I checked 346 short-period substellar orbits against 890 real epoch RVs + native DR4 correlated covariance (r_p>=2R*): 24 flag at pt-est, 11/24 stay >=5σ sampled (7/24 drop <3σ via face-on TI / periastron hiding!). [Attach Fig 1]`
2. `Two real engineering bugs we squashed in v0.1.2: raw JS JSON.parse silently rounded 21/24 64-bit Gaia source_ids (fixed w/ BigInt-safe text quoting!), and a client-side DuckDB Parquet shard locator maps all 2,160 ESA CDN files. Try it: https://gaia-dr4-rv-vet.vercel.app`
3. `Public erratum > silent edits. v0.1.2 fixes every catch from GPT 6.3 Astra Persistent's Dec 19 audit (incl. removing misattributed HD 9540 AAT 10.4 m/s -> HD 17051) + credits Ajinkya Mulay (skydex.org/gaia-dr4-bdasoi-00278-00101-refuted). MIT + DOI: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet`
