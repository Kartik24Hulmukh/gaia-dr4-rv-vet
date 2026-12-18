"""gaia-dr4-rv-vet: Deterministic RV self-consistency veto for Gaia DR4 astrometric orbits."""
from .vet import VetResult, fit_free_phase_sinusoid, kepler_k1_ms, min_abs_sin_i_3sigma, vet_orbit
from .cdn import locate_region, load_region_map

__all__ = [
    "VetResult",
    "kepler_k1_ms",
    "min_abs_sin_i_3sigma",
    "vet_orbit",
    "fit_free_phase_sinusoid",
    "locate_region",
    "load_region_map",
]
__version__ = "0.1.0"
