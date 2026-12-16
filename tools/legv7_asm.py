#!/usr/bin/env python3
"""
Leg RISC Open Source Project — Leg v7
Zero-Dependency Patent-Epoch-Gated Assembler, Disassembler & Compliance Checker
Release Tag: Leg2026-1 (Baseline Statutory Audit Date: 2026-12-16)

Supports:
  - Profiles: Legv7Max (max), Legv7Realtime (realtime), Legv7Embedded (embedded)
  - Encodings: .arm (A32) and .thumb (T16 / T32 mixed halfword stream)
  - Disassembly: --disasm (-d) for .bin and .hex files in A32 or T16/T32 modes
  - Patent Gate: Enforces isa/legv7_isa_db.json unlock_epoch (default: 2026)
"""

import argparse
import json
import os
import struct
import sys
from typing import Dict, List, Optional, Tuple

COND_CODES = {
    'EQ': 0x0, 'NE': 0x1, 'CS': 0x2, 'HS': 0x2, 'CC': 0x3, 'LO': 0x3,
    'MI': 0x4, 'PL': 0x5, 'VS': 0x6, 'VC': 0x7, 'HI': 0x8, 'LS': 0x9,
    'GE': 0xA, 'LT': 0xB, 'GT': 0xC, 'LE': 0xD, 'AL': 0xE, '': 0xE
}

INV_COND = {
    0x0: 'EQ', 0x1: 'NE', 0x2: 'CS', 0x3: 'CC',
    0x4: 'MI', 0x5: 'PL', 0x6: 'VS', 0x7: 'VC',
    0x8: 'HI', 0x9: 'LS', 0xA: 'GE', 0xB: 'LT',
    0xC: 'GT', 0xD: 'LE', 0xE: '', 0xF: ''
}

DP_OPCODES = {
    'AND': 0x0, 'EOR': 0x1, 'SUB': 0x2, 'RSB': 0x3,
    'ADD': 0x4, 'ADC': 0x5, 'SBC': 0x6, 'RSC': 0x7,
    'TST': 0x8, 'TEQ': 0x9, 'CMP': 0xA, 'CMN': 0xB,
    'ORR': 0xC, 'MOV': 0xD, 'BIC': 0xE, 'MVN': 0xF
}

INV_DP_OPCODES = {v: k for k, v in DP_OPCODES.items()}

T32_DP_OPCODES = {
    'AND': 0x0, 'BIC': 0x1, 'ORR': 0x2, 'MOV': 0x2, 'ORN': 0x3, 'MVN': 0x3,
    'EOR': 0x4, 'TEQ': 0x4, 'ADD': 0x8, 'CMN': 0x8, 'ADC': 0xA, 'SBC': 0xB,
    'SUB': 0xD, 'CMP': 0xD, 'RSB': 0xE, 'TST': 0x0
}

SHIFT_TYPES = {'LSL': 0, 'LSR': 1, 'ASR': 2, 'ROR': 3}
INV_SHIFT_TYPES = {0: 'LSL', 1: 'LSR', 2: 'ASR', 3: 'ROR'}

SYSM_MAP = {
    'APSR': 0, 'IAPSR': 1, 'EAPSR': 2, 'XPSR': 3, 'IPSR': 5, 'EPSR': 6, 'IEPSR': 7,
    'MSP': 8, 'PSP': 9, 'PRIMASK': 16, 'BASEPRI': 17, 'BASEPRI_MAX': 18,
    'FAULTMASK': 19, 'CONTROL': 20
}
INV_SYSM_MAP = {v: k for k, v in SYSM_MAP.items()}


class PatentQuarantineError(Exception):
    """Raised when an instruction belongs to a patent still active in the target epoch."""


class ProfileError(Exception):
    """Raised when an instruction or encoding is illegal in the selected Leg v7 profile."""


