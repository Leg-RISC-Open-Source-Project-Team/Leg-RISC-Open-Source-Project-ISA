# Leg RISC Open Source Project — Leg v7 ISA Reference Specification (`Leg2026-1`)

> **Project**: `Leg RISC Open Source Project`  
> **Subproject**: `Leg v7` (`Legv7Max`, `Legv7Realtime`, `Legv7Embedded`)  
> **Specification Version**: `Leg2026-1` (`Leg v7.0`, Baseline Statutory Audit Date: **`2026-12-16`**)  
> **Normative Machine-Readable Database**: [`isa/legv7_isa_db.json`](../isa/legv7_isa_db.json) (Schema: [`isa/legv7_isa_schema.json`](../isa/legv7_isa_schema.json))

---

## 1. Architectural Governance & Patent-Epoch Gate (`--epoch`)

Every instruction encoding, system control bit, exception mechanism, and memory descriptor format in **`Leg v7`** is governed by a verifiable **`unlock_epoch`** audited against statutory patent expiration records (including `35 U.S.C. § 154(b)` USPTO Patent Term Adjustment, PTA):

1. **Active Baseline (`unlock_epoch <= 2026`)**: Enabled by default in `Leg2026-1` tools (`legv7_asm.py --epoch 2026`) and clean-room hardware implementations (`PATENT_EPOCH = 2026`).
2. **Quarantined Scavenging Waves (`unlock_epoch in 2027..2036`)**: Tracked in [`isa/legv7_isa_db.json`](../isa/legv7_isa_db.json) and [`patents/core_patents_2026_2036.json`](../patents/core_patents_2026_2036.json). Attempting to assemble any quarantined instruction under `--epoch 2026` raises `PatentQuarantineError` citing the exact blocking patent number, expiration date, and unlock epoch. Hardware implementations built for `PATENT_EPOCH = 2026` trap quarantined bit patterns deterministically into Undefined Instruction (`MODE_UND` / `UsageFault` / `HardFault`).
3. **Commit & Release Tag Discipline**: All normative changes to this specification follow the **`Leg<YYYY>-<N>`** release identifier format (starting with **`Leg2026-1`**).

---

## 2. Execution States & Register Architecture

### 2.1 Instruction Stream Encodings
`Leg v7` defines three binary instruction stream encodings:
- **`A32` (`.arm`)**: Fixed 32-bit word-aligned instructions (`CPSR.T == 0`). Supported in **`Legv7Max`** and **`Legv7Realtime`**; architecturally illegal in **`Legv7Embedded`** (`ProfileError`).
- **`T16` (`.thumb` narrow)**: 16-bit halfword-aligned high-density instructions (`CPSR.T == 1` / `EPSR.T == 1`), where `hw0[15:11]` is NOT in `{0b11101, 0b11110, 0b11111}`. Supported across **all three profiles** (expired `US5568646A`, `2014-09-19`).
- **`T32` (`.thumb` wide)**: 32-bit halfword-aligned instructions stored as two consecutive little-endian 16-bit halfwords `[hw0, hw1]` where `hw0[15:11] in {0b11101, 0b11110, 0b11111}`. Supported across **all three profiles**, including 4-instruction conditional predication blocks (`IT`) per expired `US7178011B2` (`2024-12-12`).

Interworking between `A32` and `T16`/`T32` in `Legv7Max` and `Legv7Realtime` occurs via `BX Rm`, `BLX Rm`, `POP {..., pc}`, `LDR pc, [...]`, and `RFE`, using target address `bit[0]` to update `CPSR.T`.

### 2.2 General-Purpose & Banked Register Files

