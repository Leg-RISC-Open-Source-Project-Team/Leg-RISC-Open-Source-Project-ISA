# Leg RISC Open Source Project — `Leg v6` Instruction Set Architecture Specification (`Leg2026-9`)

[**简体中文**](./LEGV6_ISA_SPEC_2026.md) · **English** · [**日本語**](./LEGV6_ISA_SPEC_2026.ja.md)

> **Project**: `Leg RISC Open Source Project` (`Leg-RISC-Open-Source-Project-ISA`)  
> **Profiles**: **`Legv6Embedded`** (M0 / M0+ MCU class) & **`Legv6SMP`** (`ARM11 MPCore` 1–4 Core Coherent SMP class)  
> **Design Principle**: Engineered directly on the clean-room, backward-compatible **`Leg v7` micro-op (`leg_uop_t`) superset**, 100% patent-clear at `--epoch 2026`  
> **Machine-Readable Database**: [`isa/legv6_isa_db.json`](../isa/legv6_isa_db.json)

---

## 1. Architectural Overview & Profiles Matrix

Because `Leg v7` is a strict binary backward-compatible superset of `v6` / `v6K` / `v6-M` and all foundational 1994–2005 `v6` patents expired on or before 2025, `Leg v6` shares the clean-room `leg_uop_t` execution foundation while offering both strict `v6-M` 56-instruction enforcement (`STRICT_V6M_ISA = 1`) and upward `Leg v7` compatibility (`STRICT_V6M_ISA = 0`):

| Dimension | `Legv6Embedded` (M0) | `Legv6Embedded` (M0+) | `Legv6SMP` (`MPCore`) | `Legv7Max` Upgrade (A7-Class) |
| :--- | :---: | :---: | :---: | :---: |
| **Reference IP Core** | **`Radix-Embedded0`** | **`Radix-Embedded0Plus`** | **`Radix-Max0`** | **`Radix-Max0Performance`** |
| **CLI `--profile`** | `v6embedded` (`v6m`) | `v6embedded` (`v6m`) | `v6smp` (`max0` / `mpcore`) | `max` |
| **GNU GCC Target** | `-mcpu=cortex-m0 -mthumb` | `-mcpu=cortex-m0plus -mthumb` | `-mcpu=mpcore -mfpu=vfp -marm` | `-mcpu=cortex-a7 -mfpu=vfpv3-d16` |
| **`CPUID` / `MIDR`** | `0x4C06_C200` | `0x4C06_C601` | `0x4C0F_B024` | `0x4C0F_C075` |
| **Pipeline** | 3-Stage In-Order | **2-Stage Zero-Bubble** | Single-Issue 1–4 Core SMP | **Restricted Dual-Decode + Partial Dual-Issue** |
| **System Extensions** | 2-bit `0xC0` 32-IRQ `LegVIC` | **`SCB->VTOR` + 1-Cycle `IOPORT` (`0xD000_0000`) + 8-Region `PMSAv6` MPU + Dual-Core `LegFabric-MC` SoC** | **`PERIPHBASE` (`0x1F00_0000`) `LegSCU` Write-Snoop + `LegDIC` 3D `SGI`/`PPI`/`SPI` + 2-Level MMU + VFP** | Full `Legv7Max` + `SDIV`/`UDIV` + `TTBR0/1` MMU + `LegSCU`/`LegDIC` |

---

## 2. `Legv6Embedded` 56-Instruction Set (`STRICT_V6M_ISA = 1`)

- **50 `T16` (16-bit) Instructions**: `ADCS`, `ADD`, `ADDS`, `ADR`, `ANDS`, `ASRS`, `B`, `B<cc>`, `BICS`, `BKPT`, `BLX`, `BX`, `CMN`, `CMP`, `CPSID`, `CPSIE`, `EORS`, `LDMIA`, `LDR`, `LDRB`, `LDRH`, `LDRSB`, `LDRSH`, `LSLS`, `LSRS`, `MOV`, `MOVS`, `MULS`, `MVNS`, `NOP`, `ORRS`, `POP`, `PUSH`, `REV`, `REV16`, `REVSH`, `RORS`, `RSBS`, `SBCS`, `SEV`, `STMIA`, `STR`, `STRB`, `STRH`, `SUB`, `SUBS`, `SVC`, `SXTB`, `SXTH`, `TST`, `UDF`, `UXTB`, `UXTH`, `WFE`, `WFI`, `YIELD`.
- **6 `T32` (32-bit) System Instructions**: `BL`, `MRS`, `MSR`, `DSB`, `DMB`, `ISB`.

---

## 3. `Legv6SMP` (`Radix-Max0`) & MPCore Private Memory Region (`0x1F00_0000`)

Discovered via `MRC p15, 4, Rd, c15, c0, 0` (`CBAR = PERIPHBASE`):
- `+0x0000` **`LegSCU`**: Hardware L1 D-cache write-snoop invalidation broadcaster & 4-core Global `LDREX`/`STREX` Exclusive Monitor;
- `+0x0100` **`LegDIC` Banked CPU Interface** & `+0x1000` **`LegDIC` Distributor** (`SGI 0..15` 3D per-source/per-target matrix, `PPI #29` Private Timer, `SPI 32..63`);
- `+0x0200` **64-Bit Global Timer** & `+0x0600` **Banked Per-CPU Private Timers**.
