# Changelog — Leg RISC Open Source Project

本仓库所有提交与版本标签统一遵循 **`Leg<YYYY>-<N>`** 规范（`<YYYY>` 为年份，`<N>` 为当年第 `N` 次提交）。

---

## [`Leg2026-9`] — 2026-12-17

- **正式补齐 `Leg v6` 中/英/日三语指令集架构规范、JSON 指令库与双代三语主页**：
  - 新增 [`spec/LEGV6_ISA_SPEC_2026.md`](./spec/LEGV6_ISA_SPEC_2026.md)、[`spec/LEGV6_ISA_SPEC_2026.en.md`](./spec/LEGV6_ISA_SPEC_2026.en.md)、[`spec/LEGV6_ISA_SPEC_2026.ja.md`](./spec/LEGV6_ISA_SPEC_2026.ja.md) 及机器可读数据库 [`isa/legv6_isa_db.json`](./isa/legv6_isa_db.json)，完整定义 `Legv6Embedded`（56 条严格 `v6-M` 指令集 + `v7` 向上兼容超集、`SCB->VTOR`、1 拍 `IOPORT`、8 区 `PMSAv6` MPU）与 `Legv6SMP`（`Radix-Max0` `PERIPHBASE` `LegSCU` + `LegDIC` 多核一致性规范）；
  - 重构 [`README.md`](./README.md)、[`README.en.md`](./README.en.md)、[`README.ja.md`](./README.ja.md) 与 [`spec/PROFILES_MATRIX.md`](./spec/PROFILES_MATRIX.md)，在首页直观呈现 `Leg v7` + `Leg v6` 双代拓扑、`Radix-Max0` 与 `Legv7Max` A7 级部分双发核 `Radix-Max0Performance` 对照及完整 `Leg2026-1..9` 记录；
  - `tools/legv7_asm.py` 新增 `--profile max0` (`v6max`) 别名并扩充单元测试至 `11/11` 通过。

---

## [`Leg2026-8`] — 2026-12-17

- **新增向下兼容 `Leg v6` 架构配置规范（`Legv6Embedded` 与 `Legv6SMP`）及工具链支持**：
  - 发布 [`spec/LEGV6_COMPATIBILITY_SPEC.md`](./spec/LEGV6_COMPATIBILITY_SPEC.md) 并扩充 [`spec/PROFILES_MATRIX.md`](./spec/PROFILES_MATRIX.md)，定义基于 `Leg v7` 向下兼容微操作底座构建的 `Legv6Embedded`（对应 `Radix-Embedded0` M0 与 `Radix-Embedded0Plus` M0+）和 `Legv6SMP`（对应 `Radix-Max0` 1–4 核硬件缓存一致 SMP 集群，`PERIPHBASE = 0x1F00_0000` 私有内存区 `LegSCU` + `LegDIC`）；
  - 汇编器与反汇编器 `tools/legv7_asm.py` 新增 `--profile v6embedded` (`v6m`) 与 `--profile v6smp` (`mpcore`) 支持，自动化单元测试扩充至 `10/10` 全部通过。

---

## [`Leg2026-7`] — 2026-12-17

- **实时架构配置正式定名为全称 `Legv7Realtime`**（与 `Legv7Max`、`Legv7Embedded` 保持全称对齐）：
  - 全面更新规范文档、47 项专利期满数据库（JSON/CSV）、指令集 Schema 与数据库中的 Profile 标识为 **`Legv7Realtime`**；
  - 汇编器 `legv7_asm.py` 与专利审计器 `legv7_patent_audit.py` 新增标准参数 `--profile realtime`（同时向下兼容 `--profile rt` 别名）。

---

## [`Leg2026-6`] — 2026-12-17

- 同步全工作组处理器微架构家族品牌命名 **`Leg Radix`**：将三大 Profile 下游参考核心标识全面更新为 **`Radix-Max9`**（`Legv7Max`）、**`Radix-RT4`**（`Legv7Realtime`）与 **`Radix-Embedded3`**（`Legv7Embedded`）。

---

## [`Leg2026-5`] — 2026-12-17

- 新增中文（[`README.md`](./README.md)）、英文（[`README.en.md`](./README.en.md)）与日文（[`README.ja.md`](./README.ja.md)）三语主页文档支持。

---

## [`Leg2026-4`] — 2026-12-17

- 仓库更名为 [**`Leg-RISC-Open-Source-Project-ISA`**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-ISA)（专注维护净室兼容指令集规范、十年专利路线图、专利数据库与工具链），并与独立处理器 IP 核专仓 [**`Leg-RISC-Open-Source-Project-IP`**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP) 及工作组组织首页完成双向联动。

---

## [`Leg2026-3`] — 2026-12-16

- 仓库正式迁移至官方组织 [**`Leg-RISC-Open-Source-Project-Team`**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-ISA) 名下，同步更新全仓链接。
- 新增 **Leg RISC Open Source Project** 官方视觉 LOGO（[`assets/leg-risc-logo.jpg`](./assets/leg-risc-logo.jpg)）并嵌入仓库主页。

---

## [`Leg2026-2`] — 2026-12-16

- 将顶层项目与 `Leg v7` 指令集规范合并为单一官方仓库 **`Leg RISC Open Source Project`**（定位：**开源的净室 ARMv7 指令集兼容实现**）。
- 重写纯 UTF-8（无 BOM）图形化 [`README.md`](./README.md)，新增仓库拓扑图、三大 Profile 对照表、十年六波次路线图、47 项专利状态饼图与 `Leg20xx-x` 提交记录表。

---

## [`Leg2026-1`] — 2026-12-16（`Leg v7.0` 首发基线）

- 发布 [`spec/LEGV7_ISA_SPEC_2026.md`](./spec/LEGV7_ISA_SPEC_2026.md) 与 [`spec/PROFILES_MATRIX.md`](./spec/PROFILES_MATRIX.md)，定义 `Legv7Max`、`Legv7Realtime`、`Legv7Embedded` 三大净室 ARMv7 兼容指令集配置。
- 发布 [`docs/ROADMAP_2026_2036.md`](./docs/ROADMAP_2026_2036.md)（2026–2036 十年“架构捡垃圾”路线图）与 **47 项**经 USPTO + PTA 核实的核心专利过期数据库（[`docs/CORE_PATENT_EXPIRATION_TABLE.md`](./docs/CORE_PATENT_EXPIRATION_TABLE.md)、[`patents/core_patents_2026_2036.csv`](./patents/core_patents_2026_2036.csv)、[`patents/core_patents_2026_2036.json`](./patents/core_patents_2026_2036.json)）。
- 发布机器可读指令库 [`isa/legv7_isa_db.json`](./isa/legv7_isa_db.json)、零依赖纪元门控汇编/反汇编器 [`tools/legv7_asm.py`](./tools/legv7_asm.py)、专利合规审计器 [`tools/legv7_patent_audit.py`](./tools/legv7_patent_audit.py) 与自动化测试套件 [`tests/test_legv7_isa.py`](./tests/test_legv7_isa.py)。
- 发布 [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md)、[`CONTRIBUTING.md`](./CONTRIBUTING.md) 与双许可 [`LICENSE`](./LICENSE)（Apache-2.0 / CC-BY-4.0）。
