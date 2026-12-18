# Launch Copy Pack — Kartik Hulmukh (`gaia-dr4-rv-vet`)

> **Pre-launch P0 check** (before clicking Submit anywhere):
> 1. ~~Private/delete `Sherlock-V2-Pentest`~~ (done).
> 2. Delete duplicate LinkedIn `091670352`, fill GitHub sidebar bio/location, flip `Kartik24Hulmukh/Kartik24Hulmukh` back to Public if you want the profile README banner visible.
> 3. ~~Push `gaia-dr4-rv-vet`, flip Zenodo GitHub toggle ON, tag `v0.1.0`~~ (done — DOI: `10.5281/zenodo.25400848`).
> 4. ~~Deploy `web/` on Vercel~~ (done — `https://gaia-dr4-rv-vet.vercel.app`).
> 5. Send the 3 polite tickets in `ESA_NASA_TICKETS.md` first.

---

## 1. Hacker News — `Show HN` (Best: Tue Dec 29, 14:30 UTC; avoid Dec 24–26!)

- **Title**: `Show HN: Gaia DR4 RV Veto – check if an astrometric orbit contradicts its own RVs`
- **URL**: `https://gaia-dr4-rv-vet.vercel.app` *(replace with your actual Vercel URL!)*
- **First comment (paste within 60 s of posting)**:
  > Hi HN — I'm Kartik, a Computer Engineering student in Mumbai. Gaia DR4 dropped on Dec 2, and purely astrometric `Orbital` (3.41M rows) and `OrbitalAlternative` (132k rows) solutions carry null `semi_amplitude_primary`.
  >
  > I built a zero-signup checker that cross-checks short-period (`P < 200 d`) substellar (`M2 < 0.08 Msun`) DR4 orbits against Gaia's own RVS summary stats and **890 real `RvsEpochParametersSingle` epoch RVs**.
  >
  > Key numbers (deterministic Python/JS, zero LLM math):
  > - 31/346 fail under `m2_lower`; 24/346 survive a worst-case `i ± 3σ_i` inclination floor (`6 Orbital`, `18 OrbitalAlternative`, `3 gaia_exoplanet_candidates`, `5 k1_a0 strict_sample`, `0/346 gold_sample`).
  > - All 24/24 are rejected at **7.5σ–225.7σ** on real DR4 epoch RVs (`max phase gap 0.09–0.30`; led by `HD 9540` at 225.7σ and `HD 31560` at 192.0σ — the latter independently refuted with HIRES/HARPS by `skydex/findings` this month).
  > - 22/24 were already RV-flat in Gaia DR3.
  >
  > **Fun data-engineering trick**: DataLink and several mirrors timed out post-DR4 launch, so the app also includes a client-side **ESA CDN Parquet shard locator** across all 2,160 `RvsEpochParametersSingle` files (`region[0]` = hex base pixel `sid >> 59`, rest = base-4 quadtree digits). It outputs a one-line DuckDB HTTP Range SQL query so you can stream just one star without downloading terabytes.
  >
  > **What we killed** (the repo includes a ledger of 9 rejected leads): 2 "fast X-ray transients" (cosmic-ray afterglows), an "X-ray turn-off" (off-chip), a radar spike (4-byte VAX prefixes), and our own flag-bitmask theory (`99/346` baseline vs `5/24` outliers).
  >
  > Source + MIT + tests: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet · DOI: https://doi.org/10.5281/zenodo.25400848
  > Full transparency: I used AI coding/writing assistants to draft queries/UI scaffolding; all orbital math, DuckDB streaming, and statistical checks are deterministic and covered by `unittest`. Would love feedback from anyone working on Gaia or DuckDB!

---

## 2. LinkedIn Post (Attach `docs/assets/fig1_gaia_dr4_refuted_orbits.png`!)

> Everyone is cloning Skydive this week. I went the opposite direction and used deterministic Python, DuckDB, and AI-assisted workflows to audit brand-new ESA & NASA raw data.
>
> Rule #1: no guesses. Every claim had to survive raw instrument measurements — and anything questionable went straight into a public "What We Killed" ledger.
>
> What survived:
> • **24 / 346** short-period substellar orbits in ESA's 17-day-old **Gaia DR4** catalog refuted at **7.5σ–225.7σ** by Gaia's own **890 real epoch RVs** (`HD 9540`: 225.7σ; `strict_sample` `HD 31560`: 192.0σ, independently corroborated on HIRES/HARPS by `skydex/findings`)
> • Built a free zero-signup web checker + ESA CDN Parquet shard locator (`DuckDB` HTTP Range streaming across 2,160 shards)
> • Companion audits: a `1,547 K` orbit-scale error in NASA's Exoplanet Archive (`Gaia-14 AB b`: 1,744 K vs 197 K) and a real `682 kg/h` (`5.89σ`) methane leak inside NASA's raw EMIT GeoTIFF pixels omitted from `PLM v002`
>
> What we killed: 2 cosmic-ray afterglows disguised as X-ray transients, an off-chip gap disguised as a turn-off, a 4-byte VAX header radar spike, and our own flag-bitmask theory.
>
> Software that shows its work. Live tool, MIT code, CSV, and reproducible tests in the first comment. Holding the RNAAS manuscript until submissions reopen in January 2027.

---

## 3. X / Twitter Thread (3 Crisp Tweets)

1. `Gaia DR4 dropped 17 days ago. Purely astrometric Orbital/OrbitalAlternative rows have null K1. I cross-checked 346 short-period substellar orbits against Gaia's own RVs + streamed 890 real epoch RVs via DuckDB HTTP Range requests. Result: 24/346 refuted at 7.5σ–225.7σ. [Attach Fig 1]`
2. `DataLink kept timing out, so I mapped all 2,160 ESA CDN Parquet shards (hex base pixel sid>>59 + base-4 quadtree prefix). Now anyone can stream a single star's DR4 epoch RVs with one DuckDB SQL line — or check it in this zero-signup web app: [URL]`
3. `Also included: our "What We Killed" ledger (cosmic rays, off-chip gaps, 4-byte VAX prefixes, falsified flag bits) + credit to skydex/findings (who independently refuted HD 31560 on HIRES/HARPS). Code + tests (MIT): https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet`
