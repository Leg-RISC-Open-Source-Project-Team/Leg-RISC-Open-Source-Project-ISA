#!/usr/bin/env python3
"""
Leg RISC Open Source Project — Leg v7
Comprehensive Automated Unit Test Suite (`unittest`)
Release Tag: Leg2026-1 (Baseline Statutory Audit Date: 2026-12-16)

Verifies:
  1. Exact binary encodings for A32, T16, T32, VFPv3-D16, and CP15 instructions
  2. Disassembler round-trip fidelity for A32 and mixed T16/T32 streams
  3. Profile enforcement across Legv7Max, Legv7Realtime, and Legv7Embedded
  4. Strict --epoch=2026 quarantine blocking of active-patent instructions
     (SMLAD, VLD3.8, VTBL.8, HVC, ERET, VFMA.F32, VCVTB.F16.F32)
  5. Progressive statutory unlocking across --epoch=2030/2031/2032/2035/2036
  6. Data integrity & cross-consistency of patents/core_patents_2026_2036.{json,csv}
     and isa/legv7_isa_db.json against isa/legv7_isa_schema.json
"""

import csv
import datetime as dt
import json
import os
import struct
import unittest

from tools.legv7_asm import (
    Legv7Assembler,
    Legv7Disassembler,
    PatentQuarantineError,
    ProfileError,
    bytes_to_hex_words,
)
from tools.legv7_patent_audit import audit_epoch, verify_databases

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestLegv7EncodingsAndDisassembly(unittest.TestCase):
    """Verifies exact architectural bitfields for A32, T16, T32, VFPv3-D16, and CP15."""

    def test_a32_exact_encodings(self):
        asm = Legv7Assembler(profile='max', epoch=2026)
        raw, _ = asm.assemble("""
            .arm
            MOVW r0, #0x1234
            MOVT r0, #0x5678
            ADD  r1, r0, #0xFF
            SUBS r2, r1, r0, LSL #2
            LDR  r3, [r1, #4]!
            PUSH {r4, lr}
            POP  {r4, pc}
            LDREX r5, [r1]
            STREX r6, r5, [r1]
            DMB
            DSB
            ISB
            SMC  #0
        """)
        words = [struct.unpack_from('<I', raw, i)[0] for i in range(0, len(raw), 4)]
        self.assertEqual(words[0], 0xE3010234)  # MOVW r0, #0x1234
        self.assertEqual(words[1], 0xE3450678)  # MOVT r0, #0x5678
        self.assertEqual(words[2], 0xE28010FF)  # ADD r1, r0, #255
        self.assertEqual(words[3], 0xE0512100)  # SUBS r2, r1, r0, LSL #2
        self.assertEqual(words[4], 0xE5B13004)  # LDR r3, [r1, #4]!
        self.assertEqual(words[5], 0xE92D4010)  # PUSH {r4, lr}
        self.assertEqual(words[6], 0xE8BD8010)  # POP {r4, pc}
        self.assertEqual(words[7], 0xE1915F9F)  # LDREX r5, [r1]
        self.assertEqual(words[8], 0xE1816F95)  # STREX r6, r5, [r1]
        self.assertEqual(words[9], 0xF57FF05F)  # DMB
        self.assertEqual(words[10], 0xF57FF04F)  # DSB
        self.assertEqual(words[11], 0xF57FF06F)  # ISB
        self.assertEqual(words[12], 0xE1600070)  # SMC #0

    def test_cp15_and_vfpv3_d16_exact_encodings(self):
        asm = Legv7Assembler(profile='max', epoch=2026)
        raw, _ = asm.assemble("""
            .arm
            MCR  p15, #0, r0, c2, c0, #0
            MRC  p15, #0, r1, c1, c0, #0
            VMOV s0, r0
            VADD.F32 s2, s0, s1
            VSUB.F32 s3, s2, s1
            VMUL.F32 s4, s2, s3
            VMLA.F32 s5, s4, s2
            VCMP.F32 s5, s4
            VMRS APSR_nzcv, FPSCR
            VLDR.32 s6, [r0, #8]
            VSTR.32 s6, [r0, #12]
        """)
        words = [struct.unpack_from('<I', raw, i)[0] for i in range(0, len(raw), 4)]
        self.assertEqual(words[0], 0xEE020F10)  # MCR p15, 0, r0, c2, c0, 0 (TTBR0)
        self.assertEqual(words[1], 0xEE111F10)  # MRC p15, 0, r1, c1, c0, 0 (SCTLR)
        self.assertEqual(words[2], 0xEE000A10)  # VMOV s0, r0
        self.assertEqual(words[3], 0xEE301A20)  # VADD.F32 s2, s0, s1
        self.assertEqual(words[4], 0xEE711A60)  # VSUB.F32 s3, s2, s1
        self.assertEqual(words[5], 0xEE212A21)  # VMUL.F32 s4, s2, s3
        self.assertEqual(words[6], 0xEE422A01)  # VMLA.F32 s5, s4, s2
        self.assertEqual(words[7], 0xEEF42A42)  # VCMP.F32 s5, s4
        self.assertEqual(words[8], 0xEEF1FA10)  # VMRS APSR_nzcv, FPSCR
        self.assertEqual(words[9], 0xED903A02)  # VLDR.32 s6, [r0, #8]
        self.assertEqual(words[10], 0xED803A03)  # VSTR.32 s6, [r0, #12]

        dis = Legv7Disassembler(profile='max', epoch=2026)
        dis_text = "\n".join(dis.disassemble(raw, mode='a32'))
        for expected in ("MCR p15", "MRC p15", "VADD.F32", "VMLA.F32", "VCMP.F32", "VMRS APSR_nzcv, FPSCR", "VLDR.32"):
            self.assertIn(expected, dis_text)

    def test_t16_t32_mixed_stream_and_it_predication(self):
        asm = Legv7Assembler(profile='embedded', epoch=2026)
        raw, _ = asm.assemble("""
            .thumb
            MOVS r0, #42
            MOVS r1, #6
            UDIV r2, r0, r1
            CMP  r2, #7
            ITE  EQ
            ADDEQ r3, r2, #1
            SUBNE r3, r2, #1
            MRS  r4, MSP
            MSR  PSP, r4
            DMB
            PUSH {r4, lr}
            POP  {r4, pc}
        """)
        # First two T16 halfwords: MOVS r0, #42 (0x202A), MOVS r1, #6 (0x2106)
        hw0, hw1 = struct.unpack_from('<HH', raw, 0)
        self.assertEqual(hw0, 0x202A)
        self.assertEqual(hw1, 0x2106)
        # UDIV r2, r0, r1 in T32: [0xFBB0, 0xF2F1]
        udiv_hw0, udiv_hw1 = struct.unpack_from('<HH', raw, 4)
        self.assertEqual((udiv_hw0, udiv_hw1), (0xFBB0, 0xF2F1))
        # CMP r2, #7 (0x2A07), ITE EQ (firstcond=0x0, mask=0b1100 -> 0xBF0C)
        cmp_hw, ite_hw = struct.unpack_from('<HH', raw, 8)
        self.assertEqual(cmp_hw, 0x2A07)
        self.assertEqual(ite_hw, 0xBF0C)

        dis = Legv7Disassembler(profile='embedded', epoch=2026)
        dlines = "\n".join(dis.disassemble(raw, mode='thumb'))
        self.assertIn("UDIV r2, r0, r1", dlines)
        self.assertIn("ITE EQ", dlines)
        self.assertIn("MRS r4, MSP", dlines)
        self.assertIn("DMB", dlines)

    def test_rt_profile_saturating_qalu_and_sdiv(self):
        rt = Legv7Assembler(profile='rt', epoch=2026)
        raw, _ = rt.assemble("""
            .arm
            SDIV  r0, r1, r2
            QADD  r3, r0, r1
            QDADD r4, r3, r2
        """)
        self.assertEqual(len(bytes_to_hex_words(raw)), 3)


