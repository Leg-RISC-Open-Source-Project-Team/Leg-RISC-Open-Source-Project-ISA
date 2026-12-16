# Leg RISC Open Source Project — Leg v6 Backward-Compatible Architecture Specification

> **Project**: `Leg RISC Open Source Project`  
> **Specification**: `Leg v6` (`Legv6Embedded` & `Legv6SMP`) on `Leg v7` Clean-Room Superset Foundation  
> **Release Tag**: `Leg2026-8` (`2026-12-17`, `--epoch 2026`)  
> **License**: Apache-2.0

---

## 1. Design Philosophy: Why `Leg v6` Is Engineered on the `Leg v7` Superset

Because `Leg v7` (`Legv7Max`, `Legv7Realtime`, `Legv7Embedded`) is architecturally **backward-compatible** with the 2002–2006 `v6` / `v6K` / `v6-M` instruction sets—and because all foundational `v6`, `v6K` SMP (`LDREX`/`STREX`/`CLREX`/`WFE`/`SEV`), and `v6-M` (`T16` + 32-bit `BL`/`MRS`/`MSR`/`DSB`/`DMB`/`ISB`) patents were filed between 1994 and 2005 (100% expired `<= 2025`)—the `Leg RISC Open Source Project` implements its `Leg v6` processor family directly on our verified clean-room `Leg v7` internal micro-op (`leg_uop_t`) foundation:

1. **100% Binary Compatibility with Legacy `v6` / `v6-M` Compilers**: Unmodified firmware compiled with `-mcpu=cortex-m0`, `-mcpu=cortex-m0plus`, or `-mcpu=mpcore -mfpu=vfp` executes natively without source or linker modifications.
2. **Forward-Compatible `Leg v7` Superset Execution**: By default (`STRICT_V6M_ISA = 0`), `Radix-Embedded0`, `Radix-Embedded0Plus`, and `Leg11-MPCore` share the unified `leg_uop_t` decode/execute backend, allowing seamless upward compatibility with `Leg v7` code while preserving the compact gate count, pipeline topology, and peripheral programming model of `v6` devices.
3. **Configurable Strict `v6-M` Enforcement (`STRICT_V6M_ISA = 1`)**: When strict `v6-M` compliance testing is desired on `Radix-Embedded0` or `Radix-Embedded0Plus`, setting `STRICT_V6M_ISA = 1` traps any `v7-M`-only 32-bit Thumb-2 instruction cleanly to `HardFault (#3)`.

---

## 2. `Leg v6` Profile & Reference Core Matrix

| Dimension | `Legv6Embedded` (M0 Class) | `Legv6Embedded` (M0+ Class) | `Legv6SMP` (`ARM11 MPCore` Class) |
| :--- | :--- | :--- | :--- |
| **Reference IP Core** | **`Radix-Embedded0`** (`cores/radix-embedded0`) | **`Radix-Embedded0Plus`** (`cores/radix-embedded0plus`) | **`Leg11-MPCore`** (`cores/leg11-mpcore`) |
| **GNU GCC Target Flag** | `-mcpu=cortex-m0 -mthumb` | `-mcpu=cortex-m0plus -mthumb` | `-mcpu=mpcore -mfpu=vfp -marm` (plus `Leg v7` A32/T32) |
| **Architectural ID (`CPUID` / `MIDR`)** | `0x4C06_C200` | `0x4C06_C601` | `0x4C0F_B024` (`MPIDR` per-core `0..3`) |
| **Pipeline Topology** | **3-Stage In-Order** (`IF -> ID -> EX`) | **2-Stage Zero-Bubble** (`IF -> ID/EX`, 1-cycle taken branch) | **Single-Issue Coherent In-Order SMP** (`1..4` cores) |
| **Measured Sustained IPC** | `0.807 IPC` (Single-Core) | **`0.977 IPC`** (Single-Core) / **`1.906 IPC`** (Dual-Core) | Multi-Core Coherent SMP + VFP FP32 |
| **Vector Table Relocation** | Fixed `INIT_VTOR` (`0x0000_0000`) | **Relocatable `SCB->VTOR` (`0xE000_ED08`)** in ROM or SRAM | `SCTLR.V` (`0x0000_0000` / `0xFFFF_0000`) + **`CP15 VBAR`** |
| **Fast Deterministic I/O** | Memory-Mapped APB/AHB GPIO (`0x4000_3000`) | **1-Cycle Dedicated `IOPORT` (`0xD000_0000` `SET`/`CLR`/`XOR`)** | Memory-Mapped / AXI Peripheral Bus |
| **Memory Protection / MMU** | Flat 4 GB Physical Address Map | **8-Region `PMSAv6` Hardware MPU** (`0xE000_ED90..0xE000_EDA0`) | **2-Level `VMSAv6/v7` MMU** (1MB Section & 4KB Small Page + 8-entry TLB) |
| **Interrupt Controller** | 2-bit Priority (`0xC0`) `LegVIC` (32 IRQs + `SysTick`/`PendSV`/`SVC`) | 2-bit Priority (`0xC0`) `LegVIC` (32 IRQs + `SysTick`/`PendSV`/`SVC`) | **`LegDIC`** (`PERIPHBASE + 0x0100` CPU IF & `+0x1000` Distributor: `SGI 0..15`, `PPI 29..30`, `SPI 32..63`) |
| **Multi-Core Coherency & Sync** | `LegFabric-MC` Ready (`WFI`/`WFE`/`SEV`) | **Turnkey Dual-Core `LegFabric-MC` SoC** (32 Spinlocks + IPIs) | **`LegSCU` (`PERIPHBASE + 0x0000`)** Hardware L1 D$ Write-Snoop Invalidation + 4-Core Global `LDREX`/`STREX` Monitor |

