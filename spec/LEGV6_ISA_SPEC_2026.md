# Leg RISC Open Source Project — `Leg v6` 指令集架构规范（`Leg2026-9`）

**简体中文** · [**English**](./LEGV6_ISA_SPEC_2026.en.md) · [**日本語**](./LEGV6_ISA_SPEC_2026.ja.md)

> **所属项目**：`Leg RISC Open Source Project`（[`Leg-RISC-Open-Source-Project-ISA`](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-ISA)）  
> **架构代际**：`Leg v6`（含微控制器配置 **`Legv6Embedded`** 与多核缓存一致配置 **`Legv6SMP`**）  
> **设计准则**：基于已验证的 **`Leg v7` 原生净室向下兼容超集底座（`leg_uop_t`）** 设计，100% 专利结清（`--epoch 2026`）  
> **机器可读指令库**：[`isa/legv6_isa_db.json`](../isa/legv6_isa_db.json)

---

## 1. 为什么按 `Leg v7` 向下兼容底座设计 `Leg v6`

在指令集演进史上，`v7`（`v7-M` / `v7-R` / `v7-A`）天然是 `v6`（`v6-M` / `v6K`）的**严格二进制向下兼容超集**，且 1994–2005 年间申请的所有 `v6` / `v6K` / `v6-M` 基础专利（包括 16-bit `T16`、`LDREX`/`STREX`/`CLREX`、二级页表 `VMSAv6`、`VFP` 标量浮点以及 32-bit `BL`/`MRS`/`MSR`/`DSB`/`DMB`/`ISB`）截至 **2026 年已 100% 法定期满失效**。

因此，`Leg v6` 采用**“同一套 `Leg v7` 净室微操作底座（`leg_uop_t`）+ 按目标面积/流水线形态裁剪或门控”**的工程路线：

```mermaid
flowchart LR
    GCC["标准 GNU 工具链<br/>-mcpu=cortex-m0 / cortex-m0plus<br/>-mcpu=mpcore -mfpu=vfp"] --> DEC["Leg v6 / v7 统一净室前端<br/>STRICT_V6M_ISA = 1 (严格 56 条 v6-M)<br/>STRICT_V6M_ISA = 0 (v7 向上兼容超集)"]
    DEC --> UOP["统一内部定长微操作<br/>leg_uop_t (无任何第三方架构遗产)"]
    UOP --> E0["Radix-Embedded0 (M0)<br/>3 级极简管线 · 2-bit LegVIC"]
    UOP --> E0P["Radix-Embedded0Plus (M0+)<br/>2 级零气泡管线 · VTOR · 1-Cycle IOPORT · 8 区 PMSAv6 MPU"]
    UOP --> M0["Radix-Max0 (MPCore 级)<br/>1–4 核 LegSCU 写侦听一致 SMP + LegDIC + MMU + VFP"]
    M0 -. "同插槽 v7 性能升级" .-> M0P["Radix-Max0Performance (A7 级)<br/>完整 Legv7Max + 受限双译 + 顺序部分双发"]
```

---

## 2. `Leg v6` 两大架构配置（Profiles）与参考核对照矩阵

| 架构维度 | `Legv6Embedded`（M0 形态） | `Legv6Embedded`（M0+ 形态） | `Legv6SMP`（`ARM11 MPCore` 形态） | 同系 `Leg v7` 性能升级版 |
| :--- | :---: | :---: | :---: | :---: |
| **官方参考 IP 核** | **`Radix-Embedded0`** | **`Radix-Embedded0Plus`** | **`Radix-Max0`** | **`Radix-Max0Performance`** |
| **汇编器 `--profile`** | `v6embedded` (`v6m`) | `v6embedded` (`v6m`) | `v6smp` (`max0` / `mpcore`) | `max` (`Legv7Max`) |
| **GCC 编译参数** | `-mcpu=cortex-m0 -mthumb` | `-mcpu=cortex-m0plus -mthumb` | `-mcpu=mpcore -mfpu=vfp -marm` | `-mcpu=cortex-a7 -mfpu=vfpv3-d16` |
| **`CPUID` / `MIDR`** | `0x4C06_C200` | `0x4C06_C601` | `0x4C0F_B024` | `0x4C0F_C075` |
| **指令集编码** | `T16` (50 条) + `T32` 系统子集 (6 条)；可选 `v7-M` 超集 | `T16` (50 条) + `T32` 系统子集 (6 条)；可选 `v7-M` 超集 | `A32` + `T16` + `v6K` 媒体/同步 + `VFP`（向上兼容 `T32`） | 完整 `Legv7Max` (`A32` + `T16`/`T32` + `SDIV`/`UDIV` + `VFPv3-D16`) |
| **流水线与发射宽度** | **3 级顺序单发射** (`IF -> ID -> EX`) | **2 级零气泡单发射** (`IF -> ID/EX`，1 拍跳转) | **顺序单发射 1–4 核 SMP** | **96-bit 取指 + 受限双译 + 顺序部分双发射** |
| **向量表重定位** | 固定 `0x0000_0000` | **可重定位 `SCB->VTOR` (`0xE000_ED08`)** | `SCTLR.V` + **`CP15 VBAR`** | `SCTLR.V` + **`CP15 VBAR`** |
| **单周期快速 I/O** | 标准 MMIO GPIO | **`0xD000_0000` 1 拍原子 `IOPORT` (`SET`/`CLR`/`XOR`)** | AXI / 共享总线外设 | AXI / 共享总线外设 |
| **存储保护 / MMU** | 平坦 4GB 物理地址 | **8 区 `PMSAv6` 硬件 MPU** (`0xE000_ED90`) | **二级 `VMSAv6/v7` MMU** (1MB 段 + 4KB 小页 + 8 项 TLB) | **二级 `VMSAv7` MMU** (`TTBR0`/`TTBR1` + `ASID` + `DACR`) |
| **多核一致性与中断** | 2-bit (`0xC0`) 32-IRQ `LegVIC` | 2-bit `LegVIC` + **双核 `LegFabric-MC` SoC** | **`PERIPHBASE` (`0x1F00_0000`) `LegSCU` 写侦听 + `LegDIC` `SGI`/`PPI`/`SPI`** | **`PERIPHBASE` `LegSCU` 写侦听 + `LegDIC` `SGI`/`PPI`/`SPI`** |

