<div align="center">

<img src="./assets/leg-risc-logo.jpg" width="220" alt="Leg RISC Open Source Project Logo" />

# Leg RISC Open Source Project — ISA & Toolchain

### オープンソース・クリーンルーム設計の `Leg v7` および後方互換 `Leg v6` 命令セットアーキテクチャ
*`Leg v7` / `Leg v6` 命令セット仕様書・2026–2036 特許満了ロードマップ・47件特許監査 DB・エポック制御ツールチェーン*

[**简体中文**](./README.md) · [**English**](./README.en.md) · **日本語**

[![Release](https://img.shields.io/badge/Release-Leg2026--9-7C3AED)](./CHANGELOG.md)
[![Leg v7 ISA](https://img.shields.io/badge/ISA-Leg_v7_(Embedded_%7C_Realtime_%7C_Max)-16A34A)](./spec/LEGV7_ISA_SPEC_2026.md)
[![Leg v6 ISA](https://img.shields.io/badge/ISA-Leg_v6_(v6Embedded_%7C_v6SMP)-0D9488)](./spec/LEGV6_ISA_SPEC_2026.ja.md)
[![Patent Baseline](https://img.shields.io/badge/Patent_Epoch-2026--12--17-D97706)](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
[![Python](https://img.shields.io/badge/Toolchain-Python_3.9+_Zero--Dep-2563EB)](./tools)
[![License](https://img.shields.io/badge/License-Apache--2.0_%2F_CC--BY--4.0-0284C7)](./LICENSE)

[**ワーキンググループ首頁**](https://github.com/Leg-RISC-Open-Source-Project-Team) · [**プロセッサ IP コア倉庫**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP/blob/main/README.ja.md) · [**`Leg v7` 仕様書**](./spec/LEGV7_ISA_SPEC_2026.md) · [**`Leg v6` 仕様書 (日本語)**](./spec/LEGV6_ISA_SPEC_2026.ja.md) · [**10年ロードマップ**](./docs/ROADMAP_2026_2036.md) · [**特許満了表 (47件)**](./docs/CORE_PATENT_EXPIRATION_TABLE.md)

</div>

---

## プロジェクト概要

ARMv6 および ARMv7 世代の基本命令セットとマイクロアーキテクチャ特許の多くが法定保護期間満了を迎えています。本リポジトリは、標準 `arm-none-eabi-gcc` とバイナリ互換性を持つ **`Leg v7`** と、その後方互換スーパーセット基盤上に設計された **`Leg v6`** の2世代クリーンルーム命令セット仕様および監査ツールチェーンを提供します。

---

## 1. `Leg v7` プロファイル一覧

| 項目 | `Legv7Embedded` | `Legv7Realtime` | `Legv7Max` |
| :--- | :---: | :---: | :---: |
| **互換ターゲット** | ARMv7-M (`-mcpu=cortex-m3`) | ARMv7-R (`-mcpu=cortex-r4`) | ARMv7-A (`-mcpu=cortex-a7` / `cortex-a9`) |
| **命令エンコーディング** | `T16` + `T32` のみ | `A32` + `T16` + `T32` | `A32` + `T16` + `T32` |
| **CLI オプション** | `--profile embedded` | `--profile realtime` | `--profile max` |
| **リファレンス IP コア** | **`Radix-Embedded3`**（1〜4コア） | **`Radix-RT4`**（インオーダ2命令発行） | **`Radix-Max0Performance`**（A7相当・制限付き2デコード＋部分2発行）<br/>**`Radix-Max9`**（A9相当・アウトオブオーダ2発行） |

---

## 2. `Leg v6` 後方互換プロファイル一覧（`Leg v7` スーパーセット基盤設計）

詳細仕様書：[**`spec/LEGV6_ISA_SPEC_2026.ja.md`**](./spec/LEGV6_ISA_SPEC_2026.ja.md) · 機械可読 DB：[`isa/legv6_isa_db.json`](./isa/legv6_isa_db.json)

| 項目 | `Legv6Embedded` (M0) | `Legv6Embedded` (M0+) | `Legv6SMP` (`MPCore` 相当) |
| :--- | :---: | :---: | :---: |
| **互換ターゲット** | ARMv6-M (`-mcpu=cortex-m0`) | ARMv6-M (`-mcpu=cortex-m0plus`) | ARMv6K SMP (`-mcpu=mpcore -mfpu=vfp`) |
| **命令範囲** | 50個の `T16` + 6個の `T32` (`BL`/`MRS`/`MSR`/`DSB`/`DMB`/`ISB`) | 50個の `T16` + 6個の `T32` + 再配置可能 `VTOR` | `A32` + `T16` + メディア命令 (`UXT*`/`SXT*`/`REV*`) + `LDREX`/`STREX` + `VFP` |
| **主要機能** | 3段パイプライン + 2-bit `0xC0` 32-IRQ `LegVIC` | **2段ゼロバブル** + `SCB->VTOR` + **1サイクル `IOPORT` (`0xD000_0000`)** + **8領域 `PMSAv6` MPU** + デュアルコア `LegFabric-MC` | **`PERIPHBASE` (`0x1F00_0000`)**：`LegSCU` L1 D$ ライトスヌープ + `LegDIC` `SGI`/`PPI #29` + 2段 MMU + VFP |
| **CLI オプション** | `--profile v6embedded` (`v6m`) | `--profile v6embedded` (`v6m`) | `--profile max0` (`v6smp` / `mpcore`) |
| **リファレンス IP コア** | **`Radix-Embedded0`** (`0x4C06C200`) | **`Radix-Embedded0Plus`** (`0x4C06C601`) | **`Radix-Max0`** (`0x4C0FB024`、1〜4コア SMP) |

---

## 3. クイックスタート

```bash
python -m unittest discover -s tests -v
python tools/legv7_asm.py --profile v6embedded --epoch 2026 m0_demo.s -o m0_demo.hex
python tools/legv7_asm.py --profile max0       --epoch 2026 max0_smp.s -o max0_smp.hex
python tools/legv7_asm.py --profile max        --epoch 2026 max0perf_a7.s -o max0perf_a7.hex
python tools/legv7_patent_audit.py --epoch 2026 --verify-db
```

バージョン履歴（`Leg2026-1` 〜 `Leg2026-9`）は [`CHANGELOG.md`](./CHANGELOG.md) を参照してください。ライセンス：ツール・JSON スキーマ **Apache-2.0**、仕様書・監査表 **CC-BY-4.0**。