#### `Legv7Max` & `Legv7Realtime` Register Organization
- **Unbanked / Shared Low Registers**: `R0–R7` (shared across all privilege modes).
- **Mid Registers (`R8–R12`)**: Shared across `USR`, `SYS`, `SVC`, `ABT`, `UND`, `IRQ`, and `MON` (`Legv7Max`); **dedicated hardware shadow bank `R8_fiq–R12_fiq`** in `FIQ` mode (`0x11`) enabling zero-stack-save fast real-time interrupt handlers.
- **Banked Stack Pointer (`R13`/`SP`) & Link Register (`R14`/`LR`)**: Separate physical registers per exception mode (`USR/SYS`, `SVC`, `ABT`, `UND`, `IRQ`, `FIQ`, and `MON` in `Legv7Max`).
- **Program Counter (`R15`/`PC`)**: Reads as `instr_addr + 8` in `A32` state and `instr_addr + 4` in `T16`/`T32` state.
- **Program Status Registers (`CPSR` & `SPSR_<mode>`)**:
  - `bits[31:28]`: `N, Z, C, V` condition flags
  - `bit[27]`: `Q` sticky saturation flag
  - `bits[26:25], bits[15:10]`: `IT[7:0]` if-then conditional block state
  - `bits[8:6]`: `A` (asynchronous abort mask), `I` (IRQ mask), `F` (FIQ mask)
  - `bit[5]`: `T` (`0 = A32`, `1 = T16/T32`)
  - `bits[4:0]`: `M[4:0]` mode encoding (`USR=0x10`, `FIQ=0x11`, `IRQ=0x12`, `SVC=0x13`, `MON=0x16` [`Legv7Max` only], `ABT=0x17`, `UND=0x1B`, `SYS=0x1F`; `HYP=0x1A` quarantined until `--epoch 2032`)

#### `Legv7Embedded` Register Organization
- **Core Registers**: `R0–R12`, banked `R13` (`MSP` Main Stack Pointer in `Handler` mode or default `Thread` mode; `PSP` Process Stack Pointer in `Thread` mode when `CONTROL.SPSEL == 1`), `R14` (`LR`), `R15` (`PC`).
- **Combined `xPSR`**:
  - `APSR[31:27]`: `N, Z, C, V, Q`
  - `EPSR`: `T` bit (`bit[24]`, hardwired `1`; clearing causes fault) + `IT[7:0]` predication state
  - `IPSR[8:0]`: Active exception vector number (`0 = Thread mode`, `1 = Reset`, `2 = NMI`, `3 = HardFault`, `11 = SVCall`, `14 = PendSV`, `15 = SysTick`, `16+ = External IRQ0..N`)
- **Special Mask Registers** (accessed via `MRS`/`MSR` with `SYSM`): `PRIMASK` (`16`), `BASEPRI` (`17`), `BASEPRI_MAX` (`18`), `FAULTMASK` (`19`), `CONTROL` (`20`).

---

## 3. Instruction Encoding Reference (`Leg2026-1` Baseline)

### 3.1 `A32` 32-Bit Encodings (`Legv7Max`, `Legv7Realtime`)