---

## 3. `Legv6Embedded`（`v6-M`）指令集精确定义与双模式门控

在严格模式（`STRICT_V6M_ISA = 1`）下，`Legv6Embedded` 精确开放经典 `v6-M` 的 **56 条指令**（其余 32-bit `T32`、`IT` 谓词块与 `CBZ`/`CBNZ` 均精确触发 `HardFault #3`）；在默认向上兼容模式（`STRICT_V6M_ISA = 0`）下则无缝兼容 `Legv7Embedded` 代码：

1. **16-bit `T16` 核心指令集（50 类助记符）**：
   - **移位与算术逻辑**：`LSLS`, `LSRS`, `ASRS`, `RORS`, `ADDS`, `SUBS`, `ADD` (高寄存器/SP), `SUB` (SP), `ADCS`, `SBCS`, `RSBS` (`NEGS`), `MULS`, `ANDS`, `EORS`, `ORRS`, `BICS`, `MVNS`, `MOV`, `MOVS`, `CMP`, `CMN`, `TST`；
   - **字节/半字扩展与反转**：`UXTB`, `SXTB`, `UXTH`, `SXTH`, `REV`, `REV16`, `REVSH`；
   - **访存与多寄存器栈操作**：`LDR`, `STR`, `LDRB`, `STRB`, `LDRH`, `STRH`, `LDRSB`, `LDRSH`（立即数偏移、寄存器偏移、SP 相对、PC 相对字面量）、`ADR`、`LDMIA`、`STMIA`、`PUSH` (`{R0-R7, LR}`)、`POP` (`{R0-R7, PC}`)；
   - **分支、异常与低功耗提示**：`B<cond>`, `B`, `BX`, `BLX` (寄存器), `SVC #imm8`, `CPSID i`, `CPSIE i`, `NOP`, `YIELD`, `WFE`, `WFI`, `SEV`, `BKPT`, `UDF`。
2. **32-bit `T32` 系统子集（仅 6 条）**：
   - 长调用：`BL <label>`（`11110_S_imm10 | 11_J1_1_J2_imm11`，±16 MB 范围）；
   - 特殊寄存器访问：`MRS Rd, <spec_reg>`、`MSR <spec_reg>, Rn`（支持 `APSR`、`IAPSR`、`EAPSR`、`XPSR`、`IPSR`、`EPSR`、`MSP`、`PSP`、`PRIMASK`、`CONTROL`）；
   - 内存与指令屏障：`DSB` (`0xF3BF_8F4F`)、`DMB` (`0xF3BF_8F5F`)、`ISB` (`0xF3BF_8F6F`)。

### 3.1 `Legv6Embedded` 系统控制空间（`0xE000_E000`）与 `M0+` 专属增强