class TestProfileAndPatentEpochGates(unittest.TestCase):
    """Verifies profile boundaries, 2026 patent quarantine, and 2030..2036 progressive unlocking."""

    def test_embedded_rejects_a32(self):
        emb = Legv7Assembler(profile='embedded', epoch=2026)
        with self.assertRaises(ProfileError):
            emb.assemble(".arm\nADD r0, r1, r2")

    def test_legv6_backward_compatible_profiles(self):
        # Legv6Embedded (Radix-Embedded0 M0 & Radix-Embedded0Plus M0+, v7-compatible design)
        v6m = Legv7Assembler(profile='v6embedded', epoch=2026)
        raw_m0, _ = v6m.assemble("""
            .thumb
            MOVS r0, #0x2A
            MRS  r1, MSP
            MSR  CONTROL, r0
            DSB
            ISB
            PUSH {r0, lr}
            POP  {r0, pc}
        """)
        self.assertGreater(len(raw_m0), 0)
        with self.assertRaises(ProfileError):
            v6m.assemble(".arm\nADD r0, r1, r2")

        # Legv6SMP (Radix-Max0 1-4 Core Coherent SMP, v7-compatible design)
        v6smp = Legv7Assembler(profile='v6smp', epoch=2026)
        raw_mp, _ = v6smp.assemble("""
            .arm
            MRC   p15, #4, r0, c15, c0, #0
            LDREX r1, [r0]
            STREX r2, r1, [r0]
            VADD.F32 s2, s0, s1
            DMB
        """)
        self.assertEqual(len(raw_mp), 20)

    def test_epoch_2026_blocks_all_unexpired_patent_instructions(self):
        mx_2026 = Legv7Assembler(profile='max', epoch=2026)
        blocked_cases = [
            ("VLD3.8 {d0, d1, d2}, [r0]", "US9557994B2", "2030"),
            ("VST4.8 {d0, d1, d2, d3}, [r1]", "US9557994B2", "2030"),
            ("VTBL.8 d0, {d1}, d2", "US8255446B2", "2031"),
            ("VZIP.8 d0, d1", "US8255446B2", "2031"),
            ("HVC #0", "US8418175B2", "2032"),
            ("ERET", "US8418175B2", "2032"),
            ("SDIV r0, r1, r2", "2032", "2032"),
            ("VFMA.F32 s0, s1, s2", "US9696964B2", "2035"),
            ("VFMS.F32 s0, s1, s2", "US9696964B2", "2035"),
            ("VCVTB.F16.F32 s0, s1", "US9886239B2", "2036"),
        ]
        for ins, pat_kw, ep_kw in blocked_cases:
            with self.subTest(instruction=ins):
                with self.assertRaises(PatentQuarantineError) as ctx:
                    mx_2026.assemble(f".arm\n{ins}")
                self.assertIn(pat_kw, str(ctx.exception))
                self.assertIn(ep_kw, str(ctx.exception))

        emb_2026 = Legv7Assembler(profile='embedded', epoch=2026)
        with self.assertRaises(PatentQuarantineError) as ctx:
            emb_2026.assemble(".thumb\nSMLAD r0, r1, r2, r3")
        self.assertIn("2030", str(ctx.exception))

    def test_progressive_unlock_2030_2031_2032_2035_2036(self):
        # 1. Epoch 2030: Unlocks VLD3.8 (Legv7Max) and SMLAD (Legv7Embedded), still blocks VTBL.8 (2031)
        with self.assertRaises(PatentQuarantineError):
            Legv7Assembler(profile='max', epoch=2029).assemble(".arm\nVLD3.8 {d0, d1, d2}, [r0]")
        b_2030, _ = Legv7Assembler(profile='max', epoch=2030).assemble(".arm\nVLD3.8 {d0, d1, d2}, [r0]")
        self.assertEqual(len(b_2030), 4)
        emb_2030, _ = Legv7Assembler(profile='embedded', epoch=2030).assemble(".thumb\nSMLAD r0, r1, r2, r3\nSMUAD r4, r1, r2")
        self.assertEqual(len(emb_2030), 8)
        with self.assertRaises(PatentQuarantineError):
            Legv7Assembler(profile='max', epoch=2030).assemble(".arm\nVTBL.8 d0, {d1}, d2")

        # 2. Epoch 2031: Unlocks VTBL.8 / VZIP.8 (US8255446B2 exp 2031-06-28), still blocks HVC (2032)
        b_2031, _ = Legv7Assembler(profile='max', epoch=2031).assemble(".arm\nVTBL.8 d0, {d1, d2}, d3\nVZIP.8 d0, d1")
        self.assertEqual(len(b_2031), 8)
        with self.assertRaises(PatentQuarantineError):
            Legv7Assembler(profile='max', epoch=2031).assemble(".arm\nHVC #1")

        # 3. Epoch 2032: Unlocks HVC, ERET, and Legv7Max SDIV/UDIV (US8418175B2 exp 2032-01-25), still blocks VFMA.F32 (2035)
        b_2032, _ = Legv7Assembler(profile='max', epoch=2032).assemble(".arm\nHVC #0x12\nSDIV r0, r1, r2\nERET")
        self.assertEqual(len(b_2032), 12)
        rt_2032, _ = Legv7Assembler(profile='rt', epoch=2032).assemble(".thumb\nHVC #1\nERET")
        self.assertEqual(len(rt_2032), 8)
        with self.assertRaises(PatentQuarantineError):
            Legv7Assembler(profile='max', epoch=2034).assemble(".arm\nVFMA.F32 s0, s1, s2")

        # 4. Epoch 2035: Unlocks single-pass VFMA.F32 / VFMS.F32 (US9696964B2 exp 2035-08-27), still blocks VCVTB.F16.F32 (2036)
        b_2035, _ = Legv7Assembler(profile='max', epoch=2035).assemble(".arm\nVFMA.F32 s0, s1, s2\nVFMS.F32 s3, s4, s5")
        self.assertEqual(len(b_2035), 8)
        with self.assertRaises(PatentQuarantineError):
            Legv7Assembler(profile='max', epoch=2035).assemble(".arm\nVCVTB.F16.F32 s0, s1")

        # 5. Epoch 2036: Unlocks FP16 conversion VCVTB.F16.F32 / VCVTT.F16.F32 (US9886239B2 exp 2036-01-12)
        b_2036, _ = Legv7Assembler(profile='max', epoch=2036).assemble(".arm\nVCVTB.F16.F32 s0, s1\nVCVTT.F16.F32 s2, s3")
        self.assertEqual(len(b_2036), 8)