| Instruction Class | Bits `[31:28]` | Bits `[27:20]` | Bits `[19:16]` | Bits `[15:12]` | Bits `[11:0]` | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Data Processing (Imm)** | `cond` | `001`, `opc[3:0]`, `S` | `Rn` | `Rd` | `rot[3:0]`, `imm8` | `imm32 = ROR(imm8, 2*rot)` |
| **Data Processing (Reg)** | `cond` | `000`, `opc[3:0]`, `S` | `Rn` | `Rd` | `sh_amt[4:0]`, `sh[1:0]`, `0`, `Rm` | Barrel shifter feeds ALU + `C_out` |
| **MOVW / MOVT (16-bit Imm)** | `cond` | `00110`, `T`, `00` | `imm4` | `Rd` | `imm12` | `T=0`: `MOVW`, `T=1`: `MOVT` |
| **MUL / MLA** | `cond` | `000000`, `A`, `S` | `Rd` | `Ra` | `Rm`, `1001`, `Rn` | 32x32->32 multiply(-accumulate) |
| **UMULL / SMULL** | `cond` | `00001`, `U`, `0`, `S` | `RdHi` | `RdLo` | `Rm`, `1001`, `Rn` | 32x32->64 widening multiply |
| **SDIV / UDIV (`RT`, `Max@2032`)** | `cond` | `011100`, `U`, `1` | `Rd` | `1111` | `Rm`, `0001`, `Rn` | `U=0`: `SDIV`, `U=1`: `UDIV` |
| **QADD / QSUB / QDADD / QDSUB** | `cond` | `00010`, `op[1:0]`, `0` | `Rn` | `Rd` | `00000101`, `Rm` | Sets sticky `CPSR.Q` on overflow |
| **BFI / BFC / UBFX / SBFX** | `cond` | `01111`, `op[2:0]` | `msb/w-1` | `Rd` | `lsb[4:0]`, `op2`, `Rn` | Bitfield insert / clear / extract |
| **Single Data Transfer (Imm)** | `cond` | `010`, `P,U,B,W,L` | `Rn` | `Rt` | `imm12` | Pre/post-indexed + base writeback |
| **Halfword / Signed Load-Store** | `cond` | `000`, `P,U,I,W,L` | `Rn` | `Rt` | `imm4H`, `1,S,H,1`, `Rm/imm4L` | `LDRH`/`STRH`/`LDRSB`/`LDRSH` |
| **Block Data Transfer (`LDM`/`STM`)** | `cond` | `100`, `P,U,0,W,L` | `Rn` | `reglist[15:12]` | `reglist[11:0]` | `PUSH` = `STMDB sp!`, `POP` = `LDMIA sp!` |
| **LDREX / STREX** | `cond` | `0001100`, `L` | `Rn` | `Rd/Rt` | `11111001`, `1111/Rt` | Local exclusive monitor atomic RMW |
| **Branch `B` / `BL`** | `cond` | `101`, `L`, `imm24[23:20]` | `imm24[19:16]` | `imm24[15:12]` | `imm24[11:0]` | Target = `PC + 8 + SignExt(imm24<<2)` |
| **Interworking `BX` / `BLX (reg)`** | `cond` | `00010010` | `1111` | `1111` | `111100`, `L`, `1`, `Rm` | Switches `CPSR.T <= Rm[0]` |
| **Supervisor / Monitor `SVC` / `SMC`** | `cond` | `1111xxxx` / `00010110` | ... | ... | `imm24` / `0111, imm4` | `SMC` legal in `Legv7Max` (`US7949866B2`) |
| **Barriers `CLREX`/`DSB`/`DMB`/`ISB`** | `1111` | `01010111` | `1111` | `1111` | `0000`, `op[3:0]`, `1111` | `op = 0x1 / 0x4 / 0x5 / 0x6` |
| **Coprocessor `MCR` / `MRC`** | `cond` | `1110`, `opc1`, `L` | `CRn` | `Rt` | `cp#`, `opc2`, `1`, `CRm` | `CP15` MMU/MPU/SysCtrl access |

### 3.2 `T16` & `T32` Mixed Halfword Encodings (All Three Profiles)

- **`T16` `IT` Conditional Predication Block** (`0xBF00 | (firstcond << 4) | mask[3:0]`, expired `US7178011B2`):
  - Predicates 1 to 4 subsequent `T16`/`T32` instructions without branch penalty.
  - `mask[3:0] == 4'b0000` encodes architectural `NOP` (`0xBF00`), `WFE` (`0xBF20`), `WFI` (`0xBF30`), `SEV` (`0xBF40`).
- **`T16` Compact Control & Data**:
  - `CBZ` / `CBNZ Rn, label`: `0xB100 | (op << 11) | (i << 9) | (imm5 << 3) | Rn` (`R0–R7`, even forward offset `0..126`).
  - `MOVS Rd, #imm8` (`0x2000`), `CMP Rn, #imm8` (`0x2800`), `ADDS/SUBS Rd, #imm8` (`0x3000`/`0x3800`), `PUSH {reglist, lr}` (`0xB400`), `POP {reglist, pc}` (`0xBC00`), `BX/BLX Rm` (`0x4700`), `SVC #imm8` (`0xDF00`), `CPSIE/CPSID aif` (`0xB660`).