def load_isa_db() -> dict:
    here = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(os.path.dirname(here), 'isa', 'legv7_isa_db.json')
    with open(db_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def reg_name(r: int) -> str:
    return {13: 'sp', 14: 'lr', 15: 'pc'}.get(r, f"r{r}")


def parse_reg(tok: str) -> int:
    t = tok.strip().upper().rstrip('!')
    aliases = {'SP': 13, 'LR': 14, 'PC': 15, 'FP': 11, 'IP': 12}
    if t in aliases:
        return aliases[t]
    if t.startswith('R') and t[1:].isdigit():
        r = int(t[1:])
        if 0 <= r <= 15:
            return r
    raise ValueError(f"Invalid GPR register '{tok}'")


def parse_sreg(tok: str) -> int:
    t = tok.strip().upper()
    if t.startswith('S') and t[1:].isdigit():
        r = int(t[1:])
        if 0 <= r <= 31:
            return r
    raise ValueError(f"Invalid VFP single register '{tok}'")


def parse_dreg(tok: str) -> int:
    t = tok.strip().upper()
    if t.startswith('D') and t[1:].isdigit():
        r = int(t[1:])
        if 0 <= r <= 31:
            return r
    raise ValueError(f"Invalid SIMD/VFP double register '{tok}'")


def parse_dreglist(tok: str) -> List[int]:
    s = tok.strip()
    if not (s.startswith('{') and s.endswith('}')):
        raise ValueError(f"Invalid D-register list '{tok}'")
    regs: List[int] = []
    for item in s[1:-1].split(','):
        item = item.strip()
        if not item:
            continue
        if '-' in item:
            a, b = item.split('-', 1)
            da, db = parse_dreg(a), parse_dreg(b)
            regs.extend(range(da, db + 1))
        else:
            regs.append(parse_dreg(item))
    if not regs:
        raise ValueError(f"Empty D-register list '{tok}'")
    return regs


def parse_imm(tok: str, labels: Optional[Dict[str, int]] = None) -> int:
    t = tok.strip()
    if t.startswith('#'):
        t = t[1:].strip()
    if '+' in t:
        a, b = t.split('+', 1)
        return parse_imm(a, labels) + parse_imm(b, labels)
    if labels and t in labels:
        return labels[t]
    return int(t, 0)


def encode_arm_imm12(val: int) -> Optional[int]:
    val &= 0xFFFFFFFF
    for rot in range(16):
        shift = (rot * 2) % 32
        cand = ((val << shift) | (val >> ((32 - shift) % 32))) & 0xFFFFFFFF if shift else val
        if 0 <= cand <= 0xFF:
            return (rot << 8) | cand
    return None


def decode_arm_imm12(imm12: int) -> int:
    rot = ((imm12 >> 8) & 0xF) * 2
    imm8 = imm12 & 0xFF
    if rot == 0:
        return imm8
    return ((imm8 >> rot) | (imm8 << (32 - rot))) & 0xFFFFFFFF


def encode_t32_mod_imm(val: int) -> Optional[int]:
    """Encode T32 12-bit modified immediate {i:1, imm3:3, imm8:8}."""
    val &= 0xFFFFFFFF
    if val <= 0xFF:
        return val
    b = val & 0xFF
    if val == ((b << 16) | b) and (val >> 8) & 0xFF == 0:
        return (0x1 << 8) | b
    b2 = (val >> 8) & 0xFF
    if val == ((b2 << 24) | (b2 << 8)) and (val & 0xFF) == 0:
        return (0x2 << 8) | b2
    if val == ((b << 24) | (b << 16) | (b << 8) | b):
        return (0x3 << 8) | b
    for code in range(8, 32):
        cand = ((val << code) | (val >> (32 - code))) & 0xFFFFFFFF
        if 0x80 <= cand <= 0xFF:
            return (code << 7) | (cand & 0x7F)
    return None


def split_operands(op_str: str) -> List[str]:
    out, cur, depth_br, depth_cb = [], [], 0, 0
    for ch in op_str:
        if ch == '[':
            depth_br += 1
        elif ch == ']':
            depth_br -= 1
        elif ch == '{':
            depth_cb += 1
        elif ch == '}':
            depth_cb -= 1
        if ch == ',' and depth_br == 0 and depth_cb == 0:
            out.append(''.join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if cur:
        out.append(''.join(cur).strip())
    return [x for x in out if x]


def parse_reglist(tok: str) -> int:
    s = tok.strip()
    assert s.startswith('{') and s.endswith('}'), f"Bad reglist: {tok}"
    mask = 0
    for item in s[1:-1].split(','):
        item = item.strip()
        if not item:
            continue
        if '-' in item:
            a, b = item.split('-', 1)
            ra, rb = parse_reg(a), parse_reg(b)
            for r in range(ra, rb + 1):
                mask |= (1 << r)
        else:
            mask |= (1 << parse_reg(item))
    return mask


def format_reglist(mask: int) -> str:
    names = [reg_name(i) for i in range(16) if mask & (1 << i)]
    return '{' + ', '.join(names) + '}'


class Legv7Assembler:
    PROFILE_MAP = {
        'max': 'Legv7Max',
        'legv7max': 'Legv7Max',
        'realtime': 'Legv7Realtime',
        'legv7realtime': 'Legv7Realtime',
        'rt': 'Legv7Realtime',
        'legv7rt': 'Legv7Realtime',
        'embedded': 'Legv7Embedded',
        'legv7embedded': 'Legv7Embedded',
        'v6embedded': 'Legv6Embedded',
        'legv6embedded': 'Legv6Embedded',
        'v6m': 'Legv6Embedded',
        'v6smp': 'Legv6SMP',
        'legv6smp': 'Legv6SMP',
        'mpcore': 'Legv6SMP',
        'max0': 'Legv6SMP',
        'v6max': 'Legv6SMP',
    }

    QUARANTINE_PREFIXES = (
        'VFMA', 'VFMS', 'VFNMA', 'VFNMS', 'VCVTB', 'VCVTT',
        'VTBL', 'VTBX', 'VTRN', 'VUZP', 'VZIP', 'VQRDMLAH',
        'VLD2', 'VLD3', 'VLD4', 'VST2', 'VST3', 'VST4',
        'HVC', 'ERET', 'SMLAD', 'SMUAD', 'SSAT16', 'QASX', 'QSAX', 'USAD8'
    )

    def __init__(self, profile: str = 'max', epoch: int = 2026):
        self.db = load_isa_db()
        if profile.lower() not in self.PROFILE_MAP:
            raise ProfileError(f"Unknown profile '{profile}'. Expected one of: max, realtime (or rt), embedded, v6embedded (v6m), v6smp (mpcore).")
        self.profile = self.PROFILE_MAP[profile.lower()]
        self.epoch = epoch
        self.quarantined: Dict[str, dict] = {}
        self.profile_allowed: Dict[str, set] = {}
        for grp in self.db['instruction_groups']:
            for m in grp['mnemonics']:
                mu = m.upper()
                if grp['unlock_epoch'] > self.epoch:
                    self.quarantined[mu] = grp
                self.profile_allowed.setdefault(mu, set()).update(grp['profiles'])

    def check_patent_and_profile(self, base_mnem: str, mode: str):
        mu = base_mnem.upper()
        if mode == 'A32' and self.profile in ('Legv7Embedded', 'Legv6Embedded'):
            raise ProfileError(f"{self.profile} supports Thumb encodings only; A32 (.arm) is illegal.")
        if mu in self.quarantined:
            g = self.quarantined[mu]
            raise PatentQuarantineError(
                f"Instruction '{mu}' is QUARANTINED in epoch {self.epoch}! "
                f"Protected by {g['patent_ref']} (expires {g['expiration_date']}, unlocks in --epoch={g['unlock_epoch']})."
            )
        for qm, g in self.quarantined.items():
            qhead = qm.split('.')[0]
            if mu == qm or (qhead in self.QUARANTINE_PREFIXES and (mu == qhead or mu.startswith(qhead + '.'))):
                raise PatentQuarantineError(
                    f"Instruction '{mu}' is QUARANTINED in epoch {self.epoch}! "
                    f"Protected by {g['patent_ref']} (expires {g['expiration_date']}, unlocks in --epoch={g['unlock_epoch']})."
                )
        if mu in ('SDIV', 'UDIV') and self.profile == 'Legv7Max' and self.epoch < 2032:
            raise PatentQuarantineError(
                f"'{mu}' in Legv7Max unlocks in --epoch=2032 (already active in Legv7Realtime & Legv7Embedded in 2026)."
            )

    def parse_mnem_cond_s(self, raw_mnem: str, is_thumb: bool) -> Tuple[str, int, bool, bool]:
        """Returns (base_mnem, cond, set_flags, force_wide)."""
        m = raw_mnem.upper()
        force_wide = False
        if m.endswith('.W'):
            force_wide = True
            m = m[:-2]
        elif m.endswith('.N'):
            m = m[:-2]

        if m.startswith('V') and '.' in m:
            parts = m.split('.', 1)
            head, tail = parts[0], '.' + parts[1]
            vfp_heads = (
                'VADD', 'VSUB', 'VMUL', 'VMLA', 'VMLS', 'VDIV', 'VABS', 'VNEG',
                'VCMP', 'VLDR', 'VSTR', 'VFMA', 'VFMS', 'VFNMA', 'VFNMS', 'VCVTB', 'VCVTT'
            )
            for c in sorted(COND_CODES.keys(), key=len, reverse=True):
                if c and head.endswith(c) and head[:-len(c)] in vfp_heads:
                    return head[:-len(c)] + tail, COND_CODES[c], False, force_wide
            return m, 0xE, False, force_wide

        exact = {
            'MOVW', 'MOVT', 'CBZ', 'CBNZ', 'TBB', 'TBH', 'BFI', 'BFC', 'UBFX', 'SBFX',
            'SDIV', 'UDIV', 'CLZ', 'REV', 'UXTB', 'SXTB', 'UXTH', 'SXTH',
            'LDREX', 'STREX', 'CLREX', 'DMB', 'DSB', 'ISB', 'MRS', 'MSR',
            'CPSID', 'CPSIE', 'CPS', 'SRS', 'RFE', 'WFI', 'WFE', 'SEV', 'NOP',
            'SVC', 'SMC', 'HVC', 'ERET', 'MCR', 'MRC', 'VMOV', 'VMRS', 'VMSR',
            'PUSH', 'POP', 'STMIA', 'LDMIA', 'STMDB', 'MUL', 'MLA', 'MLS', 'UMULL', 'SMULL',
            'QADD', 'QSUB', 'QDADD', 'QDSUB', 'SSAT', 'USAT',
            'SMLAD', 'SMUAD', 'SSAT16', 'QASX', 'QSAX', 'USAD8', 'VQRDMLAH'
        }
        if m in exact or m.startswith('IT'):
            return m, 0xE, False, force_wide

        for br in ('BLX', 'BX', 'BL', 'B'):
            if m.startswith(br):
                rem = m[len(br):]
                if rem in COND_CODES:
                    return br, COND_CODES[rem], False, force_wide

        bases = [
            'LDRSB', 'LDRSH', 'LDRB', 'STRB', 'LDRH', 'STRH', 'LDR', 'STR',
            'LDMIA', 'STMIA', 'STMDB', 'LDM', 'STM', 'PUSH', 'POP',
            'MOVW', 'MOVT', 'UMULL', 'SMULL', 'MUL', 'MLA', 'CLZ',
            'AND', 'EOR', 'SUB', 'RSB', 'ADD', 'ADC', 'SBC', 'RSC',
            'TST', 'TEQ', 'CMP', 'CMN', 'ORR', 'MOV', 'BIC', 'MVN',
            'LSL', 'LSR', 'ASR', 'ROR'
        ]
        for b in bases:
            if m.startswith(b):
                rem = m[len(b):]
                if rem == '':
                    return b, 0xE, False, force_wide
                if rem == 'S' and b not in ('TST', 'TEQ', 'CMP', 'CMN', 'LDR', 'STR', 'LDRB', 'STRB', 'LDRH', 'STRH'):
                    return b, 0xE, True, force_wide
                if rem.endswith('S') and rem[:-1] in COND_CODES and rem[:-1] != '':
                    return b, COND_CODES[rem[:-1]], True, force_wide
                if rem.startswith('S') and rem[1:] in COND_CODES and rem[1:] != '':
                    return b, COND_CODES[rem[1:]], True, force_wide
                if rem in COND_CODES:
                    return b, COND_CODES[rem], False, force_wide

        return m, 0xE, False, force_wide

    def instr_size(self, mode: str, mnem_tok: str, ops: List[str]) -> int:
        if mode == 'A32':
            return 4
        base, cond, set_s, force_w = self.parse_mnem_cond_s(mnem_tok, True)
        if force_w:
            return 4
        if base.startswith('IT') or base in ('CBZ', 'CBNZ', 'CPSID', 'CPSIE', 'NOP', 'WFI', 'WFE', 'SEV', 'SVC'):
            return 2
        if base in ('BX', 'BLX') and len(ops) == 1 and not ops[0].startswith('#'):
            try:
                parse_reg(ops[0])
                return 2
            except ValueError:
                return 4
        if base == 'PUSH':
            mask = parse_reglist(ops[0])
            return 2 if (mask & ~0x40FF) == 0 else 4
        if base == 'POP':
            mask = parse_reglist(ops[0])
            return 2 if (mask & ~0x80FF) == 0 else 4
        if base == 'B':
            return 2 if not force_w else 4
        if base in ('MOVS', 'MOV') and set_s and len(ops) == 2 and ops[1].startswith('#'):
            try:
                v = parse_imm(ops[1])
                if parse_reg(ops[0]) < 8 and 0 <= v <= 255:
                    return 2
            except Exception:
                pass
        if base in ('ADDS', 'SUBS', 'ADD', 'SUB') and set_s:
            try:
                if len(ops) == 2 and parse_reg(ops[0]) < 8 and ops[1].startswith('#') and 0 <= parse_imm(ops[1]) <= 255:
                    return 2
                if len(ops) == 3 and parse_reg(ops[0]) < 8 and parse_reg(ops[1]) < 8:
                    if ops[2].startswith('#') and 0 <= parse_imm(ops[2]) <= 7:
                        return 2
                    if not ops[2].startswith('#') and parse_reg(ops[2]) < 8:
                        return 2
            except Exception:
                pass
        if base == 'CMP' and len(ops) == 2:
            try:
                if parse_reg(ops[0]) < 8 and ops[1].startswith('#') and 0 <= parse_imm(ops[1]) <= 255:
                    return 2
                if not ops[1].startswith('#'):
                    return 2
            except Exception:
                pass
        return 4

    def encode_a32(self, pc: int, mnem_tok: str, ops: List[str], labels: Dict[str, int]) -> int:
        base, cond, set_s, _ = self.parse_mnem_cond_s(mnem_tok, False)
        self.check_patent_and_profile(base, 'A32')
        c = (cond & 0xF) << 28

        if base == 'NOP':
            return c | 0x0320F000
        if base == 'WFE':
            return c | 0x0320F002
        if base == 'WFI':
            return c | 0x0320F003
        if base == 'SEV':
            return c | 0x0320F004
        if base == 'CLREX':
            return 0xF57FF01F
        if base == 'DSB':
            return 0xF57FF04F
        if base == 'DMB':
            return 0xF57FF05F
        if base == 'ISB':
            return 0xF57FF06F

        if base in ('B', 'BL'):
            target = parse_imm(ops[0], labels)
            off = (target - (pc + 8)) >> 2
            L = 1 if base == 'BL' else 0
            return c | (0b101 << 25) | (L << 24) | (off & 0xFFFFFF)

        if base in ('BX', 'BLX'):
            rm = parse_reg(ops[0])
            L = 1 if base == 'BLX' else 0
            return c | 0x012FFF10 | (L << 5) | rm

        if base == 'SVC':
            imm = parse_imm(ops[0], labels) & 0xFFFFFF
            return c | (0xF << 24) | imm

        if base == 'SMC':
            imm = parse_imm(ops[0], labels) & 0xF
            return c | 0x01600070 | imm

        # Virtualization extension (Unlocks in --epoch=2032, US8418175B2)
        if base == 'HVC':
            imm16 = parse_imm(ops[0], labels) & 0xFFFF
            return 0xE1400070 | (((imm16 >> 4) & 0xFFF) << 8) | (imm16 & 0xF)

        if base == 'ERET':
            return c | 0x0160006E

        if base == 'SRS':
            # SRSIA/SRSDB sp!, #mode (default DB)
            wb = 1 if ops[0].endswith('!') else 0
            mode_num = parse_imm(ops[-1]) & 0x1F
            return 0xF84D0500 | (wb << 21) | mode_num

        if base == 'RFE':
            wb = 1 if ops[0].endswith('!') else 0
            rn = parse_reg(ops[0])
            return 0xF8900A00 | (wb << 21) | (rn << 16)

        if base in ('CPSID', 'CPSIE'):
            imod = 0b11 if base == 'CPSID' else 0b10
            fl = ops[0].upper() if ops else 'I'
            a = 1 if 'A' in fl else 0
            i = 1 if 'I' in fl else 0
            f = 1 if 'F' in fl else 0
            mode = parse_imm(ops[1]) & 0x1F if len(ops) > 1 else 0
            m_bit = 1 if len(ops) > 1 else 0
            return 0xF1000000 | (imod << 18) | (m_bit << 17) | (a << 8) | (i << 7) | (f << 6) | mode

        if base == 'CPS':
            mode = parse_imm(ops[0]) & 0x1F
            return 0xF1020000 | mode

        if base == 'MRS':
            rd = parse_reg(ops[0])
            r_bit = 1 if ops[1].upper().startswith('SPSR') else 0
            return c | 0x010F0000 | (r_bit << 22) | (rd << 12)

        if base == 'MSR':
            spec = ops[0].upper()
            r_bit = 1 if spec.startswith('SPSR') else 0
            mask = 0x9
            if '_' in spec:
                suf = spec.split('_', 1)[1]
                mask = (8 if 'F' in suf else 0) | (4 if 'S' in suf else 0) | (2 if 'X' in suf else 0) | (1 if 'C' in suf else 0)
            if ops[1].startswith('#'):
                enc = encode_arm_imm12(parse_imm(ops[1], labels))
                assert enc is not None
                return c | 0x0320F000 | (r_bit << 22) | (mask << 16) | enc
            rn = parse_reg(ops[1])
            return c | 0x0120F000 | (r_bit << 22) | (mask << 16) | rn

        if base in ('MCR', 'MRC'):
            cp = int(ops[0].upper().lstrip('P'))
            opc1 = parse_imm(ops[1])
            rt = parse_reg(ops[2])
            crn = int(ops[3].upper().lstrip('C'))
            crm = int(ops[4].upper().lstrip('C'))
            opc2 = parse_imm(ops[5]) if len(ops) > 5 else 0
            d = 1 if base == 'MRC' else 0
            return c | (0xE << 24) | ((opc1 & 7) << 21) | (d << 20) | (crn << 16) | (rt << 12) | (cp << 8) | ((opc2 & 7) << 5) | (1 << 4) | crm

        # VFPv3-D16 Single-Precision Instructions (Baseline 2026)
        if base in ('VADD.F32', 'VSUB.F32', 'VMUL.F32', 'VMLA.F32', 'VMLS.F32', 'VDIV.F32'):
            sd, sn, sm = parse_sreg(ops[0]), parse_sreg(ops[1]), parse_sreg(ops[2])
            D, Vd = sd & 1, sd >> 1
            N, Vn = sn & 1, sn >> 1
            M, Vm = sm & 1, sm >> 1
            opmap = {
                'VADD.F32': 0x0E300A00,
                'VSUB.F32': 0x0E300A40,
                'VMUL.F32': 0x0E200A00,
                'VMLA.F32': 0x0E000A00,
                'VMLS.F32': 0x0E000A40,
                'VDIV.F32': 0x0E800A00,
            }
            return c | opmap[base] | (D << 22) | (Vn << 16) | (Vd << 12) | (N << 7) | (M << 5) | Vm

        # Fused FMA Single-Pass (Unlocks in --epoch=2035, US9696964B2)
        if base in ('VFMA.F32', 'VFMS.F32', 'VFNMA.F32', 'VFNMS.F32'):
            sd, sn, sm = parse_sreg(ops[0]), parse_sreg(ops[1]), parse_sreg(ops[2])
            D, Vd = sd & 1, sd >> 1
            N, Vn = sn & 1, sn >> 1
            M, Vm = sm & 1, sm >> 1
            opmap = {
                'VFMA.F32': 0x0EE00A00,
                'VFMS.F32': 0x0EE00A40,
                'VFNMA.F32': 0x0ED00A40,
                'VFNMS.F32': 0x0ED00A00,
            }
            return c | opmap[base] | (D << 22) | (Vn << 16) | (Vd << 12) | (N << 7) | (M << 5) | Vm

        # FP16 Half-Precision Conversion (Unlocks in --epoch=2036, US9886239B2)
        if base in ('VCVTB.F16.F32', 'VCVTT.F16.F32'):
            sd, sm = parse_sreg(ops[0]), parse_sreg(ops[1])
            D, Vd = sd & 1, sd >> 1
            M, Vm = sm & 1, sm >> 1
            t_bit = 0x80 if base == 'VCVTT.F16.F32' else 0x00
            return c | 0x0EB30A40 | t_bit | (D << 22) | (Vd << 12) | (M << 5) | Vm

        if base in ('VABS.F32', 'VNEG.F32'):
            sd, sm = parse_sreg(ops[0]), parse_sreg(ops[1])
            D, Vd = sd & 1, sd >> 1
            M, Vm = sm & 1, sm >> 1
            op_base = 0x0EB00AC0 if base == 'VABS.F32' else 0x0EB10A40
            return c | op_base | (D << 22) | (Vd << 12) | (M << 5) | Vm

        if base == 'VCMP.F32':
            sd = parse_sreg(ops[0])
            D, Vd = sd & 1, sd >> 1
            if ops[1].startswith('#') and parse_imm(ops[1]) == 0:
                return c | 0x0EB50A40 | (D << 22) | (Vd << 12)
            sm = parse_sreg(ops[1])
            M, Vm = sm & 1, sm >> 1
            return c | 0x0EB40A40 | (D << 22) | (Vd << 12) | (M << 5) | Vm

        if base == 'VMOV':
            if ops[0].upper().startswith('S') and not ops[1].upper().startswith('S'):
                sn, rt = parse_sreg(ops[0]), parse_reg(ops[1])
                N, Vn = sn & 1, sn >> 1
                return c | 0x0E000A10 | (Vn << 16) | (rt << 12) | (N << 7)
            if not ops[0].upper().startswith('S') and ops[1].upper().startswith('S'):
                rt, sn = parse_reg(ops[0]), parse_sreg(ops[1])
                N, Vn = sn & 1, sn >> 1
                return c | 0x0E100A10 | (Vn << 16) | (rt << 12) | (N << 7)
            sd, sm = parse_sreg(ops[0]), parse_sreg(ops[1])
            D, Vd, M, Vm = sd & 1, sd >> 1, sm & 1, sm >> 1
            return c | 0x0EB00A40 | (D << 22) | (Vd << 12) | (M << 5) | Vm

        if base == 'VMRS':
            rt = 15 if 'APSR' in ops[0].upper() else parse_reg(ops[0])
            return c | 0x0EF10A10 | (rt << 12)

        if base == 'VMSR':
            rt = parse_reg(ops[1])
            return c | 0x0EE10A10 | (rt << 12)

        if base in ('VLDR.32', 'VSTR.32', 'VLDR', 'VSTR'):
            sd = parse_sreg(ops[0])
            D, Vd = sd & 1, sd >> 1
            L = 1 if base.startswith('VLDR') else 0
            mem = ops[1].strip('[]')
            mparts = [x.strip() for x in mem.split(',')]
            rn = parse_reg(mparts[0])
            off = parse_imm(mparts[1], labels) if len(mparts) > 1 else 0
            U = 1 if off >= 0 else 0
            imm8 = (abs(off) >> 2) & 0xFF
            return c | 0x0D000A00 | (U << 23) | (D << 22) | (L << 20) | (rn << 16) | (Vd << 12) | imm8

        # N-way SIMD Interleave/De-interleave (Unlocks in --epoch=2030, US9557994B2)
        if base.split('.')[0] in ('VLD2', 'VLD3', 'VLD4', 'VST2', 'VST3', 'VST4'):
            head = base.split('.')[0]
            elem_s = base.split('.')[1] if '.' in base else '8'
            sz_map = {'8': 0, '16': 1, '32': 2}
            elem_sz = sz_map.get(elem_s, 0)
            L = 1 if head.startswith('VLD') else 0
            nways = int(head[3])
            type_map = {2: 0x8, 3: 0x4, 4: 0x0}
            dregs = parse_dreglist(ops[0])
            first_d = dregs[0]
            D, Vd = (first_d >> 4) & 1, first_d & 0xF
            rn = parse_reg(ops[1].strip('[]').split(',')[0])
            rm = 0xD if ops[1].endswith('!') else 0xF
            return 0xF4000000 | (D << 22) | (L << 21) | (rn << 16) | (Vd << 12) | (type_map[nways] << 8) | (elem_sz << 6) | rm

        # SIMD Byte Permutation & Arithmetic (Unlocks in --epoch=2031, US8255446B2)
        if base in ('VTBL.8', 'VTBX.8'):
            dd = parse_dreg(ops[0])
            dlist = parse_dreglist(ops[1])
            dm = parse_dreg(ops[2])
            D, Vd = (dd >> 4) & 1, dd & 0xF
            dn = dlist[0]
            N, Vn = (dn >> 4) & 1, dn & 0xF
            M, Vm = (dm >> 4) & 1, dm & 0xF
            len_code = (len(dlist) - 1) & 3
            op_bit = 1 if base == 'VTBX.8' else 0
            return 0xF3B00800 | (D << 22) | (Vn << 16) | (Vd << 12) | (len_code << 8) | (N << 7) | (op_bit << 6) | (M << 5) | Vm

        if base in ('VTRN.8', 'VUZP.8', 'VZIP.8'):
            dd, dm = parse_dreg(ops[0]), parse_dreg(ops[1])
            D, Vd = (dd >> 4) & 1, dd & 0xF
            M, Vm = (dm >> 4) & 1, dm & 0xF
            op_code = {'VTRN.8': 0x080, 'VUZP.8': 0x100, 'VZIP.8': 0x180}[base]
            return 0xF3B20000 | (D << 22) | (Vd << 12) | op_code | (M << 5) | Vm

        if base.startswith('VQRDMLAH'):
            dd, dn, dm = parse_dreg(ops[0]), parse_dreg(ops[1]), parse_dreg(ops[2])
            D, Vd = (dd >> 4) & 1, dd & 0xF
            N, Vn = (dn >> 4) & 1, dn & 0xF
            M, Vm = (dm >> 4) & 1, dm & 0xF
            return 0xF3100B10 | (D << 22) | (Vn << 16) | (Vd << 12) | (N << 7) | (M << 5) | Vm

        # Packed DSP in A32 (--epoch=2030)
        if base in ('SMLAD', 'SMUAD', 'USAD8'):
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            ra = parse_reg(ops[3]) if len(ops) > 3 else 0xF
            if base == 'USAD8':
                return c | 0x0780F010 | (rd << 16) | (rm << 8) | rn
            return c | 0x07000010 | (rd << 16) | (ra << 12) | (rm << 8) | rn

        if base in ('MOVW', 'MOVT'):
            rd = parse_reg(ops[0])
            imm16 = parse_imm(ops[1], labels) & 0xFFFF
            op_hi = 0x03400000 if base == 'MOVT' else 0x03000000
            return c | op_hi | ((imm16 >> 12) << 16) | (rd << 12) | (imm16 & 0xFFF)

        if base in ('MUL', 'MLA'):
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            ra = parse_reg(ops[3]) if base == 'MLA' else 0
            A = 1 if base == 'MLA' else 0
            return c | (A << 21) | ((1 if set_s else 0) << 20) | (rd << 16) | (ra << 12) | (rm << 8) | 0x90 | rn

        if base in ('UMULL', 'SMULL'):
            rdlo, rdhi, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2]), parse_reg(ops[3])
            U = 1 if base == 'SMULL' else 0
            return c | 0x00800090 | (U << 22) | ((1 if set_s else 0) << 20) | (rdhi << 16) | (rdlo << 12) | (rm << 8) | rn

        if base in ('SDIV', 'UDIV'):
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            U = 1 if base == 'UDIV' else 0
            return c | 0x0710F010 | (U << 21) | (rd << 16) | (rm << 8) | rn

        if base == 'CLZ':
            rd, rm = parse_reg(ops[0]), parse_reg(ops[1])
            return c | 0x016F0F10 | (rd << 12) | rm

        if base in ('BFI', 'BFC'):
            rd = parse_reg(ops[0])
            if base == 'BFC':
                rn, lsb, width = 15, parse_imm(ops[1]), parse_imm(ops[2])
            else:
                rn, lsb, width = parse_reg(ops[1]), parse_imm(ops[2]), parse_imm(ops[3])
            msb = (lsb + width - 1) & 0x1F
            return c | 0x07C00010 | (msb << 16) | (rd << 12) | ((lsb & 0x1F) << 7) | rn

        if base in ('UBFX', 'SBFX'):
            rd, rn, lsb, width = parse_reg(ops[0]), parse_reg(ops[1]), parse_imm(ops[2]), parse_imm(ops[3])
            U = 1 if base == 'UBFX' else 0
            return c | 0x07A00050 | (U << 22) | (((width - 1) & 0x1F) << 16) | (rd << 12) | ((lsb & 0x1F) << 7) | rn

        if base in ('QADD', 'QSUB', 'QDADD', 'QDSUB'):
            opmap = {'QADD': 0, 'QSUB': 1, 'QDADD': 2, 'QDSUB': 3}
            rd, rm, rn = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            return c | 0x01000050 | (opmap[base] << 21) | (rn << 16) | (rd << 12) | rm

        if base in ('SSAT', 'USAT'):
            rd = parse_reg(ops[0])
            sat_imm = parse_imm(ops[1])
            rn = parse_reg(ops[2])
            u_bit = 1 if base == 'USAT' else 0
            imm5 = (sat_imm & 0x1F) if u_bit else ((sat_imm - 1) & 0x1F)
            return c | 0x06A00010 | (u_bit << 22) | (imm5 << 16) | (rd << 12) | rn

        if base == 'REV':
            rd, rm = parse_reg(ops[0]), parse_reg(ops[1])
            return c | 0x06BF0F30 | (rd << 12) | rm

        if base in ('UXTB', 'SXTB', 'UXTH', 'SXTH'):
            rd, rm = parse_reg(ops[0]), parse_reg(ops[1])
            opmap = {'UXTB': 0x06EF0070, 'SXTB': 0x06AF0070, 'UXTH': 0x06FF0070, 'SXTH': 0x06BF0070}
            return c | opmap[base] | (rd << 12) | rm

        if base == 'LDREX':
            rt = parse_reg(ops[0])
            rn = parse_reg(ops[1].strip('[]'))
            return c | 0x01900F9F | (rn << 16) | (rt << 12)

        if base == 'STREX':
            rd, rt = parse_reg(ops[0]), parse_reg(ops[1])
            rn = parse_reg(ops[2].strip('[]'))
            return c | 0x01800F90 | (rn << 16) | (rd << 12) | rt

        if base in ('PUSH', 'POP', 'LDMIA', 'STMIA', 'STMDB', 'LDM', 'STM'):
            if base == 'PUSH':
                mask = parse_reglist(ops[0])
                return c | 0x092D0000 | mask
            if base == 'POP':
                mask = parse_reglist(ops[0])
                return c | 0x08BD0000 | mask
            wb = 1 if ops[0].endswith('!') else 0
            rn = parse_reg(ops[0])
            mask = parse_reglist(ops[1])
            if base in ('LDMIA', 'LDM'):
                P, U, L = 0, 1, 1
            elif base in ('STMIA', 'STM'):
                P, U, L = 0, 1, 0
            else:
                P, U, L = 1, 0, 0
            return c | (0b100 << 25) | (P << 24) | (U << 23) | (wb << 21) | (L << 20) | (rn << 16) | mask

        if base in ('LDR', 'STR', 'LDRB', 'STRB', 'LDRH', 'STRH', 'LDRSB', 'LDRSH'):
            rt = parse_reg(ops[0])
            addr_str = ', '.join(ops[1:]).strip()
            P, U, W = 1, 1, 0
            if addr_str.endswith(']!'):
                W = 1
                inner = addr_str[1:-2]
            elif addr_str.endswith(']'):
                inner = addr_str[1:-1]
            elif '],' in addr_str:
                P = 0
                bpart, post = addr_str.split('],', 1)
                inner = bpart[1:] + ',' + post
            else:
                target = parse_imm(addr_str, labels)
                off = target - (pc + 8)
                U = 1 if off >= 0 else 0
                L = 1 if base.startswith('LDR') else 0
                return c | (0b0101 << 24) | (U << 23) | (L << 20) | (15 << 16) | (rt << 12) | (abs(off) & 0xFFF)

            aparts = [x.strip() for x in inner.split(',')]
            rn = parse_reg(aparts[0])
            L = 1 if base.startswith('LDR') else 0
            B = 1 if base in ('LDRB', 'STRB') else 0

            if base in ('LDRH', 'STRH', 'LDRSB', 'LDRSH'):
                S = 1 if base in ('LDRSB', 'LDRSH') else 0
                H = 1 if base in ('LDRH', 'STRH', 'LDRSH') else 0
                if len(aparts) == 1 or aparts[1].startswith('#'):
                    off = parse_imm(aparts[1], labels) if len(aparts) > 1 else 0
                    U = 1 if off >= 0 else 0
                    aoff = abs(off) & 0xFF
                    return c | (P << 24) | (U << 23) | (1 << 22) | (W << 21) | (L << 20) | (rn << 16) | (rt << 12) | ((aoff >> 4) << 8) | 0x90 | (S << 6) | (H << 5) | (aoff & 0xF)
                else:
                    rm_tok = aparts[1]
                    if rm_tok.startswith('-'):
                        U, rm = 0, parse_reg(rm_tok[1:])
                    else:
                        U, rm = 1, parse_reg(rm_tok.lstrip('+'))
                    return c | (P << 24) | (U << 23) | (W << 21) | (L << 20) | (rn << 16) | (rt << 12) | 0x90 | (S << 6) | (H << 5) | rm

            if len(aparts) == 1 or aparts[1].startswith('#'):
                off = parse_imm(aparts[1], labels) if len(aparts) > 1 else 0
                U = 1 if off >= 0 else 0
                return c | (0b010 << 25) | (P << 24) | (U << 23) | (B << 22) | (W << 21) | (L << 20) | (rn << 16) | (rt << 12) | (abs(off) & 0xFFF)
            else:
                rm_tok = aparts[1]
                if rm_tok.startswith('-'):
                    U, rm = 0, parse_reg(rm_tok[1:])
                else:
                    U, rm = 1, parse_reg(rm_tok.lstrip('+'))
                sh_type, sh_amt = 0, 0
                if len(aparts) > 2:
                    sp = aparts[2].upper().split()
                    sh_type = SHIFT_TYPES[sp[0]]
                    sh_amt = parse_imm(sp[1]) & 0x1F
                return c | (0b011 << 25) | (P << 24) | (U << 23) | (B << 22) | (W << 21) | (L << 20) | (rn << 16) | (rt << 12) | (sh_amt << 7) | (sh_type << 5) | rm

        if base in SHIFT_TYPES:
            rd = parse_reg(ops[0])
            rm = parse_reg(ops[1]) if len(ops) == 3 else rd
            sh_op = ops[2] if len(ops) == 3 else ops[1]
            sh_t = SHIFT_TYPES[base]
            s_bit = 1 if set_s else 0
            if sh_op.startswith('#'):
                amt = parse_imm(sh_op) & 0x1F
                return c | (0xD << 21) | (s_bit << 20) | (rd << 12) | (amt << 7) | (sh_t << 5) | rm
            else:
                rs = parse_reg(sh_op)
                return c | (0xD << 21) | (s_bit << 20) | (rd << 12) | (rs << 8) | (sh_t << 5) | 0x10 | rm

        if base in DP_OPCODES:
            opc = DP_OPCODES[base]
            if base in ('TST', 'TEQ', 'CMP', 'CMN'):
                set_s = True
                rd = 0
                rn = parse_reg(ops[0])
                op2_list = ops[1:]
            elif base in ('MOV', 'MVN'):
                rd = parse_reg(ops[0])
                rn = 0
                op2_list = ops[1:]
            else:
                rd = parse_reg(ops[0])
                rn = parse_reg(ops[1]) if len(ops) >= 3 else rd
                op2_list = ops[2:] if len(ops) >= 3 else ops[1:]

            s_bit = 1 if set_s else 0
            if op2_list[0].startswith('#'):
                val = parse_imm(op2_list[0], labels)
                enc = encode_arm_imm12(val)
                if enc is None and base == 'MOV':
                    enc_inv = encode_arm_imm12(~val & 0xFFFFFFFF)
                    if enc_inv is not None:
                        return c | (1 << 25) | (0xF << 21) | (s_bit << 20) | (rd << 12) | enc_inv
                if enc is None:
                    raise ValueError(f"Immediate {val:#x} cannot be encoded as A32 rotated imm8 (use MOVW/MOVT)")
                return c | (1 << 25) | (opc << 21) | (s_bit << 20) | (rn << 16) | (rd << 12) | enc
            else:
                rm = parse_reg(op2_list[0])
                if len(op2_list) == 1:
                    return c | (opc << 21) | (s_bit << 20) | (rn << 16) | (rd << 12) | rm
                sp = op2_list[1].upper().split()
                if sp[0] == 'RRX':
                    return c | (opc << 21) | (s_bit << 20) | (rn << 16) | (rd << 12) | (3 << 5) | rm
                sh_t = SHIFT_TYPES[sp[0]]
                if sp[1].startswith('#'):
                    amt = parse_imm(sp[1]) & 0x1F
                    return c | (opc << 21) | (s_bit << 20) | (rn << 16) | (rd << 12) | (amt << 7) | (sh_t << 5) | rm
                else:
                    rs = parse_reg(sp[1])
                    return c | (opc << 21) | (s_bit << 20) | (rn << 16) | (rd << 12) | (rs << 8) | (sh_t << 5) | 0x10 | rm

        raise ValueError(f"Unsupported A32 instruction: {mnem_tok} {ops}")

    def encode_thumb(self, pc: int, size: int, mnem_tok: str, ops: List[str], labels: Dict[str, int]) -> List[int]:
        """Returns [hw0] for 16-bit T16, or [hw0, hw1] for 32-bit T32."""
        base, cond, set_s, force_w = self.parse_mnem_cond_s(mnem_tok, True)
        self.check_patent_and_profile(base, 'T32' if size == 4 else 'T16')

        if base.startswith('IT'):
            fc = COND_CODES[ops[0].upper()]
            switches = base[2:]
            fc0 = fc & 1
            mask_list = [fc0 if ch == 'T' else (fc0 ^ 1) for ch in switches]
            if len(switches) == 0:
                mask = 0b1000
            elif len(switches) == 1:
                mask = (mask_list[0] << 3) | 0b0100
            elif len(switches) == 2:
                mask = (mask_list[0] << 3) | (mask_list[1] << 2) | 0b0010
            elif len(switches) == 3:
                mask = (mask_list[0] << 3) | (mask_list[1] << 2) | (mask_list[2] << 1) | 0b0001
            else:
                raise ValueError(f"IT block max 4 instructions: {base}")
            return [0xBF00 | (fc << 4) | (mask & 0xF)]

        if base == 'NOP' and size == 2:
            return [0xBF00]
        if base == 'WFE' and size == 2:
            return [0xBF20]
        if base == 'WFI' and size == 2:
            return [0xBF30]
        if base == 'SEV' and size == 2:
            return [0xBF40]

        if base in ('CPSID', 'CPSIE'):
            im = 1 if base == 'CPSID' else 0
            fl = ops[0].upper() if ops else 'I'
            a = 1 if 'A' in fl else 0
            i = 1 if 'I' in fl else 0
            f = 1 if 'F' in fl else 0
            return [0xB660 | (im << 4) | (a << 2) | (i << 1) | f]

        if base == 'SVC':
            return [0xDF00 | (parse_imm(ops[0], labels) & 0xFF)]

        if base in ('CBZ', 'CBNZ'):
            rn = parse_reg(ops[0])
            assert rn < 8, "CBZ/CBNZ requires R0-R7"
            target = parse_imm(ops[1], labels)
            off = target - (pc + 4)
            assert 0 <= off <= 126 and (off & 1) == 0, f"CBZ/CBNZ offset out of range: {off}"
            i = (off >> 6) & 1
            imm5 = (off >> 1) & 0x1F
            op_bit = 1 if base == 'CBNZ' else 0
            return [0xB100 | (op_bit << 11) | (i << 9) | (imm5 << 3) | rn]

        if base in ('BX', 'BLX') and size == 2:
            rm = parse_reg(ops[0])
            L = 1 if base == 'BLX' else 0
            return [0x4700 | (L << 7) | (rm << 3)]

        if base == 'PUSH' and size == 2:
            mask = parse_reglist(ops[0])
            m_bit = 1 if (mask & (1 << 14)) else 0
            return [0xB400 | (m_bit << 8) | (mask & 0xFF)]

        if base == 'POP' and size == 2:
            mask = parse_reglist(ops[0])
            p_bit = 1 if (mask & (1 << 15)) else 0
            return [0xBC00 | (p_bit << 8) | (mask & 0xFF)]

        if base == 'B' and size == 2:
            target = parse_imm(ops[0], labels)
            off = (target - (pc + 4)) >> 1
            if cond != 0xE:
                assert -128 <= off <= 127, f"T16 B<cond> out of range ({off}); use B<cond>.W"
                return [0xD000 | (cond << 8) | (off & 0xFF)]
            assert -1024 <= off <= 1023, f"T16 B out of range ({off}); use B.W"
            return [0xE000 | (off & 0x7FF)]

        if size == 2:
            if base == 'MOV' and set_s and ops[1].startswith('#'):
                return [0x2000 | (parse_reg(ops[0]) << 8) | (parse_imm(ops[1], labels) & 0xFF)]
            if base == 'CMP':
                if ops[1].startswith('#'):
                    return [0x2800 | (parse_reg(ops[0]) << 8) | (parse_imm(ops[1], labels) & 0xFF)]
                rn, rm = parse_reg(ops[0]), parse_reg(ops[1])
                if rn < 8 and rm < 8:
                    return [0x4280 | (rm << 3) | rn]
                return [0x4500 | (((rn >> 3) & 1) << 7) | (rm << 3) | (rn & 7)]
            if base in ('ADD', 'SUB') and set_s:
                is_sub = 1 if base == 'SUB' else 0
                if len(ops) == 2 and ops[1].startswith('#'):
                    op_hi = 0x3800 if is_sub else 0x3000
                    return [op_hi | (parse_reg(ops[0]) << 8) | (parse_imm(ops[1], labels) & 0xFF)]
                rd, rn = parse_reg(ops[0]), parse_reg(ops[1])
                if ops[2].startswith('#'):
                    imm3 = parse_imm(ops[2], labels) & 7
                    return [0x1C00 | (is_sub << 9) | (imm3 << 6) | (rn << 3) | rd]
                rm = parse_reg(ops[2])
                return [0x1800 | (is_sub << 9) | (rm << 6) | (rn << 3) | rd]

        # 32-bit T32 instructions ([hw0, hw1])
        if base == 'NOP':
            return [0xF3AF, 0x8000]

        if base == 'SMC':
            imm4 = parse_imm(ops[0], labels) & 0xF
            return [0xF7F0 | imm4, 0x8000]

        if base == 'HVC':
            imm16 = parse_imm(ops[0], labels) & 0xFFFF
            return [0xF7E0 | ((imm16 >> 12) & 0xF), 0x8000 | (imm16 & 0xFFF)]

        if base == 'ERET':
            return [0xF3DE, 0x8F00]

        if base == 'BL':
            target = parse_imm(ops[0], labels)
            off = target - (pc + 4)
            S = 1 if off < 0 else 0
            imm24 = (off >> 1) & 0xFFFFFF
            I1 = (imm24 >> 22) & 1
            I2 = (imm24 >> 21) & 1
            J1 = (~(I1 ^ S)) & 1
            J2 = (~(I2 ^ S)) & 1
            imm10 = (imm24 >> 11) & 0x3FF
            imm11 = imm24 & 0x7FF
            return [0xF000 | (S << 10) | imm10, 0xD000 | (J1 << 13) | (J2 << 11) | imm11]

        if base == 'B' and size == 4:
            target = parse_imm(ops[0], labels)
            off = target - (pc + 4)
            S = 1 if off < 0 else 0
            if cond != 0xE:
                imm19 = (off >> 1) & 0x7FFFF
                J2 = (imm19 >> 18) & 1
                J1 = (imm19 >> 17) & 1
                imm6 = (imm19 >> 11) & 0x3F
                imm11 = imm19 & 0x7FF
                return [0xF000 | (S << 10) | (cond << 6) | imm6, 0x8000 | (J1 << 13) | (J2 << 11) | imm11]
            else:
                imm23 = (off >> 1) & 0x7FFFFF
                I1 = (imm23 >> 21) & 1
                I2 = (imm23 >> 20) & 1
                J1 = (~(I1 ^ S)) & 1
                J2 = (~(I2 ^ S)) & 1
                imm10 = (imm23 >> 11) & 0x3FF
                imm11 = imm23 & 0x7FF
                return [0xF000 | (S << 10) | imm10, 0x9000 | (J1 << 13) | (J2 << 11) | imm11]

        if base in ('DSB', 'DMB', 'ISB', 'CLREX'):
            opmap = {'CLREX': 0x8F2F, 'DSB': 0x8F4F, 'DMB': 0x8F5F, 'ISB': 0x8F6F}
            return [0xF3BF, opmap[base]]

        if base == 'MRS':
            rd = parse_reg(ops[0])
            sysm = SYSM_MAP.get(ops[1].upper(), 0)
            return [0xF3EF, 0x8000 | (rd << 8) | sysm]

        if base == 'MSR':
            sysm = SYSM_MAP.get(ops[0].upper(), 0)
            rn = parse_reg(ops[1])
            return [0xF380 | rn, 0x8800 | sysm]

        if base in ('MOVW', 'MOVT'):
            rd = parse_reg(ops[0])
            imm16 = parse_imm(ops[1], labels) & 0xFFFF
            imm4 = (imm16 >> 12) & 0xF
            i = (imm16 >> 11) & 1
            imm3 = (imm16 >> 8) & 7
            imm8 = imm16 & 0xFF
            t = 1 if base == 'MOVT' else 0
            return [0xF240 | (i << 10) | (t << 7) | imm4, (imm3 << 12) | (rd << 8) | imm8]

        if base in ('SDIV', 'UDIV'):
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            u = 1 if base == 'UDIV' else 0
            return [0xFB90 | (u << 5) | rn, 0xF0F0 | (rd << 8) | rm]

        if base in ('MUL', 'MLA', 'MLS'):
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            ra = parse_reg(ops[3]) if len(ops) > 3 else 0xF
            op = 1 if base == 'MLS' else 0
            return [0xFB00 | rn, (ra << 12) | (rd << 8) | (op << 4) | rm]

        # Packed DSP Extensions for Legv7Embedded (Unlocks in --epoch=2030)
        if base == 'SMLAD':
            rd, rn, rm, ra = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2]), parse_reg(ops[3])
            return [0xFB20 | rn, (ra << 12) | (rd << 8) | rm]
        if base == 'SMUAD':
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            return [0xFB20 | rn, 0xF000 | (rd << 8) | rm]
        if base == 'SSAT16':
            rd, sat_imm, rn = parse_reg(ops[0]), parse_imm(ops[1]), parse_reg(ops[2])
            return [0xF320 | rn, (rd << 8) | ((sat_imm - 1) & 0xF)]
        if base == 'QASX':
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            return [0xFA90 | rn, 0xF010 | (rd << 8) | rm]
        if base == 'QSAX':
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            return [0xFAD0 | rn, 0xF010 | (rd << 8) | rm]
        if base == 'USAD8':
            rd, rn, rm = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            return [0xFB70 | rn, 0xF000 | (rd << 8) | rm]

        if base in ('QADD', 'QSUB', 'QDADD', 'QDSUB'):
            opmap = {'QADD': 0x80, 'QDADD': 0x90, 'QSUB': 0xA0, 'QDSUB': 0xB0}
            rd, rm, rn = parse_reg(ops[0]), parse_reg(ops[1]), parse_reg(ops[2])
            return [0xFA80 | rn, 0xF000 | (rd << 8) | opmap[base] | rm]

        if base == 'CLZ':
            rd, rm = parse_reg(ops[0]), parse_reg(ops[1])
            return [0xFAB0 | rm, 0xF080 | (rd << 8) | rm]

        if base == 'REV':
            rd, rm = parse_reg(ops[0]), parse_reg(ops[1])
            return [0xFA90 | rm, 0xF080 | (rd << 8) | rm]

        if base in ('UXTB', 'SXTB', 'UXTH', 'SXTH'):
            rd, rm = parse_reg(ops[0]), parse_reg(ops[1])
            hw0_map = {'UXTB': 0xFA5F, 'SXTB': 0xFA4F, 'UXTH': 0xFA1F, 'SXTH': 0xFA0F}
            return [hw0_map[base], 0xF080 | (rd << 8) | rm]

        if base in ('BFI', 'BFC', 'UBFX', 'SBFX'):
            rd = parse_reg(ops[0])
            if base == 'BFC':
                rn, lsb, width = 15, parse_imm(ops[1]), parse_imm(ops[2])
            else:
                rn, lsb, width = parse_reg(ops[1]), parse_imm(ops[2]), parse_imm(ops[3])
            imm3 = (lsb >> 2) & 7
            imm2 = lsb & 3
            if base in ('BFI', 'BFC'):
                msb = (lsb + width - 1) & 0x1F
                return [0xF360 | rn, (imm3 << 12) | (rd << 8) | (imm2 << 6) | msb]
            op_hi = 0xF3C0 if base == 'UBFX' else 0xF340
            return [op_hi | rn, (imm3 << 12) | (rd << 8) | (imm2 << 6) | ((width - 1) & 0x1F)]

        if base in ('TBB', 'TBH'):
            inner = ', '.join(ops).strip('[]')
            ap = [x.strip() for x in inner.split(',')]
            rn, rm = parse_reg(ap[0]), parse_reg(ap[1])
            H = 1 if base == 'TBH' else 0
            return [0xE8D0 | rn, 0xF000 | (H << 4) | rm]

        if base == 'LDREX':
            rt = parse_reg(ops[0])
            ap = [x.strip() for x in ops[1].strip('[]').split(',')]
            rn = parse_reg(ap[0])
            imm8 = (parse_imm(ap[1]) >> 2) & 0xFF if len(ap) > 1 else 0
            return [0xE850 | rn, (rt << 12) | 0x0F00 | imm8]

        if base == 'STREX':
            rd, rt = parse_reg(ops[0]), parse_reg(ops[1])
            ap = [x.strip() for x in ops[2].strip('[]').split(',')]
            rn = parse_reg(ap[0])
            imm8 = (parse_imm(ap[1]) >> 2) & 0xFF if len(ap) > 1 else 0
            return [0xE840 | rn, (rt << 12) | (rd << 8) | imm8]

        if base in ('PUSH', 'POP', 'LDMIA', 'STMIA', 'STMDB'):
            if base == 'PUSH':
                mask = parse_reglist(ops[0])
                return [0xE92D, mask]
            if base == 'POP':
                mask = parse_reglist(ops[0])
                return [0xE8BD, mask]
            wb = 1 if ops[0].endswith('!') else 0
            rn = parse_reg(ops[0])
            mask = parse_reglist(ops[1])
            if base == 'LDMIA':
                return [0xE890 | (wb << 5) | rn, mask]
            if base == 'STMIA':
                return [0xE880 | (wb << 5) | rn, mask]
            return [0xE900 | (wb << 5) | rn, mask]

        if base in ('LDR', 'STR', 'LDRB', 'STRB', 'LDRH', 'STRH', 'LDRSB', 'LDRSH'):
            rt = parse_reg(ops[0])
            addr_str = ', '.join(ops[1:]).strip()
            L = 1 if base.startswith('LDR') else 0
            size_code = 2
            signed = 0
            if base in ('LDRB', 'STRB'):
                size_code = 0
            elif base in ('LDRH', 'STRH'):
                size_code = 1
            elif base == 'LDRSB':
                size_code, signed = 0, 1
            elif base == 'LDRSH':
                size_code, signed = 1, 1

            if not addr_str.startswith('['):
                target = parse_imm(addr_str, labels)
                base_pc = (pc + 4) & ~3
                off = target - base_pc
                U = 1 if off >= 0 else 0
                return [0xF85F | (signed << 8) | (U << 7) | (size_code << 5), (rt << 12) | (abs(off) & 0xFFF)]

            P, U, W = 1, 1, 0
            if addr_str.endswith(']!'):
                W, inner = 1, addr_str[1:-2]
            elif addr_str.endswith(']'):
                inner = addr_str[1:-1]
            else:
                P = 0
                bpart, post = addr_str.split('],', 1)
                inner = bpart[1:] + ',' + post

            ap = [x.strip() for x in inner.split(',')]
            rn = parse_reg(ap[0])
            if len(ap) == 1 or ap[1].startswith('#'):
                off = parse_imm(ap[1], labels) if len(ap) > 1 else 0
                if P == 1 and W == 0 and 0 <= off <= 4095:
                    return [0xF880 | (signed << 8) | (size_code << 5) | (L << 4) | rn, (rt << 12) | (off & 0xFFF)]
                U = 1 if off >= 0 else 0
                return [0xF800 | (signed << 8) | (size_code << 5) | (L << 4) | rn,
                        (rt << 12) | 0x0800 | (P << 10) | (U << 9) | (W << 8) | (abs(off) & 0xFF)]
            else:
                rm = parse_reg(ap[1])
                sh = 0
                if len(ap) > 2:
                    sp = ap[2].upper().split()
                    assert sp[0] == 'LSL'
                    sh = parse_imm(sp[1]) & 3
                return [0xF800 | (signed << 8) | (size_code << 5) | (L << 4) | rn,
                        (rt << 12) | (sh << 4) | rm]

        if base in SHIFT_TYPES:
            rd = parse_reg(ops[0])
            rn = parse_reg(ops[1]) if len(ops) == 3 else rd
            sh_op = ops[2] if len(ops) == 3 else ops[1]
            sh_t = SHIFT_TYPES[base]
            s_bit = 1 if set_s else 0
            if sh_op.startswith('#'):
                amt = parse_imm(sh_op) & 0x1F
                imm3, imm2 = (amt >> 2) & 7, amt & 3
                return [0xEA4F | (s_bit << 4), (imm3 << 12) | (rd << 8) | (imm2 << 6) | (sh_t << 4) | rn]
            else:
                rm = parse_reg(sh_op)
                return [0xFA00 | (sh_t << 5) | (s_bit << 4) | rn, 0xF000 | (rd << 8) | rm]

        # VFP / SIMD / CP15 instructions in T32
        if base.startswith('V') or base in ('MCR', 'MRC'):
            w32 = self.encode_a32(pc, mnem_tok, ops, labels)
            if (w32 >> 28) == 0xF:
                # Advanced SIMD top nibble 0xF4.. -> 0xF9.. in T32, 0xF3.. -> 0xEF../0xFF..
                top8 = (w32 >> 24) & 0xFF
                if top8 == 0xF4:
                    hw0 = 0xF900 | ((w32 >> 16) & 0xFF)
                else:
                    hw0 = 0xEF00 | (((w32 >> 24) & 1) << 12) | ((w32 >> 16) & 0xFF)
                return [hw0, w32 & 0xFFFF]
            w32 = (0xE << 28) | (w32 & 0x0FFFFFFF)
            return [(w32 >> 16) & 0xFFFF, w32 & 0xFFFF]

        if base in T32_DP_OPCODES:
            opc = T32_DP_OPCODES[base]
            if base in ('TST', 'TEQ', 'CMP', 'CMN'):
                set_s = True
                rd = 0xF
                rn = parse_reg(ops[0])
                op2_list = ops[1:]
            elif base in ('MOV', 'MVN'):
                rd = parse_reg(ops[0])
                rn = 0xF
                op2_list = ops[1:]
            else:
                rd = parse_reg(ops[0])
                rn = parse_reg(ops[1]) if len(ops) >= 3 else rd
                op2_list = ops[2:] if len(ops) >= 3 else ops[1:]

            s_bit = 1 if set_s else 0
            if op2_list[0].startswith('#'):
                val = parse_imm(op2_list[0], labels)
                enc = encode_t32_mod_imm(val)
                if enc is None and base == 'MOV' and not set_s and 0 <= val <= 0xFFFF:
                    return self.encode_thumb(pc, 4, 'MOVW', [ops[0], op2_list[0]], labels)
                if enc is None:
                    raise ValueError(f"T32 immediate {val:#x} not encodable as modified imm12 (use MOVW/MOVT)")
                i = (enc >> 11) & 1
                imm3 = (enc >> 8) & 7
                imm8 = enc & 0xFF
                return [0xF000 | (i << 10) | (opc << 5) | (s_bit << 4) | rn, (imm3 << 12) | (rd << 8) | imm8]
            else:
                rm = parse_reg(op2_list[0])
                sh_t, amt = 0, 0
                if len(op2_list) > 1:
                    sp = op2_list[1].upper().split()
                    sh_t = SHIFT_TYPES[sp[0]]
                    amt = parse_imm(sp[1]) & 0x1F
                imm3, imm2 = (amt >> 2) & 7, amt & 3
                return [0xEA00 | (opc << 5) | (s_bit << 4) | rn, (imm3 << 12) | (rd << 8) | (imm2 << 6) | (sh_t << 4) | rm]

        raise ValueError(f"Unsupported T32 instruction: {mnem_tok} {ops}")

    def assemble(self, src_text: str, base_addr: int = 0) -> Tuple[bytes, List[str]]:
        lines = []
        for idx, raw in enumerate(src_text.splitlines(), 1):
            clean = raw.split('@')[0].split('//')[0].split(';')[0].strip()
            if clean:
                lines.append((idx, clean))

        mode = 'T32' if self.profile in ('Legv7Embedded', 'Legv6Embedded') else 'A32'
        pc = base_addr
        labels: Dict[str, int] = {}
        parsed_items = []

        for lineno, line in lines:
            while ':' in line:
                lbl, rest = line.split(':', 1)
                lbl = lbl.strip()
                if ' ' not in lbl and '\t' not in lbl:
                    labels[lbl] = pc
                    line = rest.strip()
                else:
                    break
            if not line:
                continue
            up = line.upper()
            if up == '.ARM' or up == '.CODE 32':
                if self.profile in ('Legv7Embedded', 'Legv6Embedded'):
                    raise ProfileError(f"Directive .arm illegal in {self.profile}")
                mode = 'A32'
                if pc & 3:
                    pad = (4 - (pc & 3)) & 3
                    parsed_items.append((lineno, pc, 'PAD', pad, [], mode))
                    pc += pad
                continue
            if up == '.THUMB' or up == '.CODE 16':
                mode = 'T32'
                continue
            if up.startswith('.ALIGN'):
                al = int(line.split()[1], 0)
                align_bytes = 1 << al if al <= 4 else al
                pad = (align_bytes - (pc % align_bytes)) % align_bytes
                if pad:
                    parsed_items.append((lineno, pc, 'PAD', pad, [], mode))
                    pc += pad
                continue
            if up.startswith('.ORG'):
                target_org = int(line.split()[1], 0)
                assert target_org >= pc, f".org {target_org:#x} < current pc {pc:#x}"
                pad = target_org - pc
                if pad:
                    parsed_items.append((lineno, pc, 'PAD', pad, [], mode))
                    pc = target_org
                continue
            if up.startswith('.WORD') or up.startswith('.LONG'):
                vals = split_operands(line.split(None, 1)[1])
                parsed_items.append((lineno, pc, 'WORD', 4 * len(vals), vals, mode))
                pc += 4 * len(vals)
                continue
            if up.startswith('.HWORD') or up.startswith('.SHORT'):
                vals = split_operands(line.split(None, 1)[1])
                parsed_items.append((lineno, pc, 'HWORD', 2 * len(vals), vals, mode))
                pc += 2 * len(vals)
                continue

            parts = line.split(None, 1)
            mnem = parts[0]
            ops = split_operands(parts[1]) if len(parts) > 1 else []
            base, _, _, _ = self.parse_mnem_cond_s(mnem, mode != 'A32')
            self.check_patent_and_profile(base, 'A32' if mode == 'A32' else 'T32')
            sz = self.instr_size(mode, mnem, ops)
            parsed_items.append((lineno, pc, mnem, sz, ops, mode))
            pc += sz

        out = bytearray()
        listing = []
        for lineno, item_pc, kind, sz, ops, item_mode in parsed_items:
            if kind == 'PAD':
                out.extend(b'\x00' * sz)
                listing.append(f"{item_pc:08x}:  (pad {sz} bytes)")
            elif kind == 'WORD':
                for v_str in ops:
                    val = parse_imm(v_str, labels)
                    out.extend(struct.pack('<I', val & 0xFFFFFFFF))
                    listing.append(f"{item_pc:08x}:  {val & 0xFFFFFFFF:08x}    .word {v_str}")
                    item_pc += 4
            elif kind == 'HWORD':
                for v_str in ops:
                    val = parse_imm(v_str, labels)
                    out.extend(struct.pack('<H', val & 0xFFFF))
                    listing.append(f"{item_pc:08x}:  {val & 0xFFFF:04x}        .hword {v_str}")
                    item_pc += 2
            elif item_mode == 'A32':
                w = self.encode_a32(item_pc, kind, ops, labels)
                out.extend(struct.pack('<I', w))
                listing.append(f"{item_pc:08x}:  {w:08x}    [A32] {kind} {', '.join(ops)}".rstrip())
            else:
                hws = self.encode_thumb(item_pc, sz, kind, ops, labels)
                assert len(hws) * 2 == sz, f"Size mismatch on line {lineno}: expected {sz}, got {hws}"
                for hw in hws:
                    out.extend(struct.pack('<H', hw & 0xFFFF))
                hex_s = ' '.join(f"{hw:04x}" for hw in hws)
                listing.append(f"{item_pc:08x}:  {hex_s:<9s}   [T{sz*8}] {kind} {', '.join(ops)}".rstrip())

        return bytes(out), listing


