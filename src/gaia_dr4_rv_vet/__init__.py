"""gaia-dr4-rv-vet: Deterministic RV self-consistency veto for Gaia DR4 astrometric orbits."""
from .vet import (
    GM_JUP_M3_S2,
    GM_SUN_M3_S2,
    K1_PREFACTOR_MS,
    M_SUN_OVER_M_JUP,
    VetResult,
    fit_free_phase_sinusoid,
    kepler_k1_ms,
    min_abs_sin_i_3sigma,
    roche_e_max,
    vet_orbit,
)
from .cdn import locate_region, load_region_map, normalize_dr4_source_id

__all__ = [
    "GM_SUN_M3_S2",
    "GM_JUP_M3_S2",
    "M_SUN_OVER_M_JUP",
    "K1_PREFACTOR_MS",
    "VetResult",
    "kepler_k1_ms",
    "roche_e_max",
    "min_abs_sin_i_3sigma",
    "vet_orbit",
    "fit_free_phase_sinusoid",
    "locate_region",
    "load_region_map",
    "normalize_dr4_source_id",
]
__version__ = "0.1.4"
