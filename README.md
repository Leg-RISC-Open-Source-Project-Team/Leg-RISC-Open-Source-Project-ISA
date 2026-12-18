<div align="center">

<img src="./assets/leg_risc_horizontal.svg" width="420" alt="Leg RISC Logo" />

# Leg RISC — 指令集规范与专利路线图

一套从零编写的开源指令集规范与零依赖汇编工具，兼容已过专利期的 ARMv6 / ARMv7。  
通过专利合规机制按年解锁扩展，已配套 10 款开源 SystemVerilog 处理器核与独立 SoC 验证平台。

**简体中文** · [English](./README.en.md) · [日本語](./README.ja.md) · [工作组首页](https://github.com/Leg-RISC-Open-Source-Project-Team) · [IP 核仓库](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP) · [SoC 仓库](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-SoC)

</div>

> 独立声明：本项目与 Arm Limited 无关；处理器统一命名为 Leg Radix，仅收录已过保护期的指令与机制。详见 [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md)。

---

## 指令集配置一览

| Profile | 兼容目标 | 核心特性 | 对应开源核 |
| :--- | :--- | :--- | :--- |
| **Legv6Embedded** | ARMv6-M (M0/M0+) | 56 条指令 + VTOR + MPU | Radix-Embedded0 / 0Plus |
| **Legv6Max** | ARMv6K (MPCore) | A32/T16 + SCU 一致性 + VFP | Radix-Max0 |
| **Legv7Embedded** | ARMv7-M (M3) | Thumb-2 + IT 块 + 硬件除法 | Radix-Embedded3 |
| **Legv7Realtime** | ARMv7-R (R4) | A32/T32 + 8 区 MPU + FIQ | Radix-RT4 |
| **Legv7Max** | ARMv7-A | A32/T32 + 二级 MMU + VFPv3 | Max0Plus / Max0P / Max9 / Max9P / Max9Ultra |

---

## 专利合规机制（2026–2036 路线图）

每条指令按专利申请日 + 20 年 + USPTO PTA 核实到期日，未到期特性由工具链 `--epoch` 硬拦截：

| 版本 | 年份窗口 | 解锁重点 |
| :--- | :--- | :--- |
| **`Leg v7.0` / `Leg v6`** | 2026（当前） | v6 全集、Thumb-2 + IT、VFPv3-D16、二级 MMU、透明异构 big.LITTLE（RV 风格软调度） |
| **Leg v7.1** | 2027–2028 | 非阻塞 L1 D$、M 级中断尾链、R 级双核锁步 |
| **Leg v7.2** | 2029–2030 | MOESI 缓存迁移、SIMD 交织访存、v7E-M DSP |
| **Leg v7.3** | 2031–2032 | 虚拟化 HVC/ERET、A 级除法、40-bit LPAE |
| **Leg v7.4** | 2033–2034 | 可选多簇硬件 ACE/CCI 互联、LPAE Walk-Cache |
| **Leg v7.5** | 2035–2036 | 单通 VFMA、F16 转换、两级嵌套虚拟化 MMU |

---

## 怎么逛仓库

- **看指令集规范**：[`spec/LEGV7_ISA_SPEC_2026.md`](./spec/LEGV7_ISA_SPEC_2026.md) 与 [`spec/LEGV6_ISA_SPEC_2026.md`](./spec/LEGV6_ISA_SPEC_2026.md)（支持中/英/日）。
- **查 47 项专利到期表**：[`docs/CORE_PATENT_EXPIRATION_TABLE.md`](./docs/CORE_PATENT_EXPIRATION_TABLE.md) 与 [`docs/ROADMAP_2026_2036.md`](./docs/ROADMAP_2026_2036.md)。
- **用零依赖工具链**：运行 `python tools/legv7_asm.py --help` 或 `python tools/legv7_patent_audit.py`。
- **拿硬件 RTL 核**：前往 [Leg-RISC-Open-Source-Project-IP](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP)。