class Legv7Disassembler:
    """Zero-dependency A32 / T16 / T32 / VFPv3 / CP15 Disassembler with Patent-Epoch Auditing."""

    def __init__(self, profile: str = 'max', epoch: int = 2026, strict_epoch: bool = False):
        self.asm = Legv7Assembler(profile=profile, epoch=epoch)
        self.profile = self.asm.profile
        self.epoch = epoch
        self.strict_epoch = strict_epoch

    def _gate(self, mnem_base: str, mode: str) -> str:
        try:
            self.asm.check_patent_and_profile(mnem_base, mode)
            return ""
        except PatentQuarantineError as e:
            if self.strict_epoch:
                raise
            return f"  ; [QUARANTINED@{self.epoch}: {e}]"

    def decode_a32_word(self, pc: int, w: int) -> str:
        cond = (w >> 28) & 0xF
        cs = INV_COND[cond]

        if cond == 0xF:
            if w == 0xF57FF01F:
                return "CLREX"
            if w == 0xF57FF04F:
                return "DSB"
            if w == 0xF57FF05F:
                return "DMB"
            if w == 0xF57FF06F:
                return "ISB"
            if (w & 0xFF800000) == 0xF4000000:
                L = (w >> 21) & 1
                D = (w >> 22) & 1
                rn = (w >> 16) & 0xF
                vd = ((D << 4) | ((w >> 12) & 0xF))
                tcode = (w >> 8) & 0xF
                nways = {0x8: 2, 0x4: 3, 0x0: 4}.get(tcode, 2)
                esz = {0: '8', 1: '16', 2: '32'}.get((w >> 6) & 3, '8')
                mn = f"{'VLD' if L else 'VST'}{nways}.{esz}"
                dlist = ', '.join(f"d{vd + i}" for i in range(nways))
                wb = "!" if (w & 0xF) == 0xD else ""
                return f"{mn} {{{dlist}}}, [{reg_name(rn)}]{wb}" + self._gate(mn, 'A32')
            if (w & 0xFFB00C00) == 0xF3B00800:
                D = (w >> 22) & 1
                vn = (((w >> 7) & 1) << 4) | ((w >> 16) & 0xF)
                vd = (D << 4) | ((w >> 12) & 0xF)
                vm = (((w >> 5) & 1) << 4) | (w & 0xF)
                cnt = ((w >> 8) & 3) + 1
                mn = "VTBX.8" if ((w >> 6) & 1) else "VTBL.8"
                dlist = ', '.join(f"d{vn + i}" for i in range(cnt))
                return f"{mn} d{vd}, {{{dlist}}}, d{vm}" + self._gate(mn, 'A32')
            return f".word 0x{w:08x}"

        if (w & 0x0FFFFFFF) == 0x0320F000:
            return f"NOP{cs}"
        if (w & 0x0FFFFFFF) == 0x0320F002:
            return f"WFE{cs}"
        if (w & 0x0FFFFFFF) == 0x0320F003:
            return f"WFI{cs}"
        if (w & 0x0FFFFFFF) == 0x0320F004:
            return f"SEV{cs}"
        if (w & 0x0FF000F0) == 0x01400070 and cond == 0xE:
            imm16 = (((w >> 8) & 0xFFF) << 4) | (w & 0xF)
            return f"HVC #0x{imm16:x}" + self._gate("HVC", "A32")
        if (w & 0x0FFFFFFF) == 0x0160006E:
            return f"ERET{cs}" + self._gate("ERET", "A32")
        if (w & 0x0FFFFFF0) == 0x01600070:
            return f"SMC{cs} #{w & 0xF}" + self._gate("SMC", "A32")
        if (w & 0x0F000000) == 0x0F000000:
            return f"SVC{cs} #0x{w & 0xFFFFFF:x}"
        if (w & 0x0FFFFFD0) == 0x012FFF10:
            mn = "BLX" if ((w >> 5) & 1) else "BX"
            return f"{mn}{cs} {reg_name(w & 0xF)}"
        if (w & 0x0E000000) == 0x0A000000:
            L = (w >> 24) & 1
            off = w & 0xFFFFFF
            if off & 0x800000:
                off -= 0x1000000
            target = (pc + 8 + (off << 2)) & 0xFFFFFFFF
            return f"{'BL' if L else 'B'}{cs} 0x{target:x}"

        # VFPv3 / FMA / FP16 / CP15
        if (w & 0x0F000F00) in (0x0E000A00, 0x0D000A00):
            if (w & 0x0E000F00) == 0x0C000A00 or ((w >> 24) & 0xF) in (0xC, 0xD):
                L = (w >> 20) & 1
                U = (w >> 23) & 1
                sd = (((w >> 12) & 0xF) << 1) | ((w >> 22) & 1)
                rn = (w >> 16) & 0xF
                off = (w & 0xFF) * 4
                off_s = f", #{'-' if not U and off else ''}{off}" if off else ""
                return f"{'VLDR.32' if L else 'VSTR.32'}{cs} s{sd}, [{reg_name(rn)}{off_s}]"
            if (w & 0x0FFF0FFF) == 0x0EF10A10:
                rt = (w >> 12) & 0xF
                dst = "APSR_nzcv" if rt == 15 else reg_name(rt)
                return f"VMRS{cs} {dst}, FPSCR"
            if (w & 0x0FFF0FFF) == 0x0EE10A10:
                rt = (w >> 12) & 0xF
                return f"VMSR{cs} FPSCR, {reg_name(rt)}"
            if (w & 0x0FE00F7F) == 0x0E000A10:
                L = (w >> 20) & 1
                rt = (w >> 12) & 0xF
                sn = (((w >> 16) & 0xF) << 1) | ((w >> 7) & 1)
                return f"VMOV{cs} {reg_name(rt)}, s{sn}" if L else f"VMOV{cs} s{sn}, {reg_name(rt)}"
            sd = (((w >> 12) & 0xF) << 1) | ((w >> 22) & 1)
            sn = (((w >> 16) & 0xF) << 1) | ((w >> 7) & 1)
            sm = ((w & 0xF) << 1) | ((w >> 5) & 1)
            if (w & 0x0FBF0FD0) == 0x0EB40A40:
                return f"VCMP.F32{cs} s{sd}, s{sm}"
            if (w & 0x0FBF0FFF) == 0x0EB50A40:
                return f"VCMP.F32{cs} s{sd}, #0"
            if (w & 0x0FBF0F50) == 0x0EB30A40:
                mn = "VCVTT.F16.F32" if (w & 0x80) else "VCVTB.F16.F32"
                return f"{mn}{cs} s{sd}, s{sm}" + self._gate(mn, "A32")
            op_key = w & 0x0FB00F40
            vmap = {
                0x0E300A00: "VADD.F32",
                0x0E300A40: "VSUB.F32",
                0x0E200A00: "VMUL.F32",
                0x0E000A00: "VMLA.F32",
                0x0E000A40: "VMLS.F32",
                0x0E800A00: "VDIV.F32",
                0x0EE00A00: "VFMA.F32",
                0x0EE00A40: "VFMS.F32",
                0x0ED00A40: "VFNMA.F32",
                0x0ED00A00: "VFNMS.F32",
            }
            if op_key in vmap:
                mn = vmap[op_key]
                return f"{mn}{cs} s{sd}, s{sn}, s{sm}" + self._gate(mn, "A32")

        if (w & 0x0F000010) == 0x0E000010:
            L = (w >> 20) & 1
            opc1 = (w >> 21) & 7
            crn = (w >> 16) & 0xF
            rt = (w >> 12) & 0xF
            cp = (w >> 8) & 0xF
            opc2 = (w >> 5) & 7
            crm = w & 0xF
            return f"{'MRC' if L else 'MCR'}{cs} p{cp}, #{opc1}, {reg_name(rt)}, c{crn}, c{crm}, #{opc2}"

        if (w & 0x0FB00000) == 0x03000000:
            mn = "MOVT" if ((w >> 22) & 1) else "MOVW"
            rd = (w >> 12) & 0xF
            imm16 = (((w >> 16) & 0xF) << 12) | (w & 0xFFF)
            return f"{mn}{cs} {reg_name(rd)}, #0x{imm16:x}"

        if (w & 0x0FD0F0F0) == 0x0710F010:
            mn = "UDIV" if ((w >> 21) & 1) else "SDIV"
            rd = (w >> 16) & 0xF
            rm = (w >> 8) & 0xF
            rn = w & 0xF
            return f"{mn}{cs} {reg_name(rd)}, {reg_name(rn)}, {reg_name(rm)}" + self._gate(mn, "A32")

        if (w & 0x0FC000F0) == 0x00000090:
            A = (w >> 21) & 1
            S = "S" if ((w >> 20) & 1) else ""
            rd = (w >> 16) & 0xF
            ra = (w >> 12) & 0xF
            rm = (w >> 8) & 0xF
            rn = w & 0xF
            if A:
                return f"MLA{cs}{S} {reg_name(rd)}, {reg_name(rn)}, {reg_name(rm)}, {reg_name(ra)}"
            return f"MUL{cs}{S} {reg_name(rd)}, {reg_name(rn)}, {reg_name(rm)}"

        if (w & 0x0FE00FF0) == 0x01800F90:
            L = (w >> 20) & 1
            rn = (w >> 16) & 0xF
            rd = (w >> 12) & 0xF
            if L:
                return f"LDREX{cs} {reg_name(rd)}, [{reg_name(rn)}]"
            return f"STREX{cs} {reg_name(rd)}, {reg_name(w & 0xF)}, [{reg_name(rn)}]"

        if (w & 0x0E000000) == 0x08000000:
            mask = w & 0xFFFF
            if (w & 0x0FFF0000) == 0x092D0000:
                return f"PUSH{cs} {format_reglist(mask)}"
            if (w & 0x0FFF0000) == 0x08BD0000:
                return f"POP{cs} {format_reglist(mask)}"
            L = (w >> 20) & 1
            W = "!" if ((w >> 21) & 1) else ""
            rn = (w >> 16) & 0xF
            return f"{'LDMIA' if L else 'STMIA'}{cs} {reg_name(rn)}{W}, {format_reglist(mask)}"

        if (w & 0x0C000000) == 0x04000000:
            I = (w >> 25) & 1
            P = (w >> 24) & 1
            U = (w >> 23) & 1
            B = (w >> 22) & 1
            W = (w >> 21) & 1
            L = (w >> 20) & 1
            rn = (w >> 16) & 0xF
            rt = (w >> 12) & 0xF
            mn = f"{'LDR' if L else 'STR'}{'B' if B else ''}{cs}"
            if I == 0:
                off = w & 0xFFF
                sign = "" if U else "-"
                off_s = f", #{sign}{off}" if off else ""
                if P:
                    wb = "!" if W else ""
                    return f"{mn} {reg_name(rt)}, [{reg_name(rn)}{off_s}]{wb}"
                return f"{mn} {reg_name(rt)}, [{reg_name(rn)}]{off_s}"
            rm = w & 0xF
            sh_amt = (w >> 7) & 0x1F
            sh_t = INV_SHIFT_TYPES[(w >> 5) & 3]
            sh_s = f", {sh_t} #{sh_amt}" if sh_amt else ""
            sign = "" if U else "-"
            wb = "!" if W else ""
            return f"{mn} {reg_name(rt)}, [{reg_name(rn)}, {sign}{reg_name(rm)}{sh_s}]{wb}"

        if (w & 0x0C000000) == 0x00000000:
            I = (w >> 25) & 1
            opc = (w >> 21) & 0xF
            S = (w >> 20) & 1
            rn = (w >> 16) & 0xF
            rd = (w >> 12) & 0xF
            mn = INV_DP_OPCODES[opc]
            s_suf = "S" if (S and mn not in ('TST', 'TEQ', 'CMP', 'CMN')) else ""
            if I:
                op2 = f"#0x{decode_arm_imm12(w & 0xFFF):x}"
            else:
                rm = w & 0xF
                sh_t = INV_SHIFT_TYPES[(w >> 5) & 3]
                if (w >> 4) & 1:
                    rs = (w >> 8) & 0xF
                    op2 = f"{reg_name(rm)}, {sh_t} {reg_name(rs)}"
                else:
                    amt = (w >> 7) & 0x1F
                    op2 = f"{reg_name(rm)}, {sh_t} #{amt}" if amt else reg_name(rm)
            if mn in ('TST', 'TEQ', 'CMP', 'CMN'):
                return f"{mn}{cs} {reg_name(rn)}, {op2}"
            if mn in ('MOV', 'MVN'):
                return f"{mn}{cs}{s_suf} {reg_name(rd)}, {op2}"
            return f"{mn}{cs}{s_suf} {reg_name(rd)}, {reg_name(rn)}, {op2}"

        return f".word 0x{w:08x}"

    def decode_thumb_stream(self, data: bytes, base_addr: int = 0) -> List[str]:
        if self.profile == 'Legv7Embedded':
            pass
        out = []
        i = 0
        n = len(data)
        while i + 2 <= n:
            pc = base_addr + i
            hw0 = struct.unpack_from('<H', data, i)[0]
            is_t32 = (hw0 >> 11) in (0b11101, 0b11110, 0b11111)
            if is_t32 and i + 4 <= n:
                hw1 = struct.unpack_from('<H', data, i + 2)[0]
                txt = self._decode_t32(pc, hw0, hw1)
                out.append(f"{pc:08x}:  {hw0:04x} {hw1:04x}   [T32] {txt}")
                i += 4
            else:
                txt = self._decode_t16(pc, hw0)
                out.append(f"{pc:08x}:  {hw0:04x}        [T16] {txt}")
                i += 2
        return out

    def _decode_t16(self, pc: int, hw: int) -> str:
        if hw == 0xBF00:
            return "NOP"
        if hw == 0xBF20:
            return "WFE"
        if hw == 0xBF30:
            return "WFI"
        if hw == 0xBF40:
            return "SEV"
        if (hw & 0xFF00) == 0xBF00 and (hw & 0xF) != 0:
            fc = (hw >> 4) & 0xF
            mask = hw & 0xF
            fc0 = fc & 1
            switches = ""
            if (mask & 0x7) == 0x4:
                switches = "T" if ((mask >> 3) & 1) == fc0 else "E"
            elif (mask & 0x3) == 0x2:
                switches = "".join("T" if ((mask >> b) & 1) == fc0 else "E" for b in (3, 2))
            elif (mask & 0x1) == 0x1:
                switches = "".join("T" if ((mask >> b) & 1) == fc0 else "E" for b in (3, 2, 1))
            return f"IT{switches} {INV_COND[fc] or 'AL'}"
        if (hw & 0xF800) == 0x2000:
            return f"MOVS {reg_name((hw >> 8) & 7)}, #{hw & 0xFF}"
        if (hw & 0xF800) == 0x2800:
            return f"CMP {reg_name((hw >> 8) & 7)}, #{hw & 0xFF}"
        if (hw & 0xF800) in (0x3000, 0x3800):
            mn = "SUBS" if (hw & 0x0800) else "ADDS"
            return f"{mn} {reg_name((hw >> 8) & 7)}, #{hw & 0xFF}"
        if (hw & 0xFE00) == 0xB400:
            mask = (hw & 0xFF) | ((1 << 14) if (hw & 0x100) else 0)
            return f"PUSH {format_reglist(mask)}"
        if (hw & 0xFE00) == 0xBC00:
            mask = (hw & 0xFF) | ((1 << 15) if (hw & 0x100) else 0)
            return f"POP {format_reglist(mask)}"
        if (hw & 0xFF00) == 0xDF00:
            return f"SVC #{hw & 0xFF}"
        if (hw & 0xFF00) == 0x4700:
            mn = "BLX" if (hw & 0x80) else "BX"
            return f"{mn} {reg_name((hw >> 3) & 0xF)}"
        if (hw & 0xF500) == 0xB100:
            mn = "CBNZ" if (hw & 0x0800) else "CBZ"
            rn = hw & 7
            off = (((hw >> 9) & 1) << 6) | (((hw >> 3) & 0x1F) << 1)
            return f"{mn} {reg_name(rn)}, 0x{pc + 4 + off:x}"
        return f".hword 0x{hw:04x}"

    def _decode_t32(self, pc: int, hw0: int, hw1: int) -> str:
        if hw0 == 0xF3BF:
            bmap = {0x8F2F: "CLREX", 0x8F4F: "DSB", 0x8F5F: "DMB", 0x8F6F: "ISB"}
            if hw1 in bmap:
                return bmap[hw1]
        if hw0 == 0xF3DE and hw1 == 0x8F00:
            return "ERET" + self._gate("ERET", "T32")
        if (hw0 & 0xFFF0) == 0xF7E0 and (hw1 & 0xF000) == 0x8000:
            imm16 = ((hw0 & 0xF) << 12) | (hw1 & 0xFFF)
            return f"HVC #0x{imm16:x}" + self._gate("HVC", "T32")
        if hw0 == 0xF3EF and (hw1 & 0xF000) == 0x8000:
            rd = (hw1 >> 8) & 0xF
            sysm = INV_SYSM_MAP.get(hw1 & 0xFF, str(hw1 & 0xFF))
            return f"MRS {reg_name(rd)}, {sysm}"
        if (hw0 & 0xFFF0) == 0xF380 and (hw1 & 0xFF00) == 0x8800:
            rn = hw0 & 0xF
            sysm = INV_SYSM_MAP.get(hw1 & 0xFF, str(hw1 & 0xFF))
            return f"MSR {sysm}, {reg_name(rn)}"
        if (hw0 & 0xFB70) == 0xF240:
            mn = "MOVT" if (hw0 & 0x80) else "MOVW"
            rd = (hw1 >> 8) & 0xF
            imm16 = ((hw0 & 0xF) << 12) | (((hw0 >> 10) & 1) << 11) | (((hw1 >> 12) & 7) << 8) | (hw1 & 0xFF)
            return f"{mn} {reg_name(rd)}, #0x{imm16:x}"
        if (hw0 & 0xFFD0) == 0xFB90 and (hw1 & 0xF0F0) == 0xF0F0:
            mn = "UDIV" if (hw0 & 0x20) else "SDIV"
            return f"{mn} {reg_name((hw1 >> 8) & 0xF)}, {reg_name(hw0 & 0xF)}, {reg_name(hw1 & 0xF)}" + self._gate(mn, "T32")
        if (hw0 & 0xFFF0) == 0xFB20:
            rd = (hw1 >> 8) & 0xF
            rn = hw0 & 0xF
            rm = hw1 & 0xF
            ra = (hw1 >> 12) & 0xF
            if ra == 0xF:
                return f"SMUAD {reg_name(rd)}, {reg_name(rn)}, {reg_name(rm)}" + self._gate("SMUAD", "T32")
            return f"SMLAD {reg_name(rd)}, {reg_name(rn)}, {reg_name(rm)}, {reg_name(ra)}" + self._gate("SMLAD", "T32")
        if hw0 == 0xE92D:
            return f"PUSH.W {format_reglist(hw1)}"
        if hw0 == 0xE8BD:
            return f"POP.W {format_reglist(hw1)}"
        if (hw0 & 0xFE00) == 0xEE00 or (hw0 & 0xFE00) == 0xEC00:
            w32 = (hw0 << 16) | hw1
            return self.decode_a32_word(pc, w32)
        return f".hword 0x{hw0:04x}, 0x{hw1:04x}"

    def disassemble(self, data: bytes, mode: str = 'a32', base_addr: int = 0) -> List[str]:
        m = mode.lower()
        if m in ('a32', 'arm'):
            if self.profile == 'Legv7Embedded':
                raise ProfileError("Legv7Embedded cannot disassemble A32 stream; use --mode thumb.")
            lines = []
            for off in range(0, len(data) - (len(data) % 4), 4):
                w = struct.unpack_from('<I', data, off)[0]
                pc = base_addr + off
                lines.append(f"{pc:08x}:  {w:08x}    [A32] {self.decode_a32_word(pc, w)}")
            return lines
        return self.decode_thumb_stream(data, base_addr=base_addr)