- **`T32` 32-Bit Halfword Pairs `[hw0, hw1]`**:
  - **Modified 12-bit Immediate ALU**: `hw0 = 0xF000 | (i<<10) | (opc<<5) | (S<<4) | Rn`, `hw1 = (imm3<<12) | (Rd<<8) | imm8`.
  - **Shifted-Register ALU**: `hw0 = 0xEA00 | (opc<<5) | (S<<4) | Rn`, `hw1 = (imm3<<12) | (Rd<<8) | (imm2<<6) | (sh<<4) | Rm`.
  - **16-bit Immediate `MOVW` / `MOVT`**: `hw0 = 0xF240 | (i<<10) | (T<<7) | imm4`, `hw1 = (imm3<<12) | (Rd<<8) | imm8`.
  - **Long Branch `BL` / `B.W` / `B<cond>.W`**: `hw0 = 0xF000 | ...`, `hw1 = 0xD000 / 0x9000 / 0x8000 | ...` (`J1`/`J2` XOR-inverted sign extension).
  - **Hardware Integer Divide `SDIV` / `UDIV`**: `[0xFB90 | (U<<5) | Rn, 0xF0F0 | (Rd<<8) | Rm]`.
  - **Table Branch `TBB` / `TBH [Rn, Rm]`**: `[0xE8D0 | Rn, 0xF000 | (H<<4) | Rm]`.
  - **System Barriers & `MRS`/`MSR`**: `[0xF3BF, 0x8F2F/4F/5F/6F]` (`CLREX`/`DSB`/`DMB`/`ISB`), `[0xF3EF, 0x8000|(Rd<<8)|sysm]`, `[0xF380|Rn, 0x8800|sysm]`.

---

## 4. Exception Models & System Control

### 4.1 `Legv7Max` & `Legv7Realtime` Vector Table Model
- Base vector table at `0x00000000` (or `CP15 c12 VBAR` in `Legv7Max`):
  `0x00 Reset`, `0x04 Undefined Instruction (UND)`, `0x08 Supervisor Call (SVC)`, `0x0C Prefetch Abort (PABT)`, `0x10 Data Abort (DABT)`, `0x18 IRQ`, `0x1C FIQ`.
- **`Legv7Max` Secure Monitor (`MODE_MON = 0x16`)**: Entered via `SMC #imm4` from privileged Secure/Non-Secure modes using Separate Monitor Vector Base (`MVBAR`), controlled by `CP15 c1 SCR` (`bit[0] = NS`, `bit[1] = IRQ`, `bit[2] = FIQ`), relying strictly on expired `US7949866B2` and `US8086829B2`.

### 4.2 `Legv7Embedded` Vector Interrupt Controller (`LegVIC`)
- **System Control Space (`0xE000E000`)**:
  - `0xE000E010`: `SysTick` (`CSR`, `RVR`, `CVR`, `CALIB`)
  - `0xE000E100` / `0xE000E180`: `ISER0..N` / `ICER0..N` interrupt set/clear enable
  - `0xE000E400`: `IPR` byte-accessible priority registers
  - `0xE000ED04`: `ICSR` interrupt control & state (`PENDSVSET`, `PENDSTSET`, `VECTACTIVE`)
  - `0xE000ED08`: `VTOR` relocatable vector table offset register
- **AAPCS 8-Word Exception Stack Frame**: Upon exception entry, hardware automatically pushes `{R0, R1, R2, R3, R12, LR, ReturnPC, xPSR}` onto the active stack (`MSP` or `PSP`) and loads `LR` with `EXC_RETURN` (`0xFFFFFFF1` -> return to Handler/MSP; `0xFFFFFFF9` -> return to Thread/MSP; `0xFFFFFFFD` -> return to Thread/PSP).
- **Clean-Room Implementation Rule (`Leg2026-1`)**: Hardware implementations in 2026 execute stack push/pop via a deterministic multi-micro-op sequencer rather than overlapping tail-chaining state circuits (`US20070266374A1` family, scheduled for `Leg v7.1`).

---

## 5. Memory Management & Protection (`CP15`)

