# Leg RISC Open Source Project — Leg v7 Architectural Profiles Matrix

> **Project**: `Leg RISC Open Source Project`  
> **Subproject**: `Leg v7`  
> **Baseline Version**: `Leg2026-1` (`2026-12-16`, `--epoch 2026`)

---

## 1. Core Architectural Matrix (`Legv7Max` vs `Legv7Realtime` vs `Legv7Embedded`)

| Dimension | `Legv7Max` (Application Profile) | `Legv7Realtime` (Real-Time Profile) | `Legv7Embedded` (Microcontroller Profile) |
| :--- | :--- | :--- | :--- |
| **CLI Profile Selector** | `--profile max` | `--profile rt` | `--profile embedded` |
| **Reference Hardware Core Repo** | `radix-max0-performance` (`Radix-Max0Performance` A7-class partial dual-issue) & `radix-max9` (`Radix-Max9` A9-class OoO dual-issue) | `radix-rt4` (`Radix-RT4` Dual-Issue core) | `radix-embedded3` (`Radix-Embedded3` 3-stage core) |
| **Target Ecosystem Class** | Rich OS (Linux / BSD / TEE) | Hard Real-Time (Automotive / Storage / Industrial) | Ultra-Low-Power MCU / RTOS / Bare-Metal |
| **Instruction Encodings** | `A32` + `T16` + `T32` (Full Interworking) | `A32` + `T16` + `T32` (Full Interworking) | **Pure `T16` + `T32`** (`A32` strictly illegal) |
| **`T32` `IT` Predication (`US7178011B2`)** | Active in `Leg2026-1` (exp `2024-12-12`) | Active in `Leg2026-1` (exp `2024-12-12`) | Active in `Leg2026-1` (exp `2024-12-12`) |
| **Privilege & Exception Modes** | `USR`, `SYS`, `SVC`, `ABT`, `UND`, `IRQ`, `FIQ`, **`MON`** (`0x16`); (`HYP` unlocks `2032`) | `USR`, `SYS`, `SVC`, `ABT`, `UND`, `IRQ`, `FIQ`; (`HYP` unlocks `2032`) | `Thread` (Privileged / Unprivileged) & `Handler` |
| **Stack & Banked Registers** | Banked `SP`/`LR`/`SPSR` per mode + `FIQ` `R8–R14` | Banked `SP`/`LR`/`SPSR` per mode + **`FIQ` `R8_fiq–R14_fiq`** | Dual Stack Pointers **`MSP` / `PSP`** (`CONTROL.SPSEL`) |
| **Memory Translation / Protection** | **`VMSAv7` 32-bit Short-Descriptor MMU** (1MB Section & 4KB Small Page, `TTBR0`, `DACR`, `AP`, `XN`) | **`PMSAv7` 8-Region Hardware MPU** (`DRBAR`/`DRSR`/`DRACR`) + Zero-Wait **`ITCM`/`DTCM`** | 32-bit Harvard Map + Optional `PMSAv7` MPU + Optional **Bit-Banding** (`US20050177691A1`) |
| **System Control Mechanism** | `CP15` (`MCR` / `MRC` `p15`) | `CP15` (`MCR` / `MRC` `p15`) | Memory-Mapped **`LegVIC` (`0xE000E000`)** + `MRS`/`MSR` `SYSM` |
| **Interrupt Latency Mechanism** | Vector table / `VBAR` + `SRS`/`RFE`/`CPS` | `FIQ` zero-save register bank + 0-wait `ITCM` | Hardware 8-word AAPCS auto-stacking + `EXC_RETURN` (`0xFFFFFFF1/F9/FD`) |
| **Hardware Integer `SDIV` / `UDIV`** | Quarantined until `--epoch 2032` | **Active in `Leg2026-1` (`2026`)** | **Active in `Leg2026-1` (`2026`)** |
| **Saturating Arithmetic (`QADD`..)** | **Active in `Leg2026-1` (`2026`)** | **Active in `Leg2026-1` (`2026`)** | Partial (`SSAT`/`USAT` base; `SSAT16`/`QASX` unlock `2030`) |
| **Security Monitor / Isolation** | Gen-1 **`SMC` & `SCR.NS`** (`US7949866B2` exp `2024`) | MPU Privilege / Execute-Never (`XN`) isolation | Unprivileged Thread + `LegVIC` (`2032` adds hardware dual-world state scrubbing) |
| **Floating-Point & Vector (`2026`)** | **`VFPv3-D16`** (`S0–S31` / `D0–D15`, `VADD`..`VMLA`) | Software FP in `2026` (Optional VFP; `VFMA` unlocks `2035`) | Software FP in `2026` (Single-pass `VFMA`/`FP16` unlock `2035–2036`) |

---

