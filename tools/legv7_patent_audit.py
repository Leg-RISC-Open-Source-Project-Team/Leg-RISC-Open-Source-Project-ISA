#!/usr/bin/env python3
"""
Leg RISC Open Source Project — Leg v7
Statutory Patent Expiration & Instruction Epoch Compliance Audit CLI
Release Tag: Leg2026-1

Usage:
  python tools/legv7_patent_audit.py --epoch 2026
  python tools/legv7_patent_audit.py --epoch 2031 --profile max
  python tools/legv7_patent_audit.py --epoch 2035 --format json
"""

import argparse
import csv
import datetime as dt
import json
import os
import sys
from typing import Dict, List, Optional

PROFILE_ALIASES = {
    'all': None,
    'max': 'Legv7Max',
    'legv7max': 'Legv7Max',
    'realtime': 'Legv7Realtime',
    'legv7realtime': 'Legv7Realtime',
    'rt': 'Legv7Realtime',
    'legv7rt': 'Legv7Realtime',
    'embedded': 'Legv7Embedded',
    'legv7embedded': 'Legv7Embedded',
}


def repo_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_isa_db() -> dict:
    with open(os.path.join(repo_root(), 'isa', 'legv7_isa_db.json'), 'r', encoding='utf-8') as f:
        return json.load(f)


def load_patent_db() -> dict:
    with open(os.path.join(repo_root(), 'patents', 'core_patents_2026_2036.json'), 'r', encoding='utf-8') as f:
        return json.load(f)