### 5.1 `Legv7Max`: `VMSAv7` Short-Descriptor 32-Bit MMU
- **`CP15` Register Map**:
  - `c1, c0, 0` (`SCTLR`): `M` (`bit[0]` MMU enable), `A` (`bit[1]` alignment check), `C` (`bit[2]` D-Cache enable), `I` (`bit[12]` I-Cache enable), `V` (`bit[13]` high vectors).
  - `c2, c0, 0` (`TTBR0`): 16 KB-aligned L1 translation table physical base (`TTBR0[31:14]`).
  - `c3, c0, 0` (`DACR`): 16 two-bit domain access control fields (`00=No Access`, `01=Client`, `11=Manager`).
  - `c5, c0, 0/1` (`DFSR` / `IFSR`) & `c6, c0, 0/2` (`DFAR` / `IFAR`): Precise fault syndrome and faulting virtual address.
  - `c8, c7, 0` (`TLBIALL`): Unified/split TLB invalidate all.
- **Page Table Descriptors**:
  - **1 MB Section (`L1[1:0] == 2'b10`)**: Physical frame `L1[31:20]`, `AP[2:0] = {L1[15], L1[11:10]}`, `Domain = L1[8:5]`, `XN = L1[4]`.
  - **Coarse Page Table Pointer (`L1[1:0] == 2'b01`) -> 4 KB Small Page (`L2[1:0] == 2'b10`)**: L2 index `VA[19:12]`, physical frame `L2[31:12]`, `AP[2:0] = {L2[9], L2[5:4]}`, `XN = L2[0]`.

### 5.2 `Legv7Realtime`: `PMSAv7` 8-Region MPU & `ITCM`/`DTCM`
- **8 Programmable MPU Regions (`CP15 c6`)**: Region number `RGNR` (`c6, c2, 0`), base address `DRBAR` (`c6, c1, 0`), size & enable `DRSR` (`c6, c1, 2`), access control `DRACR` (`c6, c1, 4`, including `XN` and `AP[2:0]`). Higher-numbered enabled regions take priority on overlap. Violations raise synchronous Prefetch/Data Aborts with exact `IFSR`/`DFSR` and `IFAR`/`DFAR`.
- **Tightly Coupled Memories**: Zero-wait-state deterministic `ITCM` and `DTCM` scratchpad windows for hard real-time ISRs.

---

## 6. `VFPv3-D16` Floating-Point Architecture (`Legv7Max`)

Legalized by expired `US6282634B1` (`2018-05-27`), `US6360189B1` (`2018-05-27`), and `US7490221B2` (`2025-10-16`):
- **Register File**: 32 single-precision IEEE-754 32-bit registers `S0–S31` aliased onto 16 double-precision 64-bit views `D0–D15` (`D[k] = {S[2k+1], S[2k]}`), plus `FPSCR` (`N, Z, C, V`, rounding mode `RMode[1:0]`, cumulative IEEE-754 exception flags).
- **Baseline Encodings (`CP10`, `cp_num = 4'b1010`)**:
  - `VADD.F32 Sd, Sn, Sm`: `cond | 0x0E300A00 | (D<<22) | (Vn<<16) | (Vd<<12) | (N<<7) | (M<<5) | Vm`
  - `VSUB.F32 Sd, Sn, Sm`: `cond | 0x0E300A40 | (D<<22) | (Vn<<16) | (Vd<<12) | (N<<7) | (M<<5) | Vm`
  - `VMUL.F32 Sd, Sn, Sm`: `cond | 0x0E200A00 | (D<<22) | (Vn<<16) | (Vd<<12) | (N<<7) | (M<<5) | Vm`
  - `VMLA.F32 Sd, Sn, Sm`: `cond | 0x0E000A00 | (D<<22) | (Vn<<16) | (Vd<<12) | (N<<7) | (M<<5) | Vm` (non-fused)
  - `VMLS.F32 Sd, Sn, Sm`: `cond | 0x0E000A40 | (D<<22) | (Vn<<16) | (Vd<<12) | (N<<7) | (M<<5) | Vm` (non-fused)
  - `VCMP.F32 Sd, Sm/#0.0`: `cond | 0x0EB40A40` (reg) / `0x0EB50A40` (`#0.0`)
  - `VMOV Sn, Rt` / `VMOV Rt, Sn` / `VMOV.F32 Sd, Sm`: `0x0E000A10` / `0x0E100A10` / `0x0EB00A40`
  - `VMRS Rt/APSR_nzcv, FPSCR`: `cond | 0x0EF10A10 | (Rt<<12)` (`Rt = 15` transfers `FPSCR.NZCV -> CPSR.NZCV`)
  - `VLDR.32` / `VSTR.32 Sd, [Rn, #+/-imm]`: `cond | 0x0D000A00 | (U<<23) | (D<<22) | (L<<20) | (Rn<<16) | (Vd<<12) | (imm>>2)`

