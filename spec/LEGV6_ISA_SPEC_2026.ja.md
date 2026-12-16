# Leg RISC Open Source Project — `Leg v6` 命令セットアーキテクチャ仕様書（`Leg2026-9`）

[**简体中文**](./LEGV6_ISA_SPEC_2026.md) · [**English**](./LEGV6_ISA_SPEC_2026.en.md) · **日本語**

> **プロジェクト**：`Leg RISC Open Source Project`（`Leg-RISC-Open-Source-Project-ISA`）  
> **プロファイル**：**`Legv6Embedded`**（M0 / M0+ マイコン向け）および **`Legv6SMP`**（`ARM11 MPCore` クラス 1〜4コア キャッシュ一貫性 SMP 向け）  
> **設計方針**：後方互換性を持つクリーンルーム **`Leg v7` スーパーセット基盤（`leg_uop_t`）** 上に構築（`--epoch 2026` 特許満了検証済）  
> **機械可読 DB**：[`isa/legv6_isa_db.json`](../isa/legv6_isa_db.json)

---

## 1. `Leg v6` プロファイルとリファレンス IP コア対応表

| 項目 | `Legv6Embedded` (M0) | `Legv6Embedded` (M0+) | `Legv6SMP` (`MPCore`) | `Legv7Max` 上位版 (A7相当) |
| :--- | :---: | :---: | :---: | :---: |
| **リファレンス IP** | **`Radix-Embedded0`** | **`Radix-Embedded0Plus`** | **`Radix-Max0`** | **`Radix-Max0Performance`** |
| **CLI `--profile`** | `v6embedded` (`v6m`) | `v6embedded` (`v6m`) | `v6smp` (`max0` / `mpcore`) | `max` |
| **GCC フラグ** | `-mcpu=cortex-m0 -mthumb` | `-mcpu=cortex-m0plus -mthumb` | `-mcpu=mpcore -mfpu=vfp -marm` | `-mcpu=cortex-a7 -mfpu=vfpv3-d16` |
| **`CPUID` / `MIDR`** | `0x4C06_C200` | `0x4C06_C601` | `0x4C0F_B024` | `0x4C0F_C075` |
| **パイプライン構成** | 3段インオーダ | **2段ゼロバブル** | 単一発行 1〜4コア SMP | **制限付き2命令デコード＋部分2命令発行** |
| **主要システム機能** | 2-bit `0xC0` 32-IRQ `LegVIC` | **`SCB->VTOR` + 1サイクル `IOPORT` (`0xD000_0000`) + 8領域 `PMSAv6` MPU + デュアルコア `LegFabric-MC` SoC** | **`PERIPHBASE` (`0x1F00_0000`) `LegSCU` ライトスヌープ + `LegDIC` `SGI`/`PPI`/`SPI` + 2段 MMU + VFP** | 完全 `Legv7Max` + `SDIV`/`UDIV` + `TTBR0/1` MMU + `LegSCU`/`LegDIC` |

---

## 2. `Legv6Embedded` 56命令セット（`STRICT_V6M_ISA = 1`）および `Legv6SMP`

- **`Legv6Embedded`**：16-bit `T16` 基本50命令 ＋ 32-bit `T32` システム6命令（`BL`, `MRS`, `MSR`, `DSB`, `DMB`, `ISB`）。デフォルト（`STRICT_V6M_ISA = 0`）では `Legv7Embedded` との上位互換実行をサポートします。
- **`Legv6SMP`（`Radix-Max0`）**：`A32` + `T16` + 拡張メディア命令（`UXTB`/`SXTB`/`UXTH`/`SXTH`/`REV*`）+ 排他同期（`LDREX`/`STREX`/`CLREX`）+ `CP15` `CBAR`（`MRC p15, 4, Rd, c15, c0, 0` = `0x1F00_0000`：`LegSCU` + `LegDIC` + プライベートタイマ）+ 2段 `VMSAv6/v7` MMU + ハードウェア `VFP` FP32。