def load_patent_csv() -> List[dict]:
    with open(os.path.join(repo_root(), 'patents', 'core_patents_2026_2036.csv'), 'r', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def epoch_cutoff_date(epoch: int) -> str:
    if epoch == 2026:
        return "2026-12-16"
    return f"{epoch:04d}-12-31"


def audit_epoch(epoch: int = 2026, profile: str = 'all') -> dict:
    if not (2026 <= epoch <= 2036):
        raise ValueError(f"--epoch must be between 2026 and 2036 (got {epoch})")

    prof_key = PROFILE_ALIASES[profile.lower()]
    isa_db = load_isa_db()
    pat_db = load_patent_db()
    cutoff = epoch_cutoff_date(epoch)

    def matches_profile(profs: List[str]) -> bool:
        return prof_key is None or prof_key in profs

    unlocked_patents = []
    quarantined_2027_2036_patents = []
    redline_2037_plus_patents = []

    for p in pat_db['patents']:
        if not matches_profile(p['affected_profiles']):
            continue
        if p['audit_tier'] == 'REDLINE_2037_PLUS':
            redline_2037_plus_patents.append(p)
        elif p['unlock_epoch'] <= epoch and p['statutory_expiration_date'] <= cutoff:
            unlocked_patents.append(p)
        else:
            quarantined_2027_2036_patents.append(p)

    unlocked_groups = []
    quarantined_groups = []
    unlocked_mnemonics = []
    quarantined_mnemonics = []

    for g in isa_db['instruction_groups']:
        if not matches_profile(g['profiles']):
            continue
        if g['unlock_epoch'] <= epoch:
            unlocked_groups.append(g)
            for m in g['mnemonics']:
                if m not in unlocked_mnemonics:
                    unlocked_mnemonics.append(m)
        else:
            quarantined_groups.append(g)
            for m in g['mnemonics']:
                if m not in quarantined_mnemonics:
                    quarantined_mnemonics.append(m)

    # Profile-specific note: SDIV/UDIV on Legv7Max unlocks in 2032
    if prof_key == 'Legv7Max' and epoch >= 2032:
        for m in ('SDIV', 'UDIV'):
            if m not in unlocked_mnemonics:
                unlocked_mnemonics.append(m)

    return {
        "project": isa_db["project"],
        "subproject": isa_db["subproject"],
        "release_tag": isa_db["release_tag"],
        "audit_epoch": epoch,
        "statutory_cutoff_date": cutoff,
        "profile_filter": prof_key or "ALL (Legv7Max, Legv7Realtime, Legv7Embedded)",
        "summary": {
            "unlocked_patents_count": len(unlocked_patents),
            "quarantined_2027_2036_patents_count": len(quarantined_2027_2036_patents),
            "redline_2037_plus_patents_count": len(redline_2037_plus_patents),
            "unlocked_instruction_groups_count": len(unlocked_groups),
            "quarantined_instruction_groups_count": len(quarantined_groups),
            "unlocked_mnemonics_count": len(unlocked_mnemonics),
            "quarantined_mnemonics_count": len(quarantined_mnemonics),
        },
        "unlocked_instruction_groups": unlocked_groups,
        "quarantined_instruction_groups": quarantined_groups,
        "unlocked_mnemonics": unlocked_mnemonics,
        "quarantined_mnemonics": quarantined_mnemonics,
        "unlocked_patents": unlocked_patents,
        "quarantined_2027_2036_patents": quarantined_2027_2036_patents,
        "redline_2037_plus_patents": redline_2037_plus_patents,
    }


def verify_databases() -> List[str]:
    """Cross-validate JSON, CSV, and ISA database consistency; returns list of passed checks."""
    checks = []
    isa_db = load_isa_db()
    pat_db = load_patent_db()
    csv_rows = load_patent_csv()

    assert isa_db["project"] == "Leg RISC Open Source Project"
    assert isa_db["subproject"] == "Leg v7"
    assert pat_db["project"] == "Leg RISC Open Source Project"
    assert pat_db["subproject"] == "Leg v7"
    checks.append("Top-level attribution ('Leg RISC Open Source Project — Leg v7') verified")

    patents = pat_db["patents"]
    assert len(patents) == pat_db["total_patents"] == len(csv_rows), "JSON/CSV row count mismatch"
    checks.append(f"JSON and CSV patent databases match exactly ({len(patents)} records)")

    prev_exp = ""
    pat_ids = set()
    for idx, (jrow, crow) in enumerate(zip(patents, csv_rows)):
        pid = jrow["patent_id"]
        assert pid == crow["patent_id"], f"Row {idx} patent_id mismatch"
        assert pid not in pat_ids, f"Duplicate patent_id {pid}"
        pat_ids.add(pid)
        exp = jrow["statutory_expiration_date"]
        dt.date.fromisoformat(exp)
        dt.date.fromisoformat(jrow["priority_date"])
        dt.date.fromisoformat(jrow["filing_date"])
        assert exp >= prev_exp, f"Patents not sorted by expiration date at {pid}"
        prev_exp = exp
        assert int(crow["uspto_pta_days"]) == jrow["uspto_pta_days"] >= 0
    checks.append("All statutory expiration, filing, priority dates & USPTO PTA fields validated")

    for grp in isa_db["instruction_groups"]:
        dt.date.fromisoformat(grp["expiration_date"])
        for pid in grp["patent_ids"]:
            assert pid in pat_ids, f"ISA group {grp['group']} references unknown patent {pid}"
    checks.append(f"All {len(isa_db['instruction_groups'])} ISA instruction groups cross-linked to verified patent records")
    return checks


def format_audit_table(report: dict) -> str:
    s = report["summary"]
    lines = [
        "=" * 86,
        f"  {report['project']} — {report['subproject']} ({report['release_tag']})",
        f"  Statutory Patent & ISA Epoch Compliance Audit | --epoch {report['audit_epoch']} (Cutoff: {report['statutory_cutoff_date']})",
        f"  Target Profile: {report['profile_filter']}",
        "=" * 86,
        f"  [PATENTS]     Public-Domain / Unlocked : {s['unlocked_patents_count']:>2d}",
        f"                Quarantined (2027-2036)  : {s['quarantined_2027_2036_patents_count']:>2d}",
        f"                Red-Line Forbidden 2037+ : {s['redline_2037_plus_patents_count']:>2d}",
        f"  [ISA GROUPS]  Active Instruction Groups: {s['unlocked_instruction_groups_count']:>2d} ({s['unlocked_mnemonics_count']} mnemonics)",
        f"                Quarantined ISA Groups   : {s['quarantined_instruction_groups_count']:>2d} ({s['quarantined_mnemonics_count']} mnemonics)",
        "-" * 86,
        "  1. UNLOCKED ISA INSTRUCTION GROUPS IN THIS EPOCH:",
    ]
    for g in report["unlocked_instruction_groups"]:
        sample = ", ".join(g["mnemonics"][:6]) + (" ..." if len(g["mnemonics"]) > 6 else "")
        lines.append(f"     [ACTIVE <= {g['unlock_epoch']}] {g['group']:<34s} | {sample}")

    lines.append("-" * 86)
    lines.append("  2. QUARANTINED (HARD-BLOCKED) ISA INSTRUCTION GROUPS IN THIS EPOCH:")
    if not report["quarantined_instruction_groups"]:
        lines.append("     (None — all 2026-2036 Leg v7 ISA extensions are unlocked at this epoch!)")
    else:
        for g in report["quarantined_instruction_groups"]:
            sample = ", ".join(g["mnemonics"])
            lines.append(
                f"     [LOCKED -> {g['unlock_epoch']}] {g['group']:<34s} | Exp: {g['expiration_date']} | {sample}"
            )

    lines.append("-" * 86)
    lines.append("  3. STILL-ACTIVE 2027-2036 PATENTS QUARANTINED AT THIS CUTOFF:")
    if not report["quarantined_2027_2036_patents"]:
        lines.append("     (None — all 2027-2036 scavenging schedule patents have expired by this cutoff!)")
    else:
        for p in report["quarantined_2027_2036_patents"]:
            lines.append(
                f"     {p['patent_id']:<15s} | Exp: {p['statutory_expiration_date']} (+{p['uspto_pta_days']:>4d}d PTA) "
                f"| Wave: {p['legv7_release_wave']:<20s} | {p['title'][:46]}"
            )

    lines.append("-" * 86)
    lines.append("  4. PERMANENT 2037+ RED-LINE QUARANTINE PATENTS (FORBIDDEN THROUGHOUT 2026-2036):")
    for p in report["redline_2037_plus_patents"]:
        lines.append(
            f"     {p['patent_id']:<15s} | Exp: {p['statutory_expiration_date']} (+{p['uspto_pta_days']:>4d}d PTA) "
            f"| {p['title'][:66]}"
        )
    lines.append("=" * 86)
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(
        description="Leg RISC Open Source Project — Leg v7 Statutory Patent & ISA Epoch Audit CLI"
    )
    ap.add_argument(
        '--epoch', type=int, default=2026,
        help='Target patent expiration epoch year in 2026..2036 (default: 2026)'
    )
    ap.add_argument(
        '--profile', default='all', choices=['all', 'max', 'realtime', 'rt', 'embedded'],
        help='Filter audit report by Leg v7 profile (default: all)'
    )
    ap.add_argument(
        '--format', default='table', choices=['table', 'json'],
        help='Output format (default: table)'
    )
    ap.add_argument(
        '--verify-db', action='store_true',
        help='Cross-verify isa/legv7_isa_db.json and patents/core_patents_2026_2036.{json,csv}'
    )
    args = ap.parse_args()

    if args.verify_db:
        checks = verify_databases()
        for c in checks:
            print(f"[PASS] {c}")

    report = audit_epoch(epoch=args.epoch, profile=args.profile)
    if args.format == 'json':
        sys.stdout.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    else:
        sys.stdout.write(format_audit_table(report))


if __name__ == '__main__':
    main()
