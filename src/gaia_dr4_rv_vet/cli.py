"""Command-line interface for gaia-dr4-rv-vet."""
from __future__ import annotations

import argparse
import json
import re
import sys
from importlib import resources

from .cdn import locate_region, normalize_dr4_source_id

DATA_DIR = resources.files("gaia_dr4_rv_vet").joinpath("data")
_ID_LIKE_RE = re.compile(r"^(?:(?:Gaia[\s_-]*)?DR[34](?:[\s:_-]|$)|GDR3(?:[\s:_-]|$)|[0-9]+$)", re.IGNORECASE)


def _load_json(name: str):
    return json.loads(DATA_DIR.joinpath(name).read_text(encoding="utf-8"))


def _norm_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _match_alias(census: list[dict], raw: str) -> dict | None:
    """Match exact alias, EC ID, known_system, or slash-separated token; reject empty or partial matches."""
    q = _norm_ws(raw).lower()
    if not q:
        raise ValueError("Empty query; pass a star name, exact alias token, or Gaia DR4 source_id.")
    for r in census:
        alias = _norm_ws(r.get("alias") or "")
        ec_id = _norm_ws(r.get("gaia_ec_id") or "")
        known = _norm_ws(r.get("known_system") or "")
        if (
            (alias and alias.lower() == q)
            or (ec_id and ec_id.lower() == q)
            or (known and known.lower() == q)
            or (alias and any(_norm_ws(tok).lower() == q for tok in alias.split("/")))
            or (known and any(_norm_ws(tok).lower() == q for tok in known.split("/")))
        ):
            return r
    partials: list[str] = []
    seen: set[str] = set()
    for r in census:
        alias = _norm_ws(r.get("alias") or "")
        ec_id = _norm_ws(r.get("gaia_ec_id") or "")
        known = _norm_ws(r.get("known_system") or "")
        if (alias and q in alias.lower()) or (ec_id and q in ec_id.lower()) or (known and q in known.lower()):
            label = alias or ec_id or known
            if ec_id and ec_id.lower() != label.lower() and q in ec_id.lower():
                label = f"{label} [{ec_id}]"
            if label and label not in seen:
                seen.add(label)
                partials.append(label)
    if partials:
        sample = ", ".join(partials[:5])
        raise ValueError(
            f"Ambiguous or partial alias {raw!r}; pass a full star name, exact alias token, "
            f"or Gaia DR4 source_id (partial matches: {sample})."
        )
    return None


def cmd_audit(_args: argparse.Namespace) -> int:
    s = _load_json("summary.json")
    print(json.dumps(s, indent=2))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    raw = str(args.source_id).strip()
    census = _load_json("dr4_346_census.json")
    if _ID_LIKE_RE.match(raw):
        sid = normalize_dr4_source_id(raw)
        match = next((r for r in census if r["source_id"] == sid), None)
        if match:
            print(json.dumps(match, indent=2))
            return 0
        print(json.dumps({"source_id": sid, "in_precomputed_346_census": False, "cdn_location": locate_region(sid)}, indent=2))
        return 0
    match = _match_alias(census, raw)
    if match:
        print(json.dumps(match, indent=2))
        return 0
    sid = normalize_dr4_source_id(raw)
    print(json.dumps({"source_id": sid, "in_precomputed_346_census": False, "cdn_location": locate_region(sid)}, indent=2))
    return 0


def cmd_shard(args: argparse.Namespace) -> int:
    sid = normalize_dr4_source_id(args.source_id)
    info = locate_region(sid)
    if args.sql:
        print(info["duckdb_sql"])
    else:
        print(json.dumps(info, indent=2))
    return 0


def cmd_epochs(args: argparse.Namespace) -> int:
    sid = normalize_dr4_source_id(args.source_id)
    info = locate_region(sid)
    try:
        import duckdb
    except ImportError:
        print("duckdb is required for live epoch streaming: pip install duckdb", file=sys.stderr)
        print("\nOr run this SQL directly:\n" + info["duckdb_sql"], file=sys.stderr)
        return 2
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute("SET http_timeout=60000;")
    cur = con.execute(
        f"SELECT source_id, obs_time_rv, radial_velocity, radial_velocity_error, rv_validity_flag, rv_assumed_sb2 "
        f"FROM read_parquet({info['urls']}) WHERE source_id = {int(sid)}"
    )
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    print(json.dumps({"source_id": sid, "region": info["region"], "n_rows": len(rows), "epochs": rows}, indent=2, default=str))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="gaia-dr4-rv-vet", description="Deterministic RV self-consistency veto for Gaia DR4 astrometric orbits.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("audit", help="Print the 346/31/24 catalog audit summary")
    p_chk = sub.add_parser("check", help="Check a Gaia DR4 source_id or star alias (e.g., 'HD 9540')")
    p_chk.add_argument("source_id")
    p_sh = sub.add_parser("shard", help="Locate exact ESA CDN Parquet shard(s) for any Gaia DR4 source_id")
    p_sh.add_argument("source_id")
    p_sh.add_argument("--sql", action="store_true", help="Output only DuckDB SQL")
    p_ep = sub.add_parser("epochs", help="Stream live epoch RVs from ESA CDN via DuckDB")
    p_ep.add_argument("source_id")
    args = ap.parse_args(argv)
    try:
        return {"audit": cmd_audit, "check": cmd_check, "shard": cmd_shard, "epochs": cmd_epochs}[args.cmd](args)
    except (ValueError, LookupError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