class TestPatentDatabasesAndAuditCLI(unittest.TestCase):
    """Verifies core_patents_2026_2036.{json,csv}, legv7_isa_db.json, and legv7_patent_audit.py."""

    def test_database_integrity_and_json_csv_parity(self):
        checks = verify_databases()
        self.assertGreaterEqual(len(checks), 4)

        json_path = os.path.join(REPO_ROOT, 'patents', 'core_patents_2026_2036.json')
        csv_path = os.path.join(REPO_ROOT, 'patents', 'core_patents_2026_2036.csv')
        schema_path = os.path.join(REPO_ROOT, 'isa', 'legv7_isa_schema.json')
        isa_path = os.path.join(REPO_ROOT, 'isa', 'legv7_isa_db.json')

        with open(json_path, 'r', encoding='utf-8') as f:
            pat_db = json.load(f)
        with open(csv_path, 'r', encoding='utf-8', newline='') as f:
            csv_rows = list(csv.DictReader(f))
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = json.load(f)
        with open(isa_path, 'r', encoding='utf-8') as f:
            isa_db = json.load(f)

        # Validate required top-level keys against schema
        for req_key in schema['required']:
            self.assertIn(req_key, isa_db)
        self.assertEqual(isa_db['project'], 'Leg RISC Open Source Project')
        self.assertEqual(isa_db['subproject'], 'Leg v7')
        self.assertEqual(isa_db['release_tag'], 'Leg2026-1')

        self.assertEqual(len(pat_db['patents']), len(csv_rows))
        by_id = {p['patent_id']: p for p in pat_db['patents']}

        # Key statutory milestones & PTA checks
        self.assertEqual(by_id['US7178011B2']['statutory_expiration_date'], '2024-12-12')
        self.assertEqual(by_id['US7178011B2']['audit_tier'], 'EXPIRED_BASELINE')
        # US7856532B2 filed 2006-11-03 but extended by 397d PTA to 2027-12-05 -> must be ACTIVE on 2026-12-16!
        self.assertEqual(by_id['US7856532B2']['statutory_expiration_date'], '2027-12-05')
        self.assertEqual(by_id['US7856532B2']['legal_status_on_2026_12_16'], 'ACTIVE')
        self.assertEqual(by_id['US9557994B2']['statutory_expiration_date'], '2030-05-08')
        self.assertEqual(by_id['US8255446B2']['statutory_expiration_date'], '2031-06-28')
        self.assertEqual(by_id['US9696964B2']['statutory_expiration_date'], '2035-08-27')
        self.assertEqual(by_id['US9996474B2']['statutory_expiration_date'], '2036-05-05')

        # Key 2037+ red-line patents must all be isolated in REDLINE_2037_PLUS
        for redline_id in ('US10831494B2', 'US10528355B2', 'US11194577B2', 'US10909006B2'):
            self.assertIn(redline_id, by_id)
            self.assertEqual(by_id[redline_id]['audit_tier'], 'REDLINE_2037_PLUS')
            self.assertGreaterEqual(dt.date.fromisoformat(by_id[redline_id]['statutory_expiration_date']).year, 2037)

    def test_audit_cli_monotonic_unlocking_2026_to_2036(self):
        r2026 = audit_epoch(2026)
        r2030 = audit_epoch(2030)
        r2032 = audit_epoch(2032)
        r2036 = audit_epoch(2036)

        self.assertEqual(r2026['summary']['quarantined_instruction_groups_count'], 6)
        self.assertGreater(r2030['summary']['unlocked_patents_count'], r2026['summary']['unlocked_patents_count'])
        self.assertGreater(r2032['summary']['unlocked_mnemonics_count'], r2030['summary']['unlocked_mnemonics_count'])
        self.assertEqual(r2036['summary']['quarantined_instruction_groups_count'], 0)
        self.assertEqual(r2036['summary']['quarantined_2027_2036_patents_count'], 0)
        # Red-line 2037+ patents remain forbidden even at 2036!
        self.assertEqual(r2036['summary']['redline_2037_plus_patents_count'], 11)


    def test_legv6_isa_db_and_max0_profile(self):
        v6_db_path = os.path.join(os.path.dirname( os.path.dirname(os.path.abspath(__file__)) ), 'isa', 'legv6_isa_db.json')
        with open(v6_db_path, 'r', encoding='utf-8') as f:
            v6_db = json.load(f)
        self.assertIn('Legv6Embedded', v6_db['profiles'])
        self.assertIn('Legv6SMP', v6_db['profiles'])
        self.assertIn('Radix-Max0', v6_db['profiles']['Legv6SMP']['reference_cores'])
        asm = Legv7Assembler(profile='max0', epoch=2026)
        raw, _ = asm.assemble('.arm\nldrex r1, [r0]\nstrex r2, r1, [r0]\n')
        self.assertEqual(len(raw), 8)


if __name__ == '__main__':
    unittest.main(verbosity=2)