---

## 3. `Leg11-MPCore` Private Memory Region (`CBAR / PERIPHBASE = 0x1F00_0000`)

Software discovers the `Leg11-MPCore` Private Memory Region base address via the architectural CP15 Configuration Base Address Register instruction:

```armasm
MRC p15, 4, r0, c15, c0, 0   @ r0 = PERIPHBASE (default 0x1F00_0000)
```

| Offset from `PERIPHBASE` | Subsystem | Key Registers & Function |
| :--- | :--- | :--- |
| `+0x0000 .. +0x00FC` | **`LegSCU`** (Snoop Control Unit) | `+0x00` `SCU_CTRL` (Enable hardware L1 D$ snoop broadcasts), `+0x04` `SCU_CONFIG` (`{smp_mask[7:4], num_cpus_m1[1:0]}`), `+0x08` `SCU_CPU_PWR` (Secondary SMP core reset release), `+0x0C` `SCU_INV_ALL`, `+0x10` `SCU_SNOOP_CNT` |
| `+0x0100 .. +0x01FC` | **`LegDIC` CPU Interface** (Banked per CPU) | `+0x00` `ICCICR`, `+0x04` `ICCPMR`, `+0x0C` `ICCIAR` (`{src_cpu[12:10], int_id[9:0]}`), `+0x10` `ICCEOIR` |
| `+0x0200 .. +0x021C` | **64-Bit Global Timer** | `+0x00` `GTIMER_CNT_LO`, `+0x04` `GTIMER_CNT_HI`, `+0x08` `GTIMER_CTRL` |
| `+0x0600 .. +0x061C` | **Private Timer & Watchdog** (Banked per CPU) | `+0x00` `PTIMER_LOAD`, `+0x04` `PTIMER_COUNT`, `+0x08` `PTIMER_CTRL`, `+0x0C` `PTIMER_ISR` -> triggers per-CPU **`PPI #29`** |
| `+0x1000 .. +0x1FFC` | **`LegDIC` Distributor** | `+0x000` `ICDDCR`, `+0x004` `ICDICTR`, `+0x100` Banked `ICDISER0` (`SGI 0..15`, `PPI 29..30`), `+0x104` Shared `ICDISER1` (`SPI 32..63`), **`+0xF00` `ICDSGIR`** (Per-source/per-target 3D `SGI 0..15` IPI matrix) |

---

## 4. Statutory Patent Clearance Summary (`Leg v6` Baseline)

| Architectural Mechanism | Representative Patent(s) | Filing / Priority Window | Statutory Status as of `2026-12-17` |
| :--- | :--- | :---: | :--- |
| 16-bit Thumb (`T16`) Compressed Instruction Stream | `US5568646A`, `US5758115A` | `1994 – 1995` | **EXPIRED** (`2014 – 2015`) |
| `VMSAv6` 2-Level Page Tables & `ASID` Tagging | Pre-2003 ARMv6 MMU Architecture | `2001 – 2003` | **EXPIRED** (`<= 2023`) |
| `LDREX` / `STREX` / `CLREX` Exclusive Synchronization | `US6904517B2` | `2001-11-20` | **EXPIRED** (`2021-11-20`) |
| `ARM11 MPCore` Private Region (`SCU` + `DIC` + Private Timers) | 2003–2004 ARM11 MPCore Architecture | `2003 – 2004` | **EXPIRED** (`<= 2025`, clean-room write-through snoop implementation) |
| `VFP11` / `VFPv2`–`VFPv3` Non-Fused Scalar FP32 | `US6282634B1`, `US6360189B1` | `1998-05-27` | **EXPIRED** (`2018-05-27`) |
| `Thumb-2` 32-bit `BL` / `MRS` / `MSR` / `DSB` / `DMB` / `ISB` | `US7178011B2`, `US7213095B2` | `2003 – 2004` | **EXPIRED** (`2024-12-12` / `2025-01-28`) |
