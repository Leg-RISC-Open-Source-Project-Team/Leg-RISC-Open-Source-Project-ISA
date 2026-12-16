<div align="center">

<img src="./assets/leg-risc-logo.jpg" width="220" alt="Leg RISC Open Source Project Logo" />

# Leg RISC Open Source Project — ISA & Toolchain

### Open-Source, Clean-Room, ARMv7-Compatible Instruction Set Architecture
*Native Leg v7 Specification, 2026–2036 Patent-Expiration Roadmap, Audit Database & Epoch-Gated Toolchain*

[**简体中文**](./README.md) · **English** · [**日本語**](./README.ja.md)

[![Release](https://img.shields.io/badge/Release-Leg2026--8-7C3AED)](./CHANGELOG.md)
[![Subproject](https://img.shields.io/badge/ISA-Leg_v7-16A34A)](./spec/LEGV7_ISA_SPEC_2026.md) · [**Leg v6 Compat Spec**](./spec/LEGV6_COMPATIBILITY_SPEC.md)
[![Patent Baseline](https://img.shields.io/badge/Patent_Epoch-2026--12--16-D97706)](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
[![Python](https://img.shields.io/badge/Toolchain-Python_3.9+_Zero--Dep-2563EB)](./tools)
[![License](https://img.shields.io/badge/License-Apache--2.0_%2F_CC--BY--4.0-0284C7)](./LICENSE)

[**Working Group**](https://github.com/Leg-RISC-Open-Source-Project-Team) · [**IP Cores Repo**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP/blob/main/README.en.md) · [**ISA Spec**](./spec/LEGV7_ISA_SPEC_2026.md) · [**10-Year Roadmap**](./docs/ROADMAP_2026_2036.md) · [**47-Patent Table**](./docs/CORE_PATENT_EXPIRATION_TABLE.md) · [**CSV Dataset**](./patents/core_patents_2026_2036.csv)

</div>

---

## Overview

Foundational instruction set and microarchitectural patents from the ARMv7 era have progressively entered the public domain.

**Leg RISC Open Source Project (`Leg-RISC-Open-Source-Project-ISA`)** maintains a **clean-room, open-source instruction set architecture (`Leg v7`) binary-compatible with standard `arm-none-eabi-gcc` toolchains**, governed by three strict rules:

1. **Exact Statutory Expiration Accounting**: Every patent is verified against its earliest filing/priority date + 20 years + USPTO Patent Term Adjustment (`35 U.S.C. § 154(b)` PTA days).
2. **Expired-Only Baseline**: Expired extensions are integrated directly into the baseline spec; active patents are hard-blocked by both the assembler and hardware decoders.
3. **Scheduled 2026–2036 Unlock Waves**: As remaining patents expire between 2027 and 2036, corresponding extensions unlock on schedule via `--epoch 2026..2036`.

> **Non-Affiliation**: Independent clean-room project; not affiliated with or endorsed by Arm Limited. See [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md).

---

## Repository Architecture

```mermaid
flowchart TD
    ROOT["Leg-RISC-Open-Source-Project-ISA"] --> V7["Architecture: Leg v7"]
    V7 --> SPEC["spec/ & isa/<br/>Clean-Room ISA Spec + JSON Schema DB"]
    V7 --> PAT["docs/ & patents/<br/>47-Patent Audit Table + 2026–2036 Roadmap"]
    V7 --> TOOL["tools/ & tests/<br/>Zero-Dep Assembler / Disassembler / Patent Audit CLI"]
    V7 -. "Decoupled Hardware Repo" .-> CORES["Leg-RISC-Open-Source-Project-IP<br/>Radix-Embedded3 · Radix-RT4 · Radix-Max9"]
```

---

## Leg v7 Architectural Profiles

| Dimension | `Legv7Embedded` | `Legv7Realtime` | `Legv7Max` |
| :--- | :---: | :---: | :---: |
| **Compatibility Target** | ARMv7-M | ARMv7-R | ARMv7-A |
| **Instruction Encodings** | Pure `T16` + `T32` | `A32` + `T16` + `T32` | `A32` + `T16` + `T32` |
| **`IT` Predication Block** | Supported (exp. 2024-12) | Supported | Supported |
| **Hardware Divide (`SDIV`/`UDIV`)** | Supported | Supported | Unlocks in 2032 |
| **Memory Protection / MMU** | — | 8-Region `PMSAv7` MPU | 2-Level `VMSAv7` MMU |
| **Floating-Point (`VFPv3-D16`)** | — | — | Supported (`S0–S31`) |
| **Privilege & Interrupt Model** | `Thread`/`Handler` + `MSP`/`PSP` + auto 8-word AAPCS stacking | 7 modes + banked fast `FIQ` (`R8–R14`) | 8 modes (incl. Gen-1 `SMC` Monitor mode) |
| **Assembler Flag** | `--profile embedded` | `--profile realtime` | `--profile max` |
| **Reference IP Core** | `Radix-Embedded3` (1.0 Peak IPC) | `Radix-RT4` (2.0 Peak IPC) | `Radix-Max9` (2.0 Peak OoO IPC) |

---

## 2026–2036 Patent-Expiration Evolution Roadmap

```mermaid
flowchart LR
    W0["Leg v7.0<br/>2026.12 (Current)"] --> W1["Leg v7.1<br/>2027–2028"] --> W2["Leg v7.2<br/>2029–2030"] --> W3["Leg v7.3<br/>2031–2032"] --> W4["Leg v7.4<br/>2033–2034"] --> W5["Leg v7.5<br/>2035–2036"]
```

| Release | Window | `--epoch` | Newly Unlocked Extensions | Key Expiring Patents |
| :---: | :---: | :---: | :--- | :--- |
| **`Leg v7.0`** | **2026.12** | `2026` | **Current Baseline**: Thumb-2 + `IT` block, `VFPv3-D16`, 2-level `VMSAv7` MMU, Gen-1 `SMC`, `DMB`/`DSB`/`ISB` | `US7178011B2` · `US6282634B1` |
| `Leg v7.1` | 2027–2028 | `2028` | Non-blocking multi-miss L1 D-Cache, 6-cycle M-profile tail-chaining, homogeneous dual-core lockstep | `US7856532B2` (`2027-12-05`) |
| `Leg v7.2` | 2029–2030 | `2030` | I-Cache linefill pre-decode, SMP snoop coherency, `VLD2..4` SIMD interleave, `v7E-M` packed DSP (`SMLAD`) | `US7917735B2` · `US9557994B2` |
| `Leg v7.3` | 2031–2032 | `2031` / `2032` | `VTBL`/`VZIP` 128-bit SIMD permute, `HVC`/`ERET` virtualization, A-profile `SDIV`/`UDIV`, initial 40-bit `LPAE` | `US8255446B2` · `US8418175B2` |
| `Leg v7.4` | 2033–2034 | `2034` | Heterogeneous multi-cluster coherency, `LPAE` unified Walk-Cache | `US9304923B2` · `US9684601B2` |
| `Leg v7.5` | 2035–2036 | `2035` / `2036` | Single-pass fused `VFMA.F32`, half-precision `F16` conversion, nested Stage-1 + Stage-2 virtualization MMU | `US9696964B2` · `US9996474B2` |

---

## Core Patent Expiration Audit (47 Verified Patents incl. USPTO PTA)

```mermaid
pie showData
    title 47 Audited Patents (Baseline: 2026-12-16)
    "Expired · Active in v7.0 Baseline" : 10
    "2027–2036 Scheduled Unlock Queue" : 26
    "2037+ Long-Term Quarantine (Avoided)" : 11
```

| Status | Patent | Mechanism | Filing + PTA | Statutory Expiry | Baseline Disposition |
| :---: | :--- | :--- | :---: | :---: | :--- |
| Expired | `US5568646A` | 16-bit `T16` compressed instruction mapping | `1994-09-19` (`0d`) | `2014-09-19` | Enabled across all profiles |
| Expired | `US6282634B1` | `VFPv3` aliased scalar/vector register bank | `1998-05-27` (`0d`) | `2018-05-27` | Enabled in `Legv7Max` |
| **Expired** | **`US7178011B2`** | **`T32` `IT` 4-instruction predication block** | `2004-01-29` (`+318d`) | **`2024-12-12`** | **Enabled across all profiles** |
| Queued | **`US7856532B2`** | Non-blocking L1 cache miss/allocation logic | `2006-11-03` (**`+397d PTA`**) | **`2027-12-05`** | Still active via PTA! Bypassed via direct-mapped write-through |
| Queued | `US9557994B2` | N-way SIMD interleave (`VLD2..4`) | `2009-10-14` (`+206d`) | `2030-05-08` | Blocked until `--epoch 2030` |
| Queued | `US8255446B2` | SIMD byte permute + arithmetic (`VTBL`) | `2007-11-29` (`+1307d`) | `2031-06-28` | Blocked until `--epoch 2031` |
| Queued | `US9696964B2` | Single-pass fused multiply-add (`VFMA.F32`) | `2014-12-11` (`+259d`) | `2035-08-27` | Uses non-fused `VMLA`; unlocks `2035` |
| Red-Line | `US10528355B2` | Zero-cycle `MOV` elimination in register rename | `2015-12-24` (`+394d`) | `2037-01-21` | Avoided (`MOV` executes via ALU pipe) |

---

## Quickstart (Python 3.9+, Zero Third-Party Dependencies)

```bash
# 1. Run full encoding, disassembler round-trip & patent-gate unit tests
python -m unittest discover -s tests -v

# 2. Assemble with 2026 patent gate (active post-2026 opcodes raise a PatentGateError)
python tools/legv7_asm.py --profile embedded --epoch 2026 demo.s -o demo.hex

# 3. Disassemble binary or Verilog hex image
python tools/legv7_asm.py -d --mode thumb demo.hex

# 4. Audit unlocked vs quarantined instructions/patents for any year (2026..2036)
python tools/legv7_patent_audit.py --epoch 2026 --verify-db
```

## Versioning (`Leg<YYYY>-<N>`) & License

All commits and releases follow **`Leg<Year>-<Sequence>`** (e.g., `Leg2026-1` .. `Leg2026-5`). Code & schemas: **Apache-2.0**; specifications & audit datasets: **CC-BY-4.0**.
