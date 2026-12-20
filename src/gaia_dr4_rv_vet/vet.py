"""Core deterministic RV self-consistency vetting engine for Gaia DR4 astrometric orbits."""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

# Exact IAU 2015 nominal physical constants
GM_SUN_M3_S2 = 1.3271244e20
GM_JUP_M3_S2 = 1.2668653e17
AU_M = 1.495978707e11
R_SUN_M = 6.957e8
SEC_PER_JULIAN_YEAR = 365.25 * 86400.0
M_SUN_OVER_M_JUP = GM_SUN_M3_S2 / GM_JUP_M3_S2  # 1047.5655146604772
# K1 prefactor for (P / 365.25 d)^(-1/3) * (m2 / M_Jup) * |sin i| * ((m1 + m2) / M_sun)^(-2/3) / sqrt(1 - e^2)
K1_PREFACTOR_MS = (
    ((2.0 * math.pi / SEC_PER_JULIAN_YEAR) ** (1.0 / 3.0))
    * GM_JUP_M3_S2
    / (GM_SUN_M3_S2 ** (2.0 / 3.0))
)  # 28.432474... m/s


def kepler_k1_ms(
    period_d: float,
    m1_msun: float,
    m2_msun: float,
    ecc: float = 0.0,
    sin_i: float = 1.0,
) -> float:
    """Primary Keplerian RV semi-amplitude K1 (m/s) from exact IAU 2015 GM_sun / GM_jup."""
    if period_d <= 0.0 or (m1_msun + m2_msun) <= 0.0:
        raise ValueError("period_d and total mass must be positive")
    m2_mjup = m2_msun * M_SUN_OVER_M_JUP
    e_fac = math.sqrt(max(1.0 - ecc * ecc, 1e-6))
    return (
        K1_PREFACTOR_MS
        * (period_d / 365.25) ** (-1.0 / 3.0)
        * (m2_mjup * abs(sin_i))
        * ((m1_msun + m2_msun) ** (-2.0 / 3.0))
        / e_fac
    )


def roche_e_max(
    period_d: float,
    m1_msun: float,
    m2_msun: float,
    r_star_rsun: float,
    min_rp_rstar: float = 2.0,
) -> float:
    """Maximum physical eccentricity enforcing periastron r_p = a*(1-e) >= min_rp_rstar * R_*."""
    if period_d <= 0.0 or (m1_msun + m2_msun) <= 0.0 or r_star_rsun <= 0.0:
        raise ValueError("period_d, total mass, and r_star_rsun must be positive")
    p_s = period_d * 86400.0
    a_m = ((GM_SUN_M3_S2 * (m1_msun + m2_msun) * p_s * p_s) / (4.0 * math.pi * math.pi)) ** (1.0 / 3.0)
    a_rsun = a_m / R_SUN_M
    return max(0.0, 1.0 - (min_rp_rstar * r_star_rsun) / a_rsun)


def solve_kepler(mean_anomaly_rad: float, ecc: float, iters: int = 40) -> float:
    """Solve M = E - e*sin(E) for eccentric anomaly E via Newton-Raphson (stdlib-only)."""
    e = max(0.0, min(ecc, 0.999))
    m = mean_anomaly_rad % (2.0 * math.pi)
    if e > 0.8:
        ea = min(m + 0.85 * e, math.pi) if m < math.pi else max(m - 0.85 * e, math.pi)
    else:
        ea = m
    for _ in range(iters):
        step = (ea - e * math.sin(ea) - m) / (1.0 - e * math.cos(ea))
        ea -= step
        if abs(step) < 1e-12:
            break
    return ea


def kepler_rv_ms(phase: float, k_ms: float, ecc: float, omega_deg: float) -> float:
    """Primary Keplerian RV offset (m/s) relative to systemic velocity gamma."""
    e = max(0.0, min(ecc, 0.999))
    ea = solve_kepler(2.0 * math.pi * phase, e)
    nu = 2.0 * math.atan2(math.sqrt(1.0 + e) * math.sin(0.5 * ea), math.sqrt(1.0 - e) * math.cos(0.5 * ea))
    om = math.radians(omega_deg)
    return k_ms * (math.cos(nu + om) + e * math.cos(om))


def min_abs_sin_i_3sigma(inc_deg: float, inc_err_deg: float) -> float:
    """Worst-case minimum |sin(i)| across [inc - 3*err, inc + 3*err]; 0 if 0 or 180 deg is inside."""
    lo = inc_deg - 3.0 * inc_err_deg
    hi = inc_deg + 3.0 * inc_err_deg
    if lo <= 0.0 or hi >= 180.0:
        return 0.0
    return min(abs(math.sin(math.radians(lo))), abs(math.sin(math.radians(hi))))


@dataclass(frozen=True)
class VetResult:
    source_id: str
    status: str  # refuted_3sig | nominal_only | face_on_unconstrained | rv_const_unflagged | rv_variable
    two_k1_nom_ms: float
    two_k1_3sig_ms: float
    rv_amp_ms: float
    snr_nom: float
    snr_3sig: float
    min_sin_i_3sig: float
    ratio_3sig: float
    conditions: dict[str, bool]

    def to_dict(self) -> dict:
        return asdict(self)


