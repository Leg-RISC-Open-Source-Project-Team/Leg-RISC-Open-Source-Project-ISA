<div align="center">

<img src="./assets/leg-risc-logo.jpg" width="220" alt="Leg RISC Open Source Project Logo" />

# Leg RISC Open Source Project — ISA & Toolchain

### 开源的净室 ARMv7 指令集兼容实现
*Open-Source, Clean-Room, ARMv7-Compatible ISA & Architecture Project*

**简体中文** · [**English**](./README.en.md) · [**日本語**](./README.ja.md)

[![Release](https://img.shields.io/badge/Release-Leg2026--8-7C3AED)](./CHANGELOG.md)
[![Subproject](https://img.shields.io/badge/ISA-Leg_v7-16A34A)](./spec/LEGV7_ISA_SPEC_2026.md) · [**Leg v6 Compat Spec**](./spec/LEGV6_COMPATIBILITY_SPEC.md)
[![Patent Baseline](https://img.shields.io/badge/Patent_Epoch-2026--12--16-D97706)](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
[![Python](https://img.shields.io/badge/Toolchain-Python_3.9+_Zero--Dep-2563EB)](./tools)
[![License](https://img.shields.io/badge/License-Apache--2.0_%2F_CC--BY--4.0-0284C7)](./LICENSE)

[**ISA 规范**](./spec/LEGV7_ISA_SPEC_2026.md) · [**十年路线图 (2026–2036)**](./docs/ROADMAP_2026_2036.md) · [**核心专利到期总表 (47 项)**](./docs/CORE_PATENT_EXPIRATION_TABLE.md) · [**CSV 专利库**](./patents/core_patents_2026_2036.csv) · [**提交记录**](./CHANGELOG.md)

</div>

---

## 这是什么

ARMv7 时代的大量基础指令集与微架构专利已经陆续到期。

**Leg RISC Open Source Project** 是一套**开源、净室（Clean-Room）设计、二进制兼容 ARMv7（`arm-none-eabi-gcc` 可直接编译运行）**的指令集与处理器体系。规则很简单：

1. **算清到期日**：逐条核对专利申请日 + 20 年 + USPTO 审查延误补偿天数（PTA）；
2. **只用已过期部分**：已失效的直接写进基线规范与硬件；未到期的由汇编器和译码器双重拦截；
3. **按年“捡垃圾”升级**：2026 到 2036 年间，每年专利一到期就解锁对应扩展。

> **独立性声明**：本项目与 Arm Limited 无任何关联，不使用受保护的第三方商标命名项目模块。详见 [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md)。

---

## 仓库全景

```mermaid
flowchart TD
    ROOT["Leg RISC Open Source Project"] --> V7["下属架构：Leg v7"]
    V7 --> SPEC["spec/ & isa/<br/>净室兼容 ISA 规范 + JSON 指令库"]
    V7 --> PAT["docs/ & patents/<br/>47 项专利到期表 + 2026–2036 路线图"]
    V7 --> TOOL["tools/ & tests/<br/>零依赖汇编 / 反汇编 / 纪元门控审计 CLI"]
    V7 -. "下游参考核（实板验收完成后并入开源）" .-> CORES["Radix-Embedded3 (v7-M) · Radix-RT4 (v7-R) · Radix-Max9 (v7-A)"]
```

| 目录 | 内容 | 当前状态 |
| :--- | :--- | :---: |
| [`spec/`](./spec) · [`isa/`](./isa) | `Leg v7` 指令编码规范、三大 Profile 矩阵、JSON Schema 指令库 | **已开源** |
| [`docs/`](./docs) · [`patents/`](./patents) | 2026–2036 十年“架构捡垃圾”路线图、47 项核实专利过期表（MD / CSV / JSON） | **已开源** |
| [`tools/`](./tools) · [`tests/`](./tests) | 汇编器 / 反汇编器 `legv7_asm.py`、专利门控审计器 `legv7_patent_audit.py`、单元测试 | **已开源** |
| [**独立 IP 核专仓**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP) | 原生净室处理器核 `Radix-Embedded3` / `Radix-RT4` / `Radix-Max9`（独立仓库维护） | **FPGA 实板与 OS 验收中** |

---

## Leg v7 三大指令集配置（Profiles）

| 维度 | `Legv7Embedded` | `Legv7Realtime` | `Legv7Max` |
| :--- | :---: | :---: | :---: |
| **兼容目标** | ARMv7-M | ARMv7-R | ARMv7-A |
| **指令编码** | 纯 `T16` + `T32` | `A32` + `T16` + `T32` | `A32` + `T16` + `T32` |
| **`IT` 条件执行块** | 支持（2024-12 已过期） | 支持 | 支持 |
| **硬件整数除法 (`SDIV`/`UDIV`)** | 支持 | 支持 | 2032 解锁 |
| **存储保护 / 虚拟内存** | — | 8 区 `PMSAv7` MPU | 二级页表 `VMSAv7` MMU |
| **单精度浮点 (`VFPv3-D16`)** | — | — | 支持（32 × 32-bit `S0–S31`） |
| **中断与特权模型** | `Thread`/`Handler` + 双栈 `MSP`/`PSP` + 硬件压栈 | 7 特权态 + 独立 `FIQ` 快中断寄存器组 | 8 特权态（含初代 `SMC` 安全监控态） |
| **汇编器参数** | `--profile embedded` | `--profile realtime` | `--profile max` |
| **参考核定位** | `Radix-Embedded3`（3 级哈佛，峰值 1.0 IPC） | `Radix-RT4`（顺序双发射，峰值 2.0 IPC） | `Radix-Max9`（乱序双发射，峰值 2.0 IPC） |

> 完整指令分组对照见 [`spec/PROFILES_MATRIX.md`](./spec/PROFILES_MATRIX.md)。

---

## 2026–2036 十年“架构捡垃圾”路线图

```mermaid
flowchart LR
    W0["Leg v7.0<br/>2026.12 (当前)"] --> W1["Leg v7.1<br/>2027–2028"] --> W2["Leg v7.2<br/>2029–2030"] --> W3["Leg v7.3<br/>2031–2032"] --> W4["Leg v7.4<br/>2033–2034"] --> W5["Leg v7.5<br/>2035–2036"]
```

| 版本 | 年份窗口 | `--epoch` | 当波新到期后合入的能力 | 典型到期专利 |
| :---: | :---: | :---: | :--- | :--- |
| **`Leg v7.0`** | **2026.12** | `2026` | **当前基线**：Thumb-2 + `IT` 块、`VFPv3-D16`、`VMSAv7` 二级页表、初代 `SMC`、`DMB`/`DSB`/`ISB` | `US7178011B2` · `US6282634B1` |
| `Leg v7.1` | 2027–2028 | `2028` | 非阻塞多未命中 L1 数据缓存、M 级 6 周期中断尾链、R 级同构双核锁步 | `US7856532B2` (`2027-12-05`) |
| `Leg v7.2` | 2029–2030 | `2030` | I-Cache 行填充预译码、SMP 嗅探、`VLD2..4` SIMD 交织访存、`v7E-M` 打包 DSP（`SMLAD`） | `US7917735B2` · `US9557994B2` |
| `Leg v7.3` | 2031–2032 | `2031` / `2032` | `VTBL`/`VZIP` 128-bit SIMD 重排、`HVC`/`ERET` 虚拟化指令、A 级硬件除法、初代 40-bit `LPAE` | `US8255446B2` · `US8418175B2` |
| `Leg v7.4` | 2033–2034 | `2034` | 大小核异构一致性互联、`LPAE` 融合页表遍历缓存（Walk-Cache） | `US9304923B2` · `US9684601B2` |
| `Leg v7.5` | 2035–2036 | `2035` / `2036` | 单通融合乘加 `VFMA.F32`、半精度 `F16` 转换、Stage-1 + Stage-2 硬件嵌套虚拟化 MMU | `US9696964B2` · `US9996474B2` |

> 各波次微架构替代方案与完整演进规划见 [`docs/ROADMAP_2026_2036.md`](./docs/ROADMAP_2026_2036.md)。

---

## 核心专利到期审计（共 47 项，含 USPTO PTA）

```mermaid
pie showData
    title 47 项核实专利状态分布（基准日 2026-12-16）
    "已过期 · 已纳入 v7.0 基线" : 10
    "2027–2036 按期排队解锁" : 26
    "2037+ 远期有效红线（不触碰）" : 11
```

| 状态 | 专利号 | 技术点 | 申请日 + PTA 补偿 | 法定期满日 | 当前策略 |
| :---: | :--- | :--- | :---: | :---: | :--- |
| 已失效 | `US5568646A` | 16-bit `T16` 压缩指令映射 | `1994-09-19` (`0d`) | `2014-09-19` | 全系基线启用 |
| 已失效 | `US6282634B1` | `VFPv3` 标量/向量别名寄存器堆 | `1998-05-27` (`0d`) | `2018-05-27` | `Legv7Max` 基线启用 |
| 已失效 | `US7949866B2` | 初代安全监控模式（`SMC` / `MON`） | `2009-03-20` (母案 `81d`) | `2024-02-28` | `Legv7Max` 基线启用 |
| **已失效** | **`US7178011B2`** | **`T32` `IT` 4 指令条件谓词块** | `2004-01-29` (`+318d`) | **`2024-12-12`** | **全系基线启用** |
| 待解锁 | **`US7856532B2`** | 非阻塞 L1 缓存缺失分配逻辑 | `2006-11-03` (**`+397d PTA`**) | **`2027-12-05`** | 因 PTA 未到期！基线改用直映写通 |
| 待解锁 | `US7917735B2` | I-Cache 变长指令边界预译码 | `2008-01-23` (`+462d`) | `2029-04-29` | 基线改用纯组合半字对齐 |
| 待解锁 | `US9557994B2` | N 路 SIMD 交织访存（`VLD2..4`） | `2009-10-14` (`+206d`) | `2030-05-08` | 硬拦截，`--epoch 2030` 解锁 |
| 待解锁 | `US8255446B2` | SIMD 查表重排与算术融合（`VTBL`） | `2007-11-29` (`+1307d`) | `2031-06-28` | 硬拦截，`--epoch 2031` 解锁 |
| 待解锁 | `US8418175B2` | 虚拟化管理调用与防火墙（`HVC`） | `2009-02-12` (`+1077d`) | `2032-01-25` | 硬拦截，`--epoch 2032` 解锁 |
| 待解锁 | `US9696964B2` | 单通融合浮点乘加（`VFMA.F32`） | `2014-12-11` (`+259d`) | `2035-08-27` | 基线用分离式 `VMLA`，`2035` 解锁 |
| 待解锁 | `US9996474B2` | Stage-1 + Stage-2 双阶段嵌套 MMU | `2016-03-22` (`+44d`) | `2036-05-05` | `--epoch 2036` 十年收官解锁 |
| 禁区 | `US10528355B2` | 重命名阶段零周期消除 `MOV` | `2015-12-24` (`+394d`) | `2037-01-21` | 永久规避（`MOV` 正常走 ALU） |
| 禁区 | `US10909006B2` | 异构解耦小核 Checker 错误检测 | `2017-10-20` (`+109d`) | `2038-02-06` | 永久规避（仅用同构双核锁步） |

- 完整 47 项分类表：[`docs/CORE_PATENT_EXPIRATION_TABLE.md`](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
- 机器可读审计库：[`patents/core_patents_2026_2036.csv`](./patents/core_patents_2026_2036.csv) · [`patents/core_patents_2026_2036.json`](./patents/core_patents_2026_2036.json)

---

## 30 秒上手（Python 3.9+，零第三方依赖）

```bash
# 1. 运行全套编码、反汇编与专利纪元门控测试
python -m unittest discover -s tests -v

# 2. 按 2026 专利基线汇编（若误用未到期指令如 VFMA/VLD3/HVC 会直接报错并指出专利号与解锁年份）
python tools/legv7_asm.py --profile embedded --epoch 2026 demo.s -o demo.hex

# 3. 反汇编机器码
python tools/legv7_asm.py -d --mode thumb demo.hex

# 4. 查看指定年份（2026..2036）可合法使用的专利与指令集清单
python tools/legv7_patent_audit.py --epoch 2026 --verify-db
python tools/legv7_patent_audit.py --epoch 2031
```

---

## `Leg20xx-x` 提交与版本记录

本仓库所有正式提交与版本标签统一采用 **`Leg<年份>-<当年序号>`** 命名：

| 版本 / 提交标识 | 日期 | 说明 |
| :---: | :---: | :--- |
| **`Leg2026-5`** | 2026-12-17 | 新增中 / 英 / 日三语文档体系（`README.md` · `README.en.md` · `README.ja.md`） |
| **`Leg2026-4`** | 2026-12-17 | 仓库定名为 `Leg-RISC-Open-Source-Project-ISA`，与新建独立处理器 IP 核仓库 `Leg-RISC-Open-Source-Project-IP` 及组织首页联动 |
| **`Leg2026-3`** | 2026-12-16 | 仓库正式迁入 `Leg-RISC-Open-Source-Project-Team` 组织名下，加入项目官方芯片级 LOGO |
| **`Leg2026-2`** | 2026-12-16 | 合并为单一 `Leg RISC Open Source Project` 官方仓库；重写纯 UTF-8 图表化 README 并整理提交链 |
| **`Leg2026-1`** | 2026-12-16 | `Leg v7.0` 首发基线：净室兼容 ISA 规范、2026–2036 路线图、47 项专利审计库与门控工具链 |
| `Leg2027-1` … `Leg2036-x` | 2027–2036 | 随对应年份核心专利法定期满日推进的年度架构演进提交 |

详细变更见 [`CHANGELOG.md`](./CHANGELOG.md)，贡献新到期指令的专利核验流程见 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。

## 开源许可

- 软件工具、脚本与 JSON Schema：**Apache License 2.0**
- 架构规范文档与专利审计表：**CC-BY-4.0**（详见 [`LICENSE`](./LICENSE)）
