# Launch Copy Pack — Kartik Hulmukh (`gaia-dr4-rv-vet` `v0.1.9`)

> **Pre-launch checklist** (public-safe):
> 1. ORCID (`0009-0005-8991-2245`) and affiliation wired in `.zenodo.json`, `CITATION.cff`, and `paper/rnaas_draft.md`.
> 2. Live verifier deployed on Vercel (`https://gaia-dr4-rv-vet.vercel.app`) with `1200×630` version-free `og-image.png` card (`MIT · ZERO SIGN-UP`); Zenodo concept DOI `10.5281/zenodo.25400847` active (`v0.1.4`: `10.5281/zenodo.25417057`; `v0.1.5`: `10.5281/zenodo.25421009`; `v0.1.6`: `10.5281/zenodo.25447970`; `v0.1.7`: `10.5281/zenodo.25448856`; **`v0.1.8`: `10.5281/zenodo.25454739`**; `v0.1.9`: auto-minted upon release). Also publish `gaia-dr4-rv-vet` to PyPI (currently `404`; wheel is attached to GitHub Release `v0.1.9`) before posting.
> 3. Curator tickets submitted: NASA Exoplanet Archive `EASD-3472` (`Gaia-14 AB b`) and ESA Gaia Helpdesk `GAIASD-1346` (closed Dec 21, 2026 — classed under documented GDR4 caveats: triples, twins, or spurious/aliased orbits; non-Gaia data outside DPAC's remit; portal closed Dec 24–Jan 3, 2027).

---

## 1. Hacker News — `Show HN` (HUMAN-WRITING FACT OUTLINE ONLY — Target: Tue Jan 5, 2027, 14:30 UTC (8:00 PM IST))

> **Hacker News AI policy (`https://news.ycombinator.com/newsguidelines.html`):** HN explicitly prohibits **AI-written AND AI-edited** posts and comments (*"Please don't put generated text in HN posts. Write your text yourself"* / *"Don't post generated text or AI-edited text"*). Do **not** paste or lightly paraphrase any drafted prose — write the final title, submission text, and every comment 100% yourself in your own voice from the bare facts below.

- **Title**: `Show HN: Gaia DR4 RV Veto – check if astrometric orbits contradict their RVs`
  *(Example length check: 76 chars ≤ 80 — rewrite in your own words before submitting.)*
- **URL**: `https://gaia-dr4-rv-vet.vercel.app`
- **Fact outline for your own human-written first comment (do NOT paste verbatim):**
  - Context: ESA released Gaia DR4 on 2026-12-02; DataLink timed out under load; `nss_two_body_orbit` leaves `semi_amplitude_primary` null for purely astrometric `Orbital` (`3,411,353` rows) and `OrbitalAlternative` (`132,616` rows).
  - Tool scope: MIT-licensed zero-signup client-side web verifier + Python CLI (`gaia-dr4-rv-vet`, `v0.1.9`; wheel attached to GitHub Release, PyPI still pending).
  - Data-engineering piece 1 — ESA CDN Parquet locator: all `2,160` `RvsEpochParametersSingle` shards (`1,788` regions, lengths `3..7`); `region[0]` = hex base HEALPix pixel `sid >> 59`, remaining chars = base-4 quadtree digits → DuckDB HTTP Range SQL for one star. In `v0.1.5`, fixed hardcoded max length `6` that missed `252 / 2,160` length-7 regions; now exhaustively tested across all `1,788` regions in Python and Node; packaged via `importlib.resources`.
  - Data-engineering piece 2 — JavaScript `Number` rounding: raw `JSON.parse` rounds **21/24** 64-bit Gaia `source_id`s (`5038817840251308288` → `5038817840251308000`) because IEEE-754 `Number` has 53 bits of integer precision; fixed by pre-quoting bare 15+ digit integers outside string literals on `resp.text()` before `JSON.parse`. Also hard-rejects `DR3` prefixes (3.02% DR3→DR4 ID drift per ESA Ch. 21.3) and requires exact-alias CLI matching (`"HD 95"` no longer matches `"HD 9540"`).
  - Data-engineering piece 3 — Core math & tests: stdlib-only Kepler math (Danby high-`e` starter, `e=0.999` residual `8.88e-16`), 10-decimal `best_u_std` forward-replay tests for all 24 correlated-covariance points, `clearSelectedStar()` stale-chart/receipt fix on failed lookups.
  - Public erratum ledger: `CHANGELOG.md` preserves every fix `v0.1.1`–`v0.1.9`, including removal of a misattributed `HD 9540` AAT `10.4 m/s` citation (belongs to `HD 17051`) caught by an automated LLM adversarial audit (**GPT 6.3 Astra Persistent**, not a human reviewer).
  - Scientific numbers (exact): `346` unique short-period (`P < 200 d`) substellar (`M2 < 0.08 Msun`) orbits (`13,456` RVS summary transits; `ORBITAL_M1 = 212` holds all `24/24` flags; `0/346` in `gold_sample`, Ségransan et al. 2026 `arXiv:2612.06171`). `31/346` flag at `m2_lower` (16th percentile, 1σ); `24/346` survive `i ± 3σ_i` floor (all `rv_used = 3`, tracking Gaia's `d ≤ 200 pc` / `ϖ ≥ 5.0 mas` `μ_r` switch — `Orbital` `6/62` vs `0/53`, Fisher `p=0.030`, vanishing given `SNR_3σ`, Firth `p_PLRT=0.88`, `OR=0.76`). On `890/893` valid `RvsEpochParametersSingle` epoch RVs (24 flagged stars only), point-estimate discrepancies are `6.2σ–183.1σ` at published `ω`; under native DR4 correlated covariance (`d_M ≤ 3.0`, `r_p ≥ 2 R_*`; optimizer upper bounds), `11/24` stay `≥5σ` sampled and `7/24` drop `<3σ` (incl. `TOI-1416` `≤2.95σ`, flagged spurious by Sozzetti et al. 2026 `arXiv:2612.15775`, unrecovered at `ΔlnL=7.7` by `@RichardAtCT`, flat in `205` `Deeg+23` RVs).
  - Archival ground RVs: `HD 31560` (`HIRES K ≤ 8.75 m/s`, `HARPS ≤ 137.71 m/s`, Mulay `skydex.org/gaia-dr4-bdasoi-00278-00101-refuted`); `HD 9540` (`Rosenthal+21`, `34` Keck/HIRES RVs, `max(|K|+3σ) = 14.62 m/s` OLS / `14.52 m/s` jittered WLS vs `7,215.38 m/s`, `493×–497×` below); `HIP 14614` (`Trifonov+20`, `35` HARPS RVs, `8.12 m/s` common-slope vs `1,940.21 m/s`, `72/72` post-split recovery; disclose `HARPS-03` `FWHMDRS` `r=+0.947` / `dLW` `r=+0.718` confound, joint OLS retains `+2.74 ± 0.39 m/s/yr`, `HARPS-15` rises `+6.50 m/s/yr`); `HIP 4801` stays `UNCORROBORATED`.
  - Links to include in your own words: `https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet` · `https://doi.org/10.5281/zenodo.25400847`.
  - Disclosure note to write honestly yourself: AI coding/writing assistants helped draft query/UI scaffolding and ran the automated adversarial audit; math, DuckDB streaming, replay tests, and inspections ran deterministically.
  - Dec 21–23 follow-up facts: `dr4-known-issues` (Dec 23, `37` entries) omits this check; ESA Helpdesk `GAIASD-1346` (closed Dec 21) classed these under documented caveats (triples, twins, or spurious/aliased orbits; GDR4 Ch. 11.2.5, 11.3.1, 11.3.5), noting non-Gaia data lies outside DPAC's remit.
  - Flag/literature split facts: `bits 49,54,55` (`AstroSpectroSBx` F2-rejected) hit `99/115` `Orbital` (`5/6` flagged vs `94/109` unflagged) and `0/231` `OrbitalAlternative`; at `SNR_3σ≥5`, `9/15` `P<10 d` `OrbitalAlternative` flag vs `9/110` at `10–200 d` (`p=1.02×10^-5`; `rv_p>0.05`: `p=0.048`; cf. Sahlmann+26 `arXiv:2612.02820`, El-Badry+26 `arXiv:2612.30798`); `HD 9540` archival `PIONIER` (`MJD 58830.13`, `θ_each=0.283 mas`) disfavors a `q=1` twin in `96.9%` (`Δχ^2>9`) of DR4 draws (`3.9%` `<0.30 mas`).

---

## 2. LinkedIn Post (Attach `docs/assets/fig1_gaia_dr4_refuted_orbits.png`!)

> I audited ESA's new Gaia DR4 catalog (Dec 2), built a zero-signup verification tool — and then let an automated LLM adversarial audit (**GPT 6.3 Astra Persistent**) and my own exhaustive region-key tests tear my code apart before posting publicly.
>
> What survived in `v0.1.9`:
> • **24 / 346** short-period substellar DR4 orbits (`13,456` RVS summary transits; `0/346 gold_sample` per Ségransan et al. 2026) show strong point-estimate discrepancies across **890/893 valid epoch RVs (24 flagged stars only)** (`rv_used = 3`).
> • Under native DR4 correlated covariance + `r_p ≥ 2 R_*` (`d_M ≤ 3.0`, optimizer upper bounds), **11 / 24 stay ≥ 5σ sampled**, while **7 / 24** drop `<3σ` (incl. `TOI-1416`, flagged spurious in Sozzetti+26 `arXiv:2612.15775` and `@RichardAtCT` `ΔlnL=7.7`).
> • **Ground-based archival RVs:** `HD 31560` corroborated by Ajinkya Mulay (`HIRES K ≤ 8.75 m/s`, `HARPS ≤ 137.71 m/s`); **`HD 9540`** (`Rosenthal+21`, `34` Keck/HIRES RVs, `14.62 m/s` vs `7,215 m/s`, `493×` below); **`HIP 14614`** (`Trifonov+20`, `35` HARPS RVs, `8.12 m/s` common-slope vs `1,940 m/s`, `72/72` post-split recovery, disclosing the `HARPS-03` `FWHMDRS` `r=+0.947` / `dLW` `r=+0.718` confound while `HARPS-15` keeps rising). `HIP 4801` stays `UNCORROBORATED`.
> • **Data engineering (`v0.1.5`–`v0.1.9`):** fixed a bug missing **`252 / 2,160` length-7 ESA Parquet shards** (tested on all `1,788` regions in Python & Node), high-`e` Danby Kepler convergence (`e=0.999` residual `8.88e-16`), `clearSelectedStar()` stale-chart/receipt reset on failed lookups, live-TAP `m2=NULL` / `null` membership / `ORBITAL_M1` handling, BigInt-safe JSON parsing (21/24 64-bit IDs), DR3 prefix rejection (`GDR3`/`DR3-`/`Gaia-DR3`), exact-token alias matching, upfront CORS/503 UI hint, PEP 639 SPDX packaging, and `importlib.resources` wheel data.
> • **Public erratum:** `CHANGELOG.md` logs every fix from `v0.1.1`–`v0.1.9`, including removing a misattributed `HD 9540` AAT `10.4 m/s` citation (belongs to `HD 17051`).
>
> Companion tickets: NASA Exoplanet Archive `EASD-3472` (`Gaia-14 AB b`) and ESA Gaia Helpdesk `GAIASD-1346` (closed Dec 21, 2026; classed under documented GDR4 caveats — triples, twins, or spurious/aliased orbits — noting non-Gaia data lies outside DPAC's remit; `bits 49,54,55` split: `99/115` `Orbital` vs `0/231` `OrbitalAlternative`).
>
> Software that shows its work. Live verifier, MIT repo, CSV, and `CHANGELOG.md` in the first comment.

---

## 3. X / Twitter Thread (3 Crisp Tweets)

1. `Gaia DR4 dropped Dec 2 (null K1). Audited 346 unique short-period orbits (24 flagged) vs 890/893 epoch RVs (24 flagged stars only) + cov: 11/24 >=5σ sampled, 7/24 <3σ. HD 9540 & HIP 14614 refuted on HIRES/HARPS (493x/239x); HIP 4801 uncorroborated. [Fig 1]`
2. `v0.1.9: installable wheel + live verifier that clears stale charts on failed lookups, maps all 2,160 ESA Parquet shards (incl. 252 length-7), fixes JavaScript Number rounding & rejects DR3 IDs: https://gaia-dr4-rv-vet.vercel.app`
3. `Public erratum > silent edits. v0.1.9: GAIASD-1346 closed (Dec 21, GDR4 caveats), rv_used=3 tracks d<=200pc, bits 49,54,55 99/115 Orbital vs 0/231 OA, AAT fix & @thehimalayanleo/@RichardAtCT: https://github.com/Kartik24Hulmukh/gaia-dr4-rv-vet`

---

## 4. Threads (Concise Single Post)

> Shipped gaia-dr4-rv-vet v0.1.9 (MIT): clearSelectedStar stale-chart/receipt reset, Danby high-e Kepler fix, DR3/DR4 parity, SPDX packaging, CORS/503 hint, live TAP m2=NULL, 252 length-7 ESA shards, BigInt-safe JSON.parse & Frontier 1/12-star DE controls. 346 unique orbits (24 flagged; 890/893 epoch RVs, 24 flagged stars only; 11/24 >=5σ sampled, 7/24 <3σ). https://gaia-dr4-rv-vet.vercel.app

---

## 5. `r/dataengineering` / `r/DuckDB` — HUMAN-WRITING CHECKLIST ONLY (DO NOT PASTE AI PROSE!)

> **Subreddit rules warning (`r/dataengineering`):**
> - **Rule 4 (Self-promotion cap — *includes comments*):** At most **1 promotional post or comment per month** — prefer technical postmortem framing over product pitch, and count promotional comments toward the monthly cap.
> - **Rule 5 (No shill/opaque marketing & disclosure):** Apply the **`Brand Affiliate`** flag and disclose your affiliation whenever linking your own tool/repo; opaque marketing risks a permanent ban.
> - **Rule 6 (No recruiting, solicitation, or networking):** Do **not** ask *"thoughts?"*, *"feedback?"*, or *"what do you think?"*, or solicit users/testers/networking — present concrete facts and trade-offs only.
> - **Rule 9 (No low-effort / AI-generated content — permanent ban risk!):** Heavy AI assistance risks a **permanent ban**. Write 100% of your title and body from scratch in your own voice; do **not** paste drafted or polished LLM prose.
> - **Rule 11 (Link review & moderation evasion):** **All links are reviewed** and may hit the manual mod queue; keep links minimal (`GitHub` + optionally `Vercel` at the end), **never delete and repost or circumvent link checks (permaban risk)**, and reply promptly in your own words.

**Outline points to write in your own words:**
- Opening problem: Dec 2 Gaia DR4 DataLink timeouts forced mapping ESA's `RvsEpochParametersSingle` Parquet CDN partition scheme (`2,160` shards / `1,788` regions).
- Exact encoding you worked out: `region[0]` = hex `source_id >> 59`, remaining digits = base-4 quadtree prefix (`shift = 59 - 2 * (len - 1)`), enabling single-star DuckDB `read_parquet([...]) WHERE source_id = ...` HTTP Range queries.
- Embarrassing bug you caught in `v0.1.5`: assuming max region length `6` silently raised `LookupError` on `252 / 2,160` length-7 shards — fixed with dynamic `maxLen` + synthetic test across all `1,788` keys in both Python and Node.
- Two companion data bugs: raw JS `JSON.parse` silently rounding `21/24` 64-bit `uint64` IDs (fixed with `resp.text()` pre-quoting outside string literals), and `uint64` `Gaia DR3` vs `DR4` ID collisions (hard-rejecting `DR3` prefixes).
- Packaging lesson: shipping `data/` at repo root broke `pip install dist/*.whl` outside repo root until moving a real copy under `src/gaia_dr4_rv_vet/data/` with `importlib.resources` and testing in a clean venv from `$RUNNER_TEMP`.
- One plain link to the MIT repo + erratum `CHANGELOG.md` (no ask for upvotes/feedback/stars).

---

## 6. Target Maintainer Archetypes (for 15–25 Personalized 2-Sentence DMs / Replies)

Write each message individually — mention a **specific public file, issue, or post** of theirs, plus one concrete fact from `gaia-dr4-rv-vet` (never copy-paste templates):

1. **Gaia DR4 / `skydex.org` archival auditors** (e.g., independent contributors posting DR4 orbit refutations or exoplanet-host censuses on `macrogrants/skydex` or X/Bluesky) — cross-credit overlap (`HD 31560`, `TOI-1416`) and share the length-7 shard locator if they pull `RvsEpochParametersSingle`.
2. **DuckDB / Python astronomy-data tooling maintainers** (maintainers of `astroquery`, `gaiadr3`/`gaiadr4` notebooks, DuckDB `httpfs` astronomy demos, or Parquet-CDN tutorials) — offer the `1,788`-region exact `RvsEpochParametersSingle` map (lengths `3..7`) and the JS `uint64` rounding test case as a minimal bug note.
3. **Ground-based RV & exoplanet-vetting researchers** (authors posting DR4-era follow-up threads on `HD 31560`, `HD 9540`, `HIP 14614`, `HIP 4801`, or `TOI-1416` on arXiv/Bluesky/X) — flag the `HIP 14614` `HARPS-03` `FWHMDRS` confound + `HARPS-15` continuing rise, or ask nothing beyond sharing the clean VizieR CSVs.
4. **Scientific data-engineering & reproducibility bloggers** (engineers writing about `uint64` IDs in JS, HTTP Range Parquet partitioning, or public erratum logs / scientific software audits) — share the `CHANGELOG.md` progression (`v0.1.0` → `v0.1.9`) as a concrete case study.
5. **OpenAstronomy / GSoC 2027 mentors & package maintainers** (contributors actively triaging issues on `astropy`, `astroquery`, `lightkurve`, or `stingray`) — build rapport via real small bug-fix PRs first starting Jan 10, 2027 rather than cold-DMing about grants or GSoC.
