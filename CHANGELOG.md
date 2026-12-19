# Changelog

All notable changes to `gaia-dr4-rv-vet` follow *"Software that shows its work."*

## `v0.1.1` — 2026-12-19 (Pre-Launch Self-Audit Erratum)

Before submitting external curator tickets, *RNAAS*, or public launch posts, we ran an adversarial read-only audit against live ESA Gaia DR4 TAP (`SELECT *`) and raw NASA `EMIT` GeoTIFFs, caught shortcuts in `v0.1.0`, and fixed every one publicly:

### Fixed (Scientific & Statistical)
- **`arg_periastron` column-name bug:** `analyze_all24_real_epoch_rvs.py` queried `arg_periastron_deg` instead of the real ESA DR4 column **`arg_periastron`** (degrees), silently defaulting `ω = 0°`, while `v0.1.0` headlines/Fig 1/`web/app.js` plotted circular sinusoids. Upgraded to a **3-tier eccentric Keplerian refit** using the pinned live DR4 snapshot (`hunt1aa_dr4_24_real_omega_tp.json`):
  - **Tier A — Exact DR4 `(T₀, ω)` / `(T₀, ω+180°)`:** **`24/24 ≥ 8.00σ`** (`20–21/24 ≥ 11σ`; `HD 31560` **`184.2σ`**, `HD 9540` **`174.9σ`**, `1630671234001136128` **`10.3–13.2σ`**)
  - **Tier B — Real DR4 `arg_periastron`, floating `T₀`:** **`24/24 ≥ 6.22σ`** (`16/24 ≥ 11σ`; `HD 31560` **`183.1σ` #1**, `HD 9540` **`103.5σ` #2**, `1630671234001136128` **`9.61σ`**, bottom `210975940407741312` **`6.22σ`**)
  - **Tier C — Adversarial unconstrained free-`(T₀, ω)`:** **`23/24 ≥ 5.65σ`** (`14/24 ≥ 11σ`; `1630671234001136128` drops to **`2.86σ`** only if `ω` is freed away from DR4's published `72.0° ± 7.4°`)
- **Added `rv_used = 3` verification (`24/24`):** Per ESA DR4 datamodel §25.10.12, `bit0 = 1` (RV available) and `bit1 = 1` (used to correct perspective acceleration `μ_r`), confirming Gaia's own astrometry pipeline already held these flat RVs.
- **Oversampled Lomb–Scargle periodogram (`Δf = 1 / 4T`):** Fixed `v0.1.0`'s undersampled 4,000-point linear grid. Updated max `Δχ²` from `17.8` → **`23.19`** (`HD 9540 @ 2.8461 d`, `K_pk = 160.4 m/s` vs `7,215.5 m/s` predicted, `χ²_red = 1.023`, single-star `FAP = 0.035`, 24-star `FAP = 0.577` — still consistent with pure noise; `4/24 > 17.8`).
- **Korpezhe `EMIT` spatial-null p-value:** Replaced `v0.1.0`'s invalid i.i.d. binomial (`p = 7.27×10⁻²²`) with the **empirical scene-wide `7×7` box null across `1,744,755` valid windows** (`1-lag` autocorr `dx = 0.3135, dy = 0.3034`, `SNR_MAD = 0.6851`): **`tan-...-C` (`681.9 kg/h`, `5.89σ`, `10` px `7×7` / `12` conn.)** gives **`p_emp = 4.28×10⁻⁴`** (9-trial `p = 3.85×10⁻³`); `Q/U = 79.6 g/m`.
- **`Gaia-14 AB b` & `NGC 253` precision notes:** Added explicit 3-mass derivation (`M_A=0.987`, `M_B=0.335`, `M_p=0.0194 M_sun`) and `NGC 253` dual p-values (`19-bin χ²=234.90 → p=9.46×10⁻⁴⁰`, `p_binom=3.94×10⁻²³`, `p_fwer=1.81×10⁻¹³`).

### Fixed (Code, UI, Citations & Hygiene)
- `vet.py`: returned fitted intercept `beta[0]` (instead of `wy/wsum`) for `gamma_kms`, tightened `K₁` constant to IAU 2015 `28.4144`, added stdlib `solve_kepler` & `kepler_rv_ms`.
- `web/app.js` & `docs/assets/fig1_gaia_dr4_refuted_orbits.png`: plot true eccentric Keplerian RV curves using real DR4 `arg_periastron`, promoted `HD 31560` to #1 anchor, added `m2_lower` null guard on live TAP queries, and surfaced 3-tier `σ` + `rv_used=3` in receipts.
- `tests/test_vet_and_cdn.py`: added `dr4_31_flagged.csv` sync check and `v0.1.1` eccentric Keplerian / `rv_used=3` / dead-URL regression test.
- Replaced dead `github.com/skydex/findings` (`HTTP 404`) with live canonical credit `https://skydex.org/gaia-dr4-bdasoi-00278-00101-refuted` (Ajinkya Mulay, `@thehimalayanleo`, Dec 10, 2026, `commit 314d71c`).
- Added full DOIs/arXiv IDs in `paper/rnaas_draft.md`, cleaned `[URL]` / `"replace with..."` placeholders in `launch/SHOW_HN_LINKEDIN_X.md`, and extended CI secret hygiene scan to `.toml`, `.cff`, `.csv`, `.txt`.

## `v0.1.0` — 2026-12-19
- Initial public release (Zenodo `10.5281/zenodo.25400848`, concept `10.5281/zenodo.25400847`).
