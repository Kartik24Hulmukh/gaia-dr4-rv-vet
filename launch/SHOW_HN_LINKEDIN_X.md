# Launch Copy Pack — Kartik Hulmukh (`gaia-dr4-rv-vet` `v0.1.1`)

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
  > I built a zero-signup checker that cross-checks short-period (`P < 200 d`) substellar (`M2 < 0.08 Msun`) DR4 orbits against Gaia's own RVS summary stats and **890 real `RvsEpochParametersSingle` epoch RVs** — using real eccentric Keplerian orbits from DR4's published `arg_periastron` and `t_periastron`.
  >
  > Key numbers (deterministic Python/JS, zero LLM math):
  > - 31/346 fail under `m2_lower`; 24/346 survive a worst-case `i ± 3σ_i` inclination floor (`6 Orbital`, `18 OrbitalAlternative`, `3 gaia_exoplanet_candidates`, `5 k1_a0 strict_sample`, `0/346 gold_sample`).
  > - All **24/24 carry `rv_used = 3`** (Gaia's own pipeline had the flat RV available and applied it for perspective acceleration `μ_r`).
  > - On real DR4 epoch RVs (`max phase gap 0.09–0.30`): **24/24 refuted at 6.2σ–183.1σ** using published `arg_periastron` (**8.0σ–184.8σ** at exact `T0, ω`; **23/24 ≥ 5.7σ** even freeing `ω` completely!). Led by `HD 31560` (183.1σ, independently refuted on HIRES/HARPS by Ajinkya Mulay at `skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`) and `HD 9540` (103.5σ, `e=0.662`).
  > - 22/24 were already RV-flat in Gaia DR3.
  >
  > **Fun data-engineering trick**: DataLink and mirrors timed out post-DR4 launch, so the app includes a client-side **ESA CDN Parquet shard locator** across all 2,160 `RvsEpochParametersSingle` files (`region[0]` = hex base pixel `sid >> 59`, rest = base-4 quadtree digits). It outputs a one-line DuckDB HTTP Range SQL query so you can stream just one star without downloading terabytes.
  >
  > **Self-audit erratum (`CHANGELOG.md`)**: Before posting here, I audited `v0.1.0`, caught my own `arg_periastron_deg` column bug, circular sinusoid shortcut, undersampled Lomb–Scargle grid (`17.8 → 23.19`), and i.i.d. binomial on EMIT pixels (`10⁻²² → 4.28×10⁻⁴` empirical null) — and shipped `v0.1.1` with every fix documented.
  >
  > Source + MIT + tests: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet · DOI: https://doi.org/10.5281/zenodo.25400847
  > Full transparency: I used AI coding/writing assistants to draft queries/UI scaffolding; all orbital math, DuckDB streaming, and statistical checks are deterministic and covered by `unittest`. Would love feedback from anyone working on Gaia or DuckDB!

---

## 2. LinkedIn Post (Attach `docs/assets/fig1_gaia_dr4_refuted_orbits.png`!)

> Everyone is talking about OpenAI's Skydive this week. I went the opposite direction and used deterministic Python, DuckDB, and AI-assisted workflows to audit brand-new ESA & NASA raw data — and then red-teamed my own code before shipping.
>
> What survived (all verified on raw instrument measurements):
> • **24 / 346** short-period substellar orbits in ESA's **Gaia DR4** catalog refuted at **6.2σ–183.1σ** using DR4's real `arg_periastron` and **890 real epoch RVs** — and all 24 carry **`rv_used = 3`**, meaning Gaia's own pipeline held the flat RV! (`HD 31560`: 183.1σ, independently corroborated on HIRES/HARPS by Ajinkya Mulay; `HD 9540`: 103.5σ)
> • Zero-signup web verifier + **ESA CDN Parquet shard locator** (DuckDB HTTP Range streaming across 2,160 shards)
> • Companion audits: a `1,547 K` orbit-scale error in NASA's Exoplanet Archive (`Gaia-14 AB b`: 1,744 K vs 197 K) and a `682 kg/h` (`5.89σ`, empirical null `p = 4.28×10⁻⁴`) methane plume inside NASA's raw EMIT GeoTIFF pixels omitted from `PLM v002`
>
> What I killed (including my own shortcuts): 2 cosmic-ray afterglows, an off-chip gap, a 4-byte VAX header spike, my own flag-bitmask theory, AND in `v0.1.1` my own `arg_periastron` key bug + circular-curve plot shortcut.
>
> Software that shows its work. Live app, MIT repo, CSV, and `CHANGELOG.md` erratum in the first comment. Holding the *RNAAS* manuscript until submissions reopen in January 2027.

---

## 3. X / Twitter Thread (3 Crisp Tweets)

1. `Gaia DR4 dropped Dec 2. Purely astrometric Orbital/OrbitalAlternative rows have null K1. I cross-checked 346 short-period substellar orbits against 890 real epoch RVs via DuckDB HTTP Range requests using DR4's real arg_periastron: 24/346 refuted at 6.2σ–183.1σ (all rv_used=3!). [Attach Fig 1]`
2. `DataLink kept timing out, so I mapped all 2,160 ESA CDN Parquet shards (hex base pixel sid>>59 + base-4 quadtree prefix). Stream any single star's DR4 epoch RVs with one DuckDB SQL line — or check it free: https://gaia-dr4-rv-vet.vercel.app`
3. `Also inside: a public "What We Killed" ledger + v0.1.1 self-audit erratum (caught my own omega=0 bug & i.i.d. binomial before launch) + credit to Ajinkya Mulay (skydex.org/gaia-dr4-bdasoi-00278-00101-refuted). MIT + DOI: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet`