def bytes_to_hex_words(data: bytes, pad_words: int = 0) -> List[str]:
    if len(data) % 4 != 0:
        data = data + b'\x00' * (4 - (len(data) % 4))
    words = [f"{struct.unpack_from('<I', data, i)[0]:08x}" for i in range(0, len(data), 4)]
    while len(words) < pad_words:
        words.append("00000000")
    return words


def hex_words_to_bytes(text: str) -> bytes:
    out = bytearray()
    for line in text.splitlines():
        clean = line.split('//')[0].split('#')[0].strip()
        if clean:
            out.extend(struct.pack('<I', int(clean, 16)))
    return bytes(out)


def run_selftest():
    print("=== Running Leg RISC Open Source Project — Leg v7 Self-Test (Leg2026-1) ===")
    emb = Legv7Assembler(profile='embedded', epoch=2026)
    emb_bin, emb_lst = emb.assemble("""
        .thumb
        MOVW r0, #0x1234
        MOVT r0, #0x5678
        MOVS r1, #10
        MOVS r2, #3
        UDIV r3, r1, r2
        CMP  r3, #3
        ITE  EQ
        ADDEQ r4, r3, #100
        SUBNE r4, r3, #1
        PUSH {r4, lr}
        POP  {r4, pc}
    """)
    for l in emb_lst:
        print("  ", l)
    assert len(emb_bin) > 0

    try:
        emb.assemble(".arm\nADD r0, r1, r2")
        raise AssertionError("Should have rejected .arm in Legv7Embedded!")
    except ProfileError as e:
        print("  [PASS] Profile gate rejected A32 in Legv7Embedded:", e)

    mx = Legv7Assembler(profile='max', epoch=2026)
    mx_bin, mx_lst = mx.assemble("""
        .arm
        MOVW r0, #0x4000
        MCR  p15, #0, r0, c2, c0, #0
        VMOV s0, r0
        VADD.F32 s2, s0, s0
        VCMP.F32 s2, s0
        VMRS APSR_nzcv, FPSCR
        SMC  #0
    """)
    for l in mx_lst:
        print("  ", l)

    dis = Legv7Disassembler(profile='max', epoch=2026)
    dis_lines = dis.disassemble(mx_bin, mode='a32')
    assert any("VADD.F32" in ln for ln in dis_lines)
    assert any("MCR p15" in ln for ln in dis_lines)

    quarantined_tests = [
        ("VLD3.8 {d0, d1, d2}, [r0]", 2030, "US9557994B2"),
        ("VTBL.8 d0, {d1}, d2", 2031, "US8255446B2"),
        ("HVC #0", 2032, "US8418175B2"),
        ("VFMA.F32 s0, s1, s2", 2035, "US9696964B2"),
        ("VCVTB.F16.F32 s0, s1", 2036, "US9886239B2"),
    ]
    for ins, req_ep, pat_kw in quarantined_tests:
        try:
            mx.assemble(f".arm\n{ins}")
            raise AssertionError(f"Should have quarantined {ins} in 2026!")
        except PatentQuarantineError as e:
            assert pat_kw in str(e) and str(req_ep) in str(e), str(e)
            print(f"  [PASS] 2026 gate blocked '{ins}' -> unlocks in {req_ep} ({pat_kw})")
        mx_future = Legv7Assembler(profile='max', epoch=req_ep)
        f_bin, _ = mx_future.assemble(f".arm\n{ins}")
        assert len(f_bin) == 4, f"Expected 4 bytes for {ins} at epoch={req_ep}"

    print("=== ALL LEG V7 ISA, DISASSEMBLER & PATENT GATE SELF-TESTS PASSED! ===")