## 2. Instruction Group Availability & Patent-Epoch Unlock Matrix

| Instruction Group (`legv7_isa_db.json`) | `Legv7Max` | `Legv7Realtime` | `Legv7Embedded` | Governing Patent(s) & Statutory Expiration | Unlock `--epoch` |
| :--- | :---: | :---: | :---: | :--- | :---: |
| `BASE_A32_ALU_MEM_BRANCH` | **2026** | **2026** | Illegal (`No A32`) | Pre-2003 base 32-bit RISC (Expired `<= 2023`) | **`2026`** |
| `THUMB1_T16_DENSE` | **2026** | **2026** | **2026** | `US5568646A` (Expired `2014-09-19`) | **`2026`** |
| `THUMB2_T32_PREDICATION_AND_EXT` | **2026** | **2026** | **2026** | `US7178011B2` (Expired `2024-12-12`) | **`2026`** |
| `HW_INTEGER_DIVIDE_RT_EMBEDDED` | Unlocks `2032` | **2026** | **2026** | 2004–2005 RT/MCU base ISA (Expired `<= 2025`) | **`2026`** |
| `SATURATING_DSP_QALU` | **2026** | **2026** | — | Pre-2004 saturating Q-ALU (Expired `<= 2024`) | **`2026`** |
| `SYNC_BARRIERS_AND_SYSTEM` | **2026** | **2026** | **2026** (T32 subset) | `US6904517B2` (`2021-11-20`), `US7213095B2` (`2025-01-28`) | **`2026`** |
| `SEC_MONITOR_GEN1` (`SMC`) | **2026** | — | — | `US7949866B2` (`2024-02-28`), `US8086829B2` (`2024-08-30`) | **`2026`** |
| `VFPV3_D16_SCALAR_FP` | **2026** | Optional | — | `US6282634B1`, `US6360189B1` (`2018-05-27`) | **`2026`** |
| `PACKED_DSP_EMBEDDED4` (`SMLAD`..) | — | — | **Unlocks 2030** | `US9928065B2` (`2029-11-13`), `US8010772B2` (`2030-03-21`) | **`2030`** |
| `SIMD_NWAY_INTERLEAVE` (`VLD3.8`..) | **Unlocks 2030** | — | — | `US9557994B2` (Expires `2030-05-08`) | **`2030`** |
| `SIMD_PERMUTE_ARITH_FULL` (`VTBL.8`..) | **Unlocks 2031** | — | — | `US8255446B2` (Expires `2031-06-28`) | **`2031`** |
| `VIRTUALIZATION_HVC_AND_LPAE` (`HVC`) | **Unlocks 2032** | **Unlocks 2032** | — | `US8418175B2` (Expires `2032-01-25`) | **`2032`** |
| `FUSED_FMA_SINGLE_PASS` (`VFMA.F32`) | **Unlocks 2035** | **Unlocks 2035** | **Unlocks 2035** | `US9696964B2` (Expires `2035-08-27`) | **`2035`** |
| `FP16_HALF_PRECISION_CONV` (`VCVTB`..) | **Unlocks 2036** | **Unlocks 2036** | **Unlocks 2036** | `US9886239B2` (Expires `2036-01-12`) | **`2036`** |

---

## 3. Backward-Compatible `Leg v6` Profiles (`Legv6Embedded` & `Legv6SMP`)

Engineered directly on the backward-compatible `Leg v7` clean-room `leg_uop_t` foundation (`spec/LEGV6_COMPATIBILITY_SPEC.md`):

| Profile | CLI Flag | Reference Hardware Cores | Key Architectural Characteristics |
| :--- | :--- | :--- | :--- |
| **`Legv6Embedded`** | `--profile v6embedded` (`v6m`) | **`Radix-Embedded0`** (M0 3-Stage) · **`Radix-Embedded0Plus`** (M0+ 2-Stage + `VTOR` + 1-Cycle `IOPORT` + 8-Region `PMSAv6` MPU + Dual-Core `LegFabric-MC` SoC) | Pure Thumb (`-mcpu=cortex-m0` / `-mcpu=cortex-m0plus`), 2-bit `0xC0` priority `LegVIC`, upward-compatible with `Legv7Embedded` (`STRICT_V6M_ISA=0` default) |
| **`Legv6SMP`** | `--profile max0` (`v6smp` / `mpcore`) | **`Radix-Max0`** (1–4 Core Coherent SMP Cluster) | `A32` + `T16/T32` (`-mcpu=mpcore -mfpu=vfp`), Private Memory Region @ `PERIPHBASE = 0x1F00_0000` (`LegSCU` L1 D$ write-snoop coherency + `LegDIC` `SGI`/`PPI`/`SPI` + Private Timers), 2-level `VMSAv6/v7` MMU & VFP FP32 |
