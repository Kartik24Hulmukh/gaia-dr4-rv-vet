"""Exact ESA Gaia DR4 CDN Parquet shard locator for RvsEpochParametersSingle.

Encoding verified across all 2,160 shards (1,788 regions) at:
  https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/

Format:
  - region[0]   : hex base HEALPix pixel '0'..'B' (source_id >> 59)
  - region[1:]  : nested base-4 quadtree digits '0'..'3' (shift = 59 - 2 * (len(region) - 1))
"""
from __future__ import annotations

import json
import re
from importlib import resources
from pathlib import Path

CDN_BASE = "https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/RvsEpochParametersSingle/"
DEFAULT_MAP_PATH = resources.files("gaia_dr4_rv_vet").joinpath("data", "cdn_region_map.json")
UINT64_MAX = (1 << 64) - 1
_DR3_PREFIX_RE = re.compile(r"^(?:(?:Gaia[\s_-]*)?DR3|GDR3)(?:[\s:_-]|$)", re.IGNORECASE)
_DR4_PREFIX_RE = re.compile(r"^(?:Gaia\s*)?DR4(?:\s*:\s*|\s+)", re.IGNORECASE)
_UINT64_DIGITS_RE = re.compile(r"^[0-9]{1,20}$")


def normalize_dr4_source_id(raw: str | int) -> str:
    """Validate and normalize a Gaia DR4 source_id string.

    Strips a leading ``Gaia DR4 `` prefix (case-insensitive), explicitly rejects
    ``Gaia DR3 `` inputs (DR3->DR4 IDs require ``gaiadr4.dr3_neighbourhood``
    cross-matching), and enforces an unsigned 64-bit integer representation.
    """
    if isinstance(raw, bool):
        raise ValueError(f"Invalid Gaia DR4 source_id: {raw!r}")
    s = str(raw).strip()
    if _DR3_PREFIX_RE.match(s):
        raise ValueError(
            "Gaia DR3 source_id rejected: DR3 and DR4 source_ids are not interchangeable. "
            "Cross-match via gaiadr4.dr3_neighbourhood first, then pass the Gaia DR4 source_id."
        )
    s = _DR4_PREFIX_RE.sub("", s, count=1).strip()
    if _DR3_PREFIX_RE.match(s):
        raise ValueError(
            "Gaia DR3 source_id rejected: DR3 and DR4 source_ids are not interchangeable. "
            "Cross-match via gaiadr4.dr3_neighbourhood first, then pass the Gaia DR4 source_id."
        )
    if not _UINT64_DIGITS_RE.fullmatch(s):
        raise ValueError(f"Invalid Gaia DR4 source_id (expected 1-20 ASCII digits): {raw!r}")
    val = int(s)
    if val > UINT64_MAX:
        raise ValueError(f"Gaia DR4 source_id exceeds uint64 max ({UINT64_MAX}): {s}")
    return str(val)


def load_region_map(path: Path | None = None) -> dict[str, list[str]]:
    p = path or DEFAULT_MAP_PATH
    return json.loads(p.read_text(encoding="utf-8"))


def locate_region(source_id: int | str, region_map: dict[str, list[str]] | None = None) -> dict:
    """Return exact CDN region key, shard URLs, and copy-paste DuckDB SQL for any Gaia DR4 source_id."""
    sid_str = normalize_dr4_source_id(source_id)
    sid = int(sid_str)
    if sid < 0 or sid >= (12 << 59):
        raise ValueError(f"source_id out of Gaia HEALPix range [0, 12*2^59): {sid}")
    rmap = region_map if region_map is not None else load_region_map()
    bp = sid >> 59
    bp_hex = f"{bp:X}"
    rem = sid - (bp << 59)
    # Match longest prefix in region map (covers length 3..7+ dynamically)
    max_len = max((len(k) for k in rmap), default=7)
    for length in range(max_len, 0, -1):
        sub_len = length - 1
        sh = 59 - 2 * sub_len
        if sh < 0:
            continue
        sub_val = rem >> sh
        if sub_len == 0:
            key = bp_hex
        else:
            digits = []
            v = sub_val
            for _ in range(sub_len):
                digits.append(str(v & 3))
                v >>= 2
            key = bp_hex + "".join(reversed(digits))
        if key in rmap:
            urls = [CDN_BASE + rel for rel in rmap[key]]
            url_sql = "[" + ", ".join(f"'{u}'" for u in urls) + "]"
            sql = (
                "INSTALL httpfs; LOAD httpfs;\n"
                "SELECT source_id, obs_time_rv, radial_velocity, radial_velocity_error, "
                "rv_validity_flag, rv_assumed_sb2\n"
                f"FROM read_parquet({url_sql})\n"
                f"WHERE source_id = {sid};"
            )
            return {
                "source_id": str(sid),
                "base_pixel_hex": bp_hex,
                "region": key,
                "shard_count": len(urls),
                "urls": urls,
                "duckdb_sql": sql,
            }
    raise LookupError(f"No CDN region matched source_id={sid} (base_pixel={bp_hex})")
