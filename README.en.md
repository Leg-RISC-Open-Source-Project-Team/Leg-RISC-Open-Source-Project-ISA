<div align="center">

<img src="./assets/leg-risc-logo.jpg" width="220" alt="Leg RISC Open Source Project Logo" />

# Leg RISC Open Source Project — ISA & Toolchain

### Open-Source, Clean-Room `Leg v7` & Backward-Compatible `Leg v6` Instruction Set Architecture
*Native `Leg v7` & `Leg v6` Specifications, 2026–2036 Patent-Expiration Roadmap, 47-Patent Audit DB & Epoch-Gated Toolchain*

[**简体中文**](./README.md) · **English** · [**日本語**](./README.ja.md)

[![Release](https://img.shields.io/badge/Release-Leg2026--9-7C3AED)](./CHANGELOG.md)
[![Leg v7 ISA](https://img.shields.io/badge/ISA-Leg_v7_(Embedded_%7C_Realtime_%7C_Max)-16A34A)](./spec/LEGV7_ISA_SPEC_2026.md)
[![Leg v6 ISA](https://img.shields.io/badge/ISA-Leg_v6_(v6Embedded_%7C_v6SMP)-0D9488)](./spec/LEGV6_ISA_SPEC_2026.en.md)
[![Patent Baseline](https://img.shields.io/badge/Patent_Epoch-2026--12--17-D97706)](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
[![Python](https://img.shields.io/badge/Toolchain-Python_3.9+_Zero--Dep-2563EB)](./tools)
[![License](https://img.shields.io/badge/License-Apache--2.0_%2F_CC--BY--4.0-0284C7)](./LICENSE)

[**Working Group**](https://github.com/Leg-RISC-Open-Source-Project-Team) · [**IP Cores Repo**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP/blob/main/README.en.md) · [**`Leg v7` Spec**](./spec/LEGV7_ISA_SPEC_2026.md) · [**`Leg v6` Spec (EN)**](./spec/LEGV6_ISA_SPEC_2026.en.md) · [**10-Year Roadmap**](./docs/ROADMAP_2026_2036.md) · [**47-Patent Table**](./docs/CORE_PATENT_EXPIRATION_TABLE.md)

</div>

---

## Overview

Foundational instruction set and microarchitectural patents from the ARMv6 and ARMv7 eras have progressively entered the public domain.

**Leg RISC Open Source Project (`Leg-RISC-Open-Source-Project-ISA`)** defines and maintains both **`Leg v7`** and our backward-compatible **`Leg v6`** clean-room instruction set architectures—100% binary-compatible with standard `arm-none-eabi-gcc` toolchains and governed by strict statutory patent expiration accounting (filing date + 20 years + USPTO PTA days).

```mermaid
flowchart TD
    ROOT["Leg-RISC-Open-Source-Project-ISA"]
    ROOT --> V7["Leg v7 Mainline ISA<br/>spec/LEGV7_ISA_SPEC_2026.md · isa/legv7_isa_db.json"]
    ROOT --> V6["Leg v6 Backward-Compatible ISA<br/>spec/LEGV6_ISA_SPEC_2026.en.md · isa/legv6_isa_db.json"]
    ROOT --> PAT["docs/ & patents/<br/>47-Patent Audit DB + 2026–2036 Roadmap"]
    ROOT --> TOOL["tools/ & tests/<br/>Zero-Dep Assembler / Disassembler / Patent Audit CLI"]
    V7 -. "Hardware IP Repo" .-> IP7["Radix-Embedded3 · Radix-RT4<br/>Radix-Max0Performance (A7-Class) · Radix-Max9 (A9-Class)"]
    V6 -. "Hardware IP Repo" .-> IP6["Radix-Embedded0 (M0) · Radix-Embedded0Plus (M0+)<br/>Radix-Max0 (MPCore-Class 1–4 Core SMP)"]
```

---

## 1. `Leg v7` Architectural Profiles

| Dimension | `Legv7Embedded` | `Legv7Realtime` | `Legv7Max` |
| :--- | :---: | :---: | :---: |
| **Compatibility Target** | ARMv7-M (`-mcpu=cortex-m3`) | ARMv7-R (`-mcpu=cortex-r4`) | ARMv7-A (`-mcpu=cortex-a7` / `cortex-a9`) |
| **Instruction Encodings** | Pure `T16` + `T32` | `A32` + `T16` + `T32` | `A32` + `T16` + `T32` |
| **`IT` Predication Block** | Supported (exp. 2024-12) | Supported | Supported |
| **Memory Protection / MMU** | — | 8-Region `PMSAv7` MPU + TCM | 2-Level `VMSAv7` MMU (`TTBR0/1` + `ASID`) |
| **Floating-Point (`VFPv3-D16`)** | — | — | Supported (`S0–S31`) |
| **Assembler Flag** | `--profile embedded` | `--profile realtime` | `--profile max` |
| **Reference IP Cores** | **`Radix-Embedded3`** (1–4 Cores) | **`Radix-RT4`** (In-Order Dual-Issue) | **`Radix-Max0Performance`** (A7-Class Partial Dual-Issue)<br/>**`Radix-Max9`** (A9-Class OoO Dual-Issue) |

---

## 2. `Leg v6` Backward-Compatible Profiles (Engineered on the `Leg v7` Superset)

Full specification: [**`spec/LEGV6_ISA_SPEC_2026.en.md`**](./spec/LEGV6_ISA_SPEC_2026.en.md) · Machine-readable DB: [`isa/legv6_isa_db.json`](./isa/legv6_isa_db.json).

| Dimension | `Legv6Embedded` (M0) | `Legv6Embedded` (M0+) | `Legv6SMP` (`MPCore` Class) |
| :--- | :---: | :---: | :---: |
| **Compatibility Target** | ARMv6-M (`-mcpu=cortex-m0`) | ARMv6-M (`-mcpu=cortex-m0plus`) | ARMv6K SMP (`-mcpu=mpcore -mfpu=vfp`) |
| **Instruction Scope** | 50 `T16` + 6 `T32` (`BL`/`MRS`/`MSR`/`DSB`/`DMB`/`ISB`) | 50 `T16` + 6 `T32` + Relocatable `VTOR` | `A32` + `T16` + Media (`UXT*`/`SXT*`/`REV*`) + `LDREX`/`STREX` + `VFP` |
| **Key Hardware Features** | 3-Stage Pipeline + 2-bit `0xC0` 32-IRQ `LegVIC` | **2-Stage Zero-Bubble** + `SCB->VTOR` + **1-Cycle `IOPORT` (`0xD000_0000`)** + **8-Region `PMSAv6` MPU** + Dual-Core `LegFabric-MC` | **`PERIPHBASE` (`0x1F00_0000`)**: `LegSCU` L1 D$ Write-Snoop + `LegDIC` `SGI`/`PPI #29` + 2-Level MMU + VFP |
| **Assembler Flag** | `--profile v6embedded` (`v6m`) | `--profile v6embedded` (`v6m`) | `--profile max0` (`v6smp` / `mpcore`) |
| **Reference IP Core** | **`Radix-Embedded0`** (`0x4C06C200`) | **`Radix-Embedded0Plus`** (`0x4C06C601`) | **`Radix-Max0`** (`0x4C0FB024`, 1–4 Core SMP) |

---

## 3. Quickstart & 2026–2036 Patent-Expiration Roadmap

```bash
python -m unittest discover -s tests -v
python tools/legv7_asm.py --profile v6embedded --epoch 2026 m0_demo.s -o m0_demo.hex
python tools/legv7_asm.py --profile max0       --epoch 2026 max0_smp.s -o max0_smp.hex
python tools/legv7_asm.py --profile max        --epoch 2026 max0perf_a7.s -o max0perf_a7.hex
python tools/legv7_patent_audit.py --epoch 2026 --verify-db
```

See [`docs/ROADMAP_2026_2036.md`](./docs/ROADMAP_2026_2036.md), [`docs/CORE_PATENT_EXPIRATION_TABLE.md`](./docs/CORE_PATENT_EXPIRATION_TABLE.md), and [`CHANGELOG.md`](./CHANGELOG.md) (`Leg2026-1` .. `Leg2026-9`). Code & JSON schemas: **Apache-2.0**; specifications & patent tables: **CC-BY-4.0**.
