<div align="center">

<img src="./assets/leg_risc_horizontal.svg" width="420" alt="Leg RISC Logo" />

# Leg RISC — 命令セット仕様・特許ロードマップ

特許期限切れの ARMv6 / ARMv7 と互換性を持つ、ゼロから設計したオープンソース ISA 仕様と依存なしツール群です。  
特許コンプライアンス機構（`--epoch`）で期限満了ごとに拡張を解放し、10 種のオープンソース CPU コアおよび独立 SoC プラットフォームと連携します。

[简体中文](./README.md) · [English](./README.en.md) · **日本語** · [組織ホーム](https://github.com/Leg-RISC-Open-Source-Project-Team) · [IP コアリポジトリ](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP) · [SoC リポジトリ](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-SoC)

</div>

> 免責事項：本プロジェクトは Arm Limited とは無関係の独立プロジェクトです。詳細は [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md) を参照してください。

---

## ISA プロファイル一覧

| プロファイル | 互換ターゲット | 主な機能 | 対応オープンソースコア |
| :--- | :--- | :--- | :--- |
| **Legv6Embedded** | ARMv6-M (M0/M0+) | 56 命令 + VTOR + MPU | Radix-Embedded0 / 0Plus |
| **Legv6Max** | ARMv6K (MPCore) | A32/T16 + SCU 一貫性 + VFP | Radix-Max0 |
| **Legv7Embedded** | ARMv7-M (M3) | Thumb-2 + IT ブロック + 除算 | Radix-Embedded3 |
| **Legv7Realtime** | ARMv7-R (R4) | A32/T32 + 8 領域 MPU + FIQ | Radix-RT4 |
| **Legv7Max** | ARMv7-A | A32/T32 + 2 段 MMU + VFPv3 | Max0Plus / Max0P / Max9 / Max9P / Max9Ultra |

---

## 特許コンプライアンス（2026–2036 ロードマップ）

出願日 + 20 年 + USPTO PTA を検証し、未満了機能は `--epoch` でハードブロックします：

| バージョン | 期間 | 解放される主な機能 |
| :--- | :--- | :--- |
| **Leg v7.0 / v6** | 2026（現行） | v6 全集、Thumb-2 + IT、VFPv3-D16、2 段 MMU、透明 big.LITTLE（RV 流ソフト制御） |
| **Leg v7.1** | 2027–2028 | 非ブロッキング L1 D$、割込み連結、R ロックステップ |
| **Leg v7.2** | 2029–2030 | MOESI 移行、SIMD インターリーブ、v7E-M DSP |
| **Leg v7.3** | 2031–2032 | 仮想化 HVC/ERET、A 除算、40-bit LPAE |
| **Leg v7.4** | 2033–2034 | オプション HW マルチクラスタ ACE/CCI、LPAE Walk-Cache |
| **Leg v7.5** | 2035–2036 | 単発 VFMA、F16 変換、2 段ネスト MMU |

---

## 歩き方

- **ISA 仕様書**：[`spec/LEGV7_ISA_SPEC_2026.md`](./spec/LEGV7_ISA_SPEC_2026.md) と [`spec/LEGV6_ISA_SPEC_2026.ja.md`](./spec/LEGV6_ISA_SPEC_2026.ja.md)。
- **47 件の特許満了表**：[`docs/CORE_PATENT_EXPIRATION_TABLE.md`](./docs/CORE_PATENT_EXPIRATION_TABLE.md) と [`docs/ROADMAP_2026_2036.md`](./docs/ROADMAP_2026_2036.md)。
- **ゼロ依存 CLI**：`python tools/legv7_asm.py --help` / `python tools/legv7_patent_audit.py`。
- **ハードウェア RTL**：[Leg-RISC-Open-Source-Project-IP](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP) へ。
