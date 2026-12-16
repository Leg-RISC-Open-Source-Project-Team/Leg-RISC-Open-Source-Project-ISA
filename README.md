<div align="center">

<img src="./assets/leg-risc-logo.jpg" width="220" alt="Leg RISC Open Source Project Logo" />

# Leg RISC Open Source Project — ISA & Toolchain

### 开源的净室 `Leg v7` 与向下兼容 `Leg v6` 指令集架构实现
*Open-Source, Clean-Room `Leg v7` & Backward-Compatible `Leg v6` ISA Specifications, Patent Roadmap & Toolchain*

**简体中文** · [**English**](./README.en.md) · [**日本語**](./README.ja.md)

[![Release](https://img.shields.io/badge/Release-Leg2026--9-7C3AED)](./CHANGELOG.md)
[![Leg v7 ISA](https://img.shields.io/badge/ISA-Leg_v7_(Embedded_%7C_Realtime_%7C_Max)-16A34A)](./spec/LEGV7_ISA_SPEC_2026.md)
[![Leg v6 ISA](https://img.shields.io/badge/ISA-Leg_v6_(v6Embedded_%7C_v6SMP)-0D9488)](./spec/LEGV6_ISA_SPEC_2026.md)
[![Patent Baseline](https://img.shields.io/badge/Patent_Epoch-2026--12--17-D97706)](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
[![Python](https://img.shields.io/badge/Toolchain-Python_3.9+_Zero--Dep-2563EB)](./tools)
[![License](https://img.shields.io/badge/License-Apache--2.0_%2F_CC--BY--4.0-0284C7)](./LICENSE)

[**`Leg v7` 规范**](./spec/LEGV7_ISA_SPEC_2026.md) · [**`Leg v6` 规范 (中/EN/JA)**](./spec/LEGV6_ISA_SPEC_2026.md) · [**全系 Profile 矩阵**](./spec/PROFILES_MATRIX.md) · [**十年路线图 (2026–2036)**](./docs/ROADMAP_2026_2036.md) · [**核心专利到期总表 (47 项)**](./docs/CORE_PATENT_EXPIRATION_TABLE.md) · [**独立处理器 IP 核专仓**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP)

</div>

---

## 这是什么

ARMv6 与 ARMv7 时代的大量基础指令集与微架构专利已经陆续法定期满失效。

**Leg RISC Open Source Project** 是一套**开源、净室（Clean-Room）设计、二进制兼容标准 `arm-none-eabi-gcc` 工具链**的双代指令集与处理器体系（包含 **`Leg v7`** 主线架构以及按 `Leg v7` 向下兼容超集底座设计的 **`Leg v6`** 架构）。规则很简单：

1. **算清到期日**：逐条核对专利最早申请日 + 20 年 + USPTO 审查延误补偿天数（PTA）；
2. **只用已过期部分**：已失效的直接写进 `Leg v6` / `Leg v7` 基线规范与硬件；未到期的由汇编器和硬件译码器双重硬拦截；
3. **按年“捡垃圾”升级**：2026 到 2036 年间，每年专利一到期就通过 `--epoch` 解锁对应扩展。

> **独立性声明**：本项目与 Arm Limited 无任何关联，不使用受保护的第三方商标命名项目模块（处理器家族统一命名为 **`Leg Radix`**）。详见 [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md)。

---

## 仓库全景（`Leg v7` + 向下兼容 `Leg v6` 双代体系）

```mermaid
flowchart TD
    ROOT["Leg RISC Open Source Project (ISA 专仓)"]
    ROOT --> V7["主线架构：Leg v7<br/>spec/LEGV7_ISA_SPEC_2026.md · isa/legv7_isa_db.json"]
    ROOT --> V6["向下兼容架构：Leg v6 (按 Leg v7 超集底座设计)<br/>spec/LEGV6_ISA_SPEC_2026.{md,en.md,ja.md} · isa/legv6_isa_db.json"]
    ROOT --> PAT["docs/ & patents/<br/>47 项专利到期总表 + 2026–2036 捡垃圾路线图"]
    ROOT --> TOOL["tools/ & tests/<br/>零依赖汇编 / 反汇编 / 专利纪元门控 CLI"]
    V7 -. "下游开源 IP 核" .-> IP7["Radix-Embedded3 (v7-M) · Radix-RT4 (v7-R)<br/>Radix-Max0Performance (A7 级部分双发) · Radix-Max9 (A9 级乱序双发)"]
    V6 -. "下游开源 IP 核" .-> IP6["Radix-Embedded0 (M0) · Radix-Embedded0Plus (M0+ 双核)<br/>Radix-Max0 (MPCore 级 1–4 核一致 SMP)"]
```

| 目录 / 文档 | 内容 | 当前状态 |
| :--- | :--- | :---: |
| [`spec/LEGV7_ISA_SPEC_2026.md`](./spec/LEGV7_ISA_SPEC_2026.md) · [`isa/legv7_isa_db.json`](./isa/legv7_isa_db.json) | **`Leg v7` 指令编码规范**（`Legv7Embedded` / `Legv7Realtime` / `Legv7Max`）与 JSON 指令库 | **已开源** |
| [`spec/LEGV6_ISA_SPEC_2026.md`](./spec/LEGV6_ISA_SPEC_2026.md) · [`isa/legv6_isa_db.json`](./isa/legv6_isa_db.json) | **`Leg v6` 中/英/日三语指令集规范**（`Legv6Embedded` 56 条 `v6-M` & `Legv6SMP` 多核一致性规范） | **已开源** |
| [`docs/`](./docs) · [`patents/`](./patents) | 2026–2036 十年“架构捡垃圾”路线图、47 项核实专利过期表（MD / CSV / JSON） | **已开源** |
| [`tools/`](./tools) · [`tests/`](./tests) | 汇编器 / 反汇编器 `legv7_asm.py`（支持 `v7` 与 `v6` 全 Profile）、专利审计器 `legv7_patent_audit.py` | **已开源** |
| [**`Leg-RISC-Open-Source-Project-IP`**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP) | 独立硬件 IP 核专仓：`LegFabric-MC`、`Radix-Embedded0`、`Radix-Embedded0Plus`、`Radix-Embedded3`、`Radix-RT4`、`Radix-Max0`、`Radix-Max0Performance`、`Radix-Max9` | **已开源 & 实板签核** |

---

## 一、`Leg v7` 三大指令集配置（Profiles）

| 维度 | `Legv7Embedded` | `Legv7Realtime` | `Legv7Max` |
| :--- | :---: | :---: | :---: |
| **二进制兼容目标** | ARMv7-M (`-mcpu=cortex-m3`) | ARMv7-R (`-mcpu=cortex-r4`) | ARMv7-A (`-mcpu=cortex-a7` / `cortex-a9`) |
| **指令编码** | 纯 `T16` + `T32` | `A32` + `T16` + `T32` | `A32` + `T16` + `T32` |
| **`IT` 条件执行块** | 支持（`US7178011B2` 2024-12 已过期） | 支持 | 支持 |
| **硬件整数除法 (`SDIV`/`UDIV`)** | 支持 | 支持 | 可配置 / 2032 全量解锁 |
| **存储保护 / 虚拟内存** | — | 8 区 `PMSAv7` MPU + `ITCM`/`DTCM` | 二级页表 `VMSAv7` MMU (`TTBR0/1` + `ASID`) |
| **单精度浮点 (`VFPv3-D16`)** | — | — | 支持（32 × 32-bit `S0–S31`） |
| **中断与特权模型** | `Thread`/`Handler` + 双栈 `MSP`/`PSP` + 硬件压栈 | 7 特权态 + 独立 `FIQ` 快中断寄存器组 | 8 特权态（含初代 `SMC` 安全监控态） |
| **汇编器参数** | `--profile embedded` | `--profile realtime` | `--profile max` |
| **下游开源参考核** | **`Radix-Embedded3`**（单核 & 2–4 核 `LegFabric-MC`） | **`Radix-RT4`**（顺序双发射，峰值 `2.0 IPC`） | **`Radix-Max0Performance`**（A7 级受限双译+部分双发）<br/>**`Radix-Max9`**（A9 级乱序双发，峰值 `2.0 IPC`） |

---

## 二、`Leg v6` 向下兼容指令集配置（按 `Leg v7` 超集底座设计）

由于 `Leg v7` 天然向下兼容 `v6` / `v6K` / `v6-M`，且 1994–2005 年间所有 `v6` 基础专利均已期满，`Leg v6` 直接共享 `Leg v7` 净室微操作底座构建，既支持**严格 `v6-M` 56 条指令门控（`STRICT_V6M_ISA=1`）**，又默认具备 **`Leg v7` 向上兼容能力（`STRICT_V6M_ISA=0`）**：

| 维度 | `Legv6Embedded`（M0 形态） | `Legv6Embedded`（M0+ 形态） | `Legv6SMP`（`ARM11 MPCore` 形态） |
| :--- | :---: | :---: | :---: |
| **二进制兼容目标** | ARMv6-M (`-mcpu=cortex-m0`) | ARMv6-M (`-mcpu=cortex-m0plus`) | ARMv6K SMP (`-mcpu=mpcore -mfpu=vfp`) |
| **指令集范围** | 50 条 `T16` + 6 条 `T32` (`BL`/`MRS`/`MSR`/`DSB`/`DMB`/`ISB`) | 50 条 `T16` + 6 条 `T32` + 可重定位 `VTOR` | `A32` + `T16` + `UXT*`/`SXT*`/`REV*` + `LDREX`/`STREX` + `VFP` |
| **微架构管线与系统特性** | 3 级极简管线 + 高 2 位 (`0xC0`) 32-IRQ `LegVIC` | **2 级零气泡管线** + `SCB->VTOR` + **`0xD000_0000` 1 拍 `IOPORT`** + **8 区 `PMSAv6` MPU** + 双核 `LegFabric-MC` | **`PERIPHBASE` (`0x1F00_0000`) 私有内存区**：`LegSCU` L1 D$ 跨核写侦听 + `LegDIC` `SGI`/`PPI #29` + 二级 MMU + 硬件 VFP |
| **汇编器参数** | `--profile v6embedded` (`v6m`) | `--profile v6embedded` (`v6m`) | `--profile max0` (`v6smp` / `mpcore`) |
| **下游开源参考核** | **`Radix-Embedded0`** (`CPUID=0x4C06C200`) | **`Radix-Embedded0Plus`** (`CPUID=0x4C06C601`) | **`Radix-Max0`** (`MIDR=0x4C0FB024`，1–4 核一致 SMP) |

> 完整 `Leg v6` 指令表、系统寄存器映射与专利核验见：**[`spec/LEGV6_ISA_SPEC_2026.md`](./spec/LEGV6_ISA_SPEC_2026.md)**（[**English**](./spec/LEGV6_ISA_SPEC_2026.en.md) · [**日本語**](./spec/LEGV6_ISA_SPEC_2026.ja.md)）与 [`isa/legv6_isa_db.json`](./isa/legv6_isa_db.json)。

---

## 三、2026–2036 十年“架构捡垃圾”路线图

```mermaid
flowchart LR
    W0["Leg v7.0 & v6<br/>2026.12 (当前)"] --> W1["Leg v7.1<br/>2027–2028"] --> W2["Leg v7.2<br/>2029–2030"] --> W3["Leg v7.3<br/>2031–2032"] --> W4["Leg v7.4<br/>2033–2034"] --> W5["Leg v7.5<br/>2035–2036"]
```

| 版本 | 年份窗口 | `--epoch` | 当波新到期后合入的能力 | 典型到期专利 |
| :---: | :---: | :---: | :--- | :--- |
| **`Leg v7.0` + `Leg v6`** | **2026.12** | `2026` | **当前基线**：`Leg v6` 全集 (`v6-M` / `v6K` SMP)、Thumb-2 + `IT` 块、`VFPv3-D16`、`VMSAv7` 二级页表、初代 `SMC`、`DMB`/`DSB`/`ISB` | `US5568646A` · `US7178011B2` · `US6282634B1` |
| `Leg v7.1` | 2027–2028 | `2028` | 非阻塞多未命中 L1 数据缓存、M 级 6 周期中断尾链、R 级同构双核锁步 | `US7856532B2` (`2027-12-05`) |
| `Leg v7.2` | 2029–2030 | `2030` | I-Cache 行填充预译码、MOESI 多核缓存迁移、`VLD2..4` SIMD 交织访存、`v7E-M` 打包 DSP（`SMLAD`） | `US7917735B2` · `US9557994B2` |
| `Leg v7.3` | 2031–2032 | `2031` / `2032` | `VTBL`/`VZIP` 128-bit SIMD 重排、`HVC`/`ERET` 虚拟化指令、A 级硬件除法、初代 40-bit `LPAE` | `US8255446B2` · `US8418175B2` |
| `Leg v7.4` | 2033–2034 | `2034` | 大小核异构一致性互联、`LPAE` 融合页表遍历缓存（Walk-Cache） | `US9304923B2` · `US9684601B2` |
| `Leg v7.5` | 2035–2036 | `2035` / `2036` | 单通融合乘加 `VFMA.F32`、半精度 `F16` 转换、Stage-1 + Stage-2 硬件嵌套虚拟化 MMU | `US9696964B2` · `US9996474B2` |

---

## 四、核心专利到期审计（共 47 项，含 USPTO PTA）

```mermaid
pie showData
    title 47 项核实专利状态分布（基准日 2026-12-17）
    "已过期 · 已纳入 v6/v7.0 基线" : 10
    "2027–2036 按期排队解锁" : 26
    "2037+ 远期有效红线（不触碰）" : 11
```

- 完整 47 项分类表：[`docs/CORE_PATENT_EXPIRATION_TABLE.md`](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
- 机器可读审计库：[`patents/core_patents_2026_2036.csv`](./patents/core_patents_2026_2036.csv) · [`patents/core_patents_2026_2036.json`](./patents/core_patents_2026_2036.json)

---

## 五、30 秒上手（Python 3.9+，零第三方依赖）

```bash
# 1. 运行全套 Leg v7 + Leg v6 编码、反汇编、指令库与专利纪元门控测试
python -m unittest discover -s tests -v

# 2. 按 Leg v6 (M0/M0+ 或 Radix-Max0) 或 Leg v7 配置汇编并强制执行 2026 专利门控
python tools/legv7_asm.py --profile v6embedded --epoch 2026 m0_demo.s -o m0_demo.hex
python tools/legv7_asm.py --profile max0       --epoch 2026 max0_smp.s -o max0_smp.hex
python tools/legv7_asm.py --profile max        --epoch 2026 max0perf_a7.s -o max0perf_a7.hex

# 3. 反汇编机器码
python tools/legv7_asm.py -d --profile v6embedded m0_demo.hex

# 4. 审计指定年份（2026..2036）可合法使用的专利与指令集清单
python tools/legv7_patent_audit.py --epoch 2026 --verify-db
```

---

## `Leg20xx-x` 提交与版本记录

| 版本 / 提交标识 | 日期 | 说明 |
| :---: | :---: | :--- |
| **`Leg2026-9`** | 2026-12-17 | **全面发布 `Leg v6` 中/英/日三语指令集架构规范（`spec/LEGV6_ISA_SPEC_2026.{md,en.md,ja.md}`）与机器可读指令库 `isa/legv6_isa_db.json`；重构中英日三语 `README` 完整纳入 `Leg v6`（`Radix-Embedded0` / `Radix-Embedded0Plus` / `Radix-Max0`）与 `Legv7Max` A7 级部分双发核 `Radix-Max0Performance`，汇编器新增 `--profile max0` 别名** |
| **`Leg2026-8`** | 2026-12-17 | 新增 `Leg v6` 向下兼容对照说明（`LEGV6_COMPATIBILITY_SPEC.md`）与 `--profile v6embedded` / `--profile v6smp` 工具链支持 |
| **`Leg2026-7`** | 2026-12-17 | 实时架构配置统一采用全称 **`Legv7Realtime`**（`--profile realtime`） |
| **`Leg2026-6`** | 2026-12-17 | 同步处理器微架构家族统一命名 **`Leg Radix`**（`Radix-Embedded3` / `Radix-RT4` / `Radix-Max9`） |
| **`Leg2026-5`** | 2026-12-17 | 新增中 / 英 / 日三语主页文档体系（`README.md` · `README.en.md` · `README.ja.md`） |
| **`Leg2026-4`** | 2026-12-17 | 仓库定名为 `Leg-RISC-Open-Source-Project-ISA`，与独立处理器 IP 核专仓 `Leg-RISC-Open-Source-Project-IP` 联动 |
| **`Leg2026-3`** | 2026-12-16 | 迁入 `Leg-RISC-Open-Source-Project-Team` 组织名下并加入项目官方芯片级 LOGO |
| **`Leg2026-2`** | 2026-12-16 | 合并顶层与 `Leg v7` 规范仓库，重写纯 UTF-8 图表化主页 |
| **`Leg2026-1`** | 2026-12-16 | `Leg v7.0` 首发基线：净室兼容 ISA 规范、2026–2036 路线图、47 项专利审计库与门控工具链 |

## 开源许可

- 软件工具、脚本与 JSON Schema：**Apache License 2.0**
- 架构规范文档与专利审计表：**CC-BY-4.0**（详见 [`LICENSE`](./LICENSE)）