| 地址 | 寄存器 | 适用核心 | 功能规范 |
| :--- | :--- | :---: | :--- |
| `0xE000_E010 .. 0xE000_E01C` | `SYST_CSR` / `RVR` / `CVR` / `CALIB` | `Embedded0` & `0Plus` | 24-bit 递减系统节拍定时器（异常号 `#15`） |
| `0xE000_E100 .. 0xE000_E41C` | `NVIC_ISER` / `ICER` / `ISPR` / `ICPR` / `IPR[0..7]` | `Embedded0` & `0Plus` | 32 路外部中断使能/挂起与 **高 2 位对齐（掩码 `0xC0`，4 级优先级 `0x00/0x40/0x80/0xC0`）** 仲裁器 |
| `0xE000_ED00` | `SCB_CPUID` | `Embedded0` & `0Plus` | `0x4C06_C200`（`Embedded0`）/ `0x4C06_C601`（`Embedded0Plus`） |
| `0xE000_ED04` | `SCB_ICSR` | `Embedded0` & `0Plus` | `PENDSVSET` (`bit 28`) / `PENDSVCLR` (`bit 27`) 触发与清除 `PendSV (#14)`（FreeRTOS 上下文切换核心） |
| `0xE000_ED08` | `SCB_VTOR` | **`Embedded0Plus`** | 可重定位向量表基址（`bits [31:7]`，支持重定位至片上 ROM 或共享 SRAM 任意 128B 对齐地址） |
| `0xE000_ED1C / 0xE000_ED20` | `SCB_SHPR2` / `SCB_SHPR3` | `Embedded0` & `0Plus` | 配置 `SVCall (#11)`、`PendSV (#14)` 与 `SysTick (#15)` 的高 2 位优先级（`0xC0` 掩码） |
| `0xE000_ED90 .. 0xE000_EDA0` | `MPU_TYPE` / `CTRL` / `RNR` / `RBAR` / `RASR` | **`Embedded0Plus`** | **8 区硬件 `PMSAv6` MPU**（`MPU_TYPE = 0x0000_0800`，支持 `PRIVDEFENA`、`XN`、`AP[2:0]` 与高编号 Region 优先覆盖） |
| `0xD000_0000 .. 0xD000_0024` | `IOPORT` (`GPIO_OUT/SET/CLR/XOR/OE/IN`) | **`Embedded0Plus`** | **专用零等待单周期快口总线**（绕过共享系统矩阵，单条 `STR` 1 拍完成引脚原子置位/清零/翻转） |

---

## 4. `Legv6SMP`（`Radix-Max0` / `ARM11 MPCore` 级）指令集与私有内存区规范

`Legv6SMP` 面向 1–4 核对称多处理（SMP）应用处理器设计，支持完整 32-bit `A32` 指令集、`T16` 压缩指令流（并向上兼容 `T32`）、`v6` 字节/半字扩展与反转指令（`UXTB`/`SXTB`/`UXTH`/`SXTH` 含 `ROR #0/8/16/24`、`REV`/`REV16`/`REVSH`）、多核独占访存同步指令（`LDREX`/`STREX`/`CLREX`、`WFE`/`WFI`/`SEV`）、7 特权态寄存器组、32 寄存器单精度硬件浮点（`VFP` `S0..S31`）以及二级硬件页表 `VMSAv6/v7` MMU（1MB 段与 4KB 小页 + 8-bit `ASID`）。

### 4.1 `CBAR / PERIPHBASE`（默认 `0x1F00_0000`）MPCore 私有内存区映射

软件通过标准 CP15 指令读取私有外设基址：`MRC p15, 4, Rd, c15, c0, 0`。

| 相对 `PERIPHBASE` 偏移 | 硬件子系统 | 关键寄存器与多核一致性行为 |
| :--- | :--- | :--- |
| `+0x0000 .. +0x00FC` | **`LegSCU`**（侦听控制单元） | `SCU_CTRL` (`+0x00`)、`SCU_CONFIG` (`+0x04`)、`SCU_CPU_PWR` (`+0x08` 从核唤醒)、`SCU_INV_ALL` (`+0x0C`)；**任一 SMP 核心发生写穿存储时单周期广播物理字地址，自动作废其余核心命中的 L1 D-Cache 行并同步更新 4 核全局 `LDREX`/`STREX` 预约表** |
| `+0x0100 .. +0x01FC` | **`LegDIC` CPU 接口**（按核分体） | `ICCICR` (`+0x00`)、`ICCPMR` (`+0x04`)、`ICCIAR` (`+0x0C` 返回 `{src_cpu[12:10], int_id[9:0]}`)、`ICCEOIR` (`+0x10`) |
| `+0x0200 .. +0x021C` | **64-bit 全局定时器** | `GTIMER_CNT_LO/HI`、`GTIMER_CTRL` |
| `+0x0600 .. +0x061C` | **每核私有定时器**（按核分体） | `PTIMER_LOAD/COUNT/CTRL/ISR`，计数归零触发本核专属 **`PPI #29`** 抢占节拍中断 |
| `+0x1000 .. +0x1FFC` | **`LegDIC` 分发器** | `ICDDCR` (`+0x000`)、按核分体 `ICDISER0` (`+0x100`)、共享 `ICDISER1` (`+0x104`)、**`ICDSGIR` (`+0xF00` 三维 `[target][source][sgi_id]` 无合并 `SGI 0..15` 核间中断矩阵)** |