---

## 7. Future-Epoch Quarantined Extensions (`2030..2036`) & `LegUop` Clean-Room Contract

### 7.1 Future-Epoch Encodings (Gated by `--epoch`)
The assembler and disassembler implement exact encodings for future waves, locked behind `--epoch`:
- **`--epoch 2030` (`Leg v7.2`)**:
  - `PACKED_DSP_EMBEDDED4` (`T32` only, `Legv7Embedded`): `SMLAD` (`0xFB20 / 0x0000`), `SMUAD` (`0xFB20 / 0xF000`), `SSAT16` (`0xF320`), `QASX` (`0xFA90 / 0xF010`), `QSAX` (`0xFAD0 / 0xF010`), `USAD8` (`0xFB70 / 0xF000`).
  - `SIMD_NWAY_INTERLEAVE` (`Legv7Max`, `US9557994B2` exp `2030-05-08`): `VLD2.8`/`VLD3.8`/`VLD4.8` and `VST2.8`/`VST3.8`/`VST4.8` (`0xF4200000` / `0xF4000000` Advanced SIMD structure load/store encoding).
- **`--epoch 2031` (`Leg v7.3a`)**:
  - `SIMD_PERMUTE_ARITH_FULL` (`Legv7Max`, `US8255446B2` exp `2031-06-28`): `VTBL.8` / `VTBX.8` (`0xF3B00800`), `VTRN.8`, `VUZP.8`, `VZIP.8`, `VQRDMLAH`.
- **`--epoch 2032` (`Leg v7.3b`)**:
  - `VIRTUALIZATION_HVC_AND_LPAE` (`Legv7Max`, `Legv7Realtime`, `US8418175B2` exp `2032-01-25`): `HVC #imm16` (`A32: 0xE1400070 | ((imm16>>4)<<8) | (imm16&0xF)`; `T32: [0xF7E0|imm4, 0x8000|imm12]`), `ERET` (`A32: 0xE160006E`; `T32: [0xF3DE, 0x8F00]`), plus `SDIV`/`UDIV` unlocked on `Legv7Max`.
- **`--epoch 2035` (`Leg v7.5a`)**:
  - `FUSED_FMA_SINGLE_PASS` (All profiles with FPU, `US9696964B2` exp `2035-08-27`): `VFMA.F32` (`0x0EE00A00`), `VFMS.F32` (`0x0EE00A40`), `VFNMA.F32` (`0x0EE00A40` negated), `VFNMS.F32` (`0x0EE00A00` negated).
- **`--epoch 2036` (`Leg v7.5b`)**:
  - `FP16_HALF_PRECISION_CONV` (`US9886239B2` exp `2036-01-12`): `VCVTB.F16.F32` (`0x0EB30A40`), `VCVTT.F16.F32` (`0x0EB30AC0`).

### 7.2 Internal `LegUop` Micro-Op Crack Contract (Zero RV32 Dependency)
Downstream clean-room cores (`legv7-max9`, `legv7-rt4`, `legv7-embedded3`) translate `A32`/`T16`/`T32` instructions into a dedicated fixed-width internal RISC micro-op (`leg_uop_t`) with **zero RV32 instructions or decoders**:
- Native 4-bit condition code (`cond`) + `NZCVQ` flag write mask
- Native barrel-shifter operand controls (`LSL`/`LSR`/`ASR`/`ROR`/`RRX` + carry-out)
- Hardware frontend cracker decomposing base-writeback loads/stores, `LDM`/`STM`/`PUSH`/`POP` block transfers, and `TBB`/`TBH` into atomic single-destination `leg_uop_t` primitives.