def main():
    ap = argparse.ArgumentParser(
        description="Leg RISC Open Source Project — Leg v7 Patent-Epoch-Gated Assembler & Disassembler"
    )
    ap.add_argument('input', nargs='?', help='Input .s assembly file (or .bin/.hex with --disasm)')
    ap.add_argument('-o', '--output', help='Output .hex file ($readmemh 32-bit words) or disassembly text')
    ap.add_argument('--bin', help='Optional raw binary output file')
    ap.add_argument('--lst', help='Optional listing output file')
    ap.add_argument('-d', '--disasm', action='store_true', help='Disassemble binary/hex input instead of assembling')
    ap.add_argument('--mode', default='a32', choices=['a32', 'thumb'], help='Disassembly stream mode (default: a32)')
    ap.add_argument('--strict-epoch', action='store_true', help='Raise error during disassembly on quarantined opcodes')
    ap.add_argument('--profile', default='max', choices=['max', 'realtime', 'rt', 'embedded', 'v6embedded', 'v6m', 'v6smp', 'mpcore', 'max0', 'v6max'])
    ap.add_argument('--epoch', type=int, default=2026, help='Patent expiration epoch year (default: 2026)')
    ap.add_argument('--words', type=int, default=0, help='Pad hex output to N 32-bit words')
    ap.add_argument('--selftest', action='store_true', help='Run built-in ISA & patent-gate unit tests')
    args = ap.parse_args()

    if args.selftest:
        run_selftest()
        return

    if not args.input:
        ap.error("Input file required unless --selftest is passed")

    if args.disasm:
        if args.input.lower().endswith('.hex'):
            with open(args.input, 'r', encoding='utf-8') as f:
                raw = hex_words_to_bytes(f.read())
        else:
            with open(args.input, 'rb') as f:
                raw = f.read()
        mode = 'thumb' if args.profile in ('embedded', 'v6embedded', 'v6m') else args.mode
        dis = Legv7Disassembler(profile=args.profile, epoch=args.epoch, strict_epoch=args.strict_epoch)
        lines = dis.disassemble(raw, mode=mode)
        rendered = '\n'.join(lines) + '\n'
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(rendered)
        else:
            sys.stdout.write(rendered)
        return

    with open(args.input, 'r', encoding='utf-8') as f:
        src = f.read()

    asm = Legv7Assembler(profile=args.profile, epoch=args.epoch)
    data, listing = asm.assemble(src)
    if args.bin:
        with open(args.bin, 'wb') as f:
            f.write(data)
    if args.lst:
        with open(args.lst, 'w', encoding='utf-8') as f:
            f.write('\n'.join(listing) + '\n')
    if args.output:
        words = bytes_to_hex_words(data, args.words)
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write('\n'.join(words) + '\n')


if __name__ == '__main__':
    main()