def vet_orbit(
    *,
    source_id: str,
    period_d: float,
    ecc: float,
    inc_deg: float,
    inc_err_deg: float,
    m1_msun: float,
    m2_lower_msun: float,
    n_rv: int,
    rv_amp_robust_kms: float,
    rv_mean_err_robust_kms: float,
    rv_chisq_pvalue: float,
    rv_time_duration_d: float,
    err_floor_ms: float = 50.0,
) -> VetResult:
    """Evaluate the 4-condition Gaia DR4 internal RV self-consistency veto."""
    rv_amp_ms = rv_amp_robust_kms * 1000.0
    rv_err_ms = max(rv_mean_err_robust_kms * 1000.0, err_floor_ms)

    sini_nom = abs(math.sin(math.radians(inc_deg)))
    sini_3s = min_abs_sin_i_3sigma(inc_deg, inc_err_deg)

    k1_nom = kepler_k1_ms(period_d, m1_msun, m2_lower_msun, ecc, sini_nom)
    k1_3s = kepler_k1_ms(period_d, m1_msun, m2_lower_msun, ecc, sini_3s)

    snr_nom = (k1_nom / math.sqrt(2.0)) * math.sqrt(max(n_rv, 0)) / rv_err_ms
    snr_3s = (k1_3s / math.sqrt(2.0)) * math.sqrt(max(n_rv, 0)) / rv_err_ms

    rv_flat = rv_chisq_pvalue > 0.05
    multi_cycle = rv_time_duration_d > 1.5 * period_d
    amp_gap_nom = (2.0 * k1_nom) >= 1.5 * max(rv_amp_ms, 1.0)
    amp_gap_3s = (2.0 * k1_3s) >= 1.5 * max(rv_amp_ms, 1.0)
    snr_ok_nom = snr_nom >= 5.0
    snr_ok_3s = snr_3s >= 5.0

    if rv_flat and multi_cycle and amp_gap_3s and snr_ok_3s:
        status = "refuted_3sig"
    elif rv_flat and multi_cycle and amp_gap_nom and snr_ok_nom:
        status = "nominal_only"
    elif sini_3s == 0.0:
        status = "face_on_unconstrained"
    elif rv_flat:
        status = "rv_const_unflagged"
    else:
        status = "rv_variable"

    return VetResult(
        source_id=str(source_id),
        status=status,
        two_k1_nom_ms=round(2.0 * k1_nom, 1),
        two_k1_3sig_ms=round(2.0 * k1_3s, 1),
        rv_amp_ms=round(rv_amp_ms, 1),
        snr_nom=round(snr_nom, 1),
        snr_3sig=round(snr_3s, 1),
        min_sin_i_3sig=round(sini_3s, 3),
        ratio_3sig=round((2.0 * k1_3s) / max(rv_amp_ms, 1.0), 2),
        conditions={
            "rv_chisq_p_gt_0.05": rv_flat,
            "duration_gt_1.5P": multi_cycle,
            "2K1_3sig_ge_1.5x_rv_amp": amp_gap_3s,
            "snr_3sig_ge_5": snr_ok_3s,
        },
    )


def fit_free_phase_sinusoid(t: list[float], y_kms: list[float], sy_kms: list[float], period_d: float) -> dict:
    """Weighted linear least-squares fit of y = gamma + A*cos(w*t) + B*sin(w*t) (stdlib-only!)."""
    if len(t) < 4 or not (len(t) == len(y_kms) == len(sy_kms)):
        raise ValueError("Need >=4 equal-length epoch observations")
    w_ang = 2.0 * math.pi / period_d
    # Build 3x3 normal matrix Xt W X and RHS Xt W y
    m = [[0.0] * 3 for _ in range(3)]
    rhs = [0.0] * 3
    for ti, yi, si in zip(t, y_kms, sy_kms):
        if si <= 0.0:
            raise ValueError(f"Epoch RV uncertainties must be strictly positive (got {si})")
        wt = 1.0 / (si * si)
        row = (1.0, math.cos(w_ang * ti), math.sin(w_ang * ti))
        for i in range(3):
            rhs[i] += wt * row[i] * yi
            for j in range(3):
                m[i][j] += wt * row[i] * row[j]

    # Invert 3x3 matrix via cofactor expansion (exact, zero numpy dependency)
    def det3(a):
        return (
            a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
            - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
            + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
        )

    d = det3(m)
    if abs(d) < 1e-18:
        raise ValueError("Singular phase design matrix")
    cov = [[0.0] * 3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            minor = [
                [m[r][c] for c in range(3) if c != j]
                for r in range(3)
                if r != i
            ]
            sign = -1.0 if ((i + j) % 2) else 1.0
            cov[j][i] = sign * (minor[0][0] * minor[1][1] - minor[0][1] * minor[1][0]) / d
    beta = [sum(cov[i][j] * rhs[j] for j in range(3)) for i in range(3)]
    k_fit_kms = math.hypot(beta[1], beta[2])
    # Conservative max eigenvalue of 2x2 covariance block for (A, B)
    c11, c12, c22 = cov[1][1], cov[1][2], cov[2][2]
    tr = c11 + c22
    disc = math.sqrt(max((c11 - c22) ** 2 + 4.0 * c12 * c12, 0.0))
    max_eig = 0.5 * (tr + disc)
    sig_k_kms = math.sqrt(max(max_eig, 0.0))

    phases = sorted(((ti - min(t)) / period_d) % 1.0 for ti in t)
    gaps = [phases[i + 1] - phases[i] for i in range(len(phases) - 1)] + [phases[0] + 1.0 - phases[-1]]
    return {
        "gamma_kms": beta[0],
        "k_fit_ms": k_fit_kms * 1000.0,
        "sig_k_ms": sig_k_kms * 1000.0,
        "k_3sig_ul_ms": (k_fit_kms + 3.0 * sig_k_kms) * 1000.0,
        "max_phase_gap": max(gaps),
    }
