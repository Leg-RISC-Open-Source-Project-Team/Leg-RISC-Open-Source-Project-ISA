<div align="center">

<img src="./assets/leg-risc-logo.jpg" width="220" alt="Leg RISC Open Source Project Logo" />

# Leg RISC Open Source Project — ISA & Toolchain

### オープンソース・クリーンルーム設計の ARMv7 互換命令セット実装
*Leg v7 命令セット仕様書・2026–2036 特許満了ロードマップ・特許監査データベース・エポック制御ツールチェーン*

[**简体中文**](./README.md) · [**English**](./README.en.md) · **日本語**

[![Release](https://img.shields.io/badge/Release-Leg2026--8-7C3AED)](./CHANGELOG.md)
[![Subproject](https://img.shields.io/badge/ISA-Leg_v7-16A34A)](./spec/LEGV7_ISA_SPEC_2026.md) · [**Leg v6 Compat Spec**](./spec/LEGV6_COMPATIBILITY_SPEC.md)
[![Patent Baseline](https://img.shields.io/badge/Patent_Epoch-2026--12--16-D97706)](./docs/CORE_PATENT_EXPIRATION_TABLE.md)
[![Python](https://img.shields.io/badge/Toolchain-Python_3.9+_Zero--Dep-2563EB)](./tools)
[![License](https://img.shields.io/badge/License-Apache--2.0_%2F_CC--BY--4.0-0284C7)](./LICENSE)

[**ワーキンググループ首頁**](https://github.com/Leg-RISC-Open-Source-Project-Team) · [**プロセッサ IP コア倉庫**](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP/blob/main/README.ja.md) · [**ISA 仕様書**](./spec/LEGV7_ISA_SPEC_2026.md) · [**10年ロードマップ**](./docs/ROADMAP_2026_2036.md) · [**特許満了表 (47件)**](./docs/CORE_PATENT_EXPIRATION_TABLE.md) · [**CSV データ**](./patents/core_patents_2026_2036.csv)

</div>

---

## プロジェクト概要

ARMv7 世代の基本命令セットおよびマイクロアーキテクチャ特許の多くが保護期間満了を迎えています。

**Leg RISC Open Source Project (`Leg-RISC-Open-Source-Project-ISA`)** は、標準の **`arm-none-eabi-gcc` ツールチェーンとバイナリ互換性を持つクリーンルーム設計のオープン命令セット（`Leg v7`）** を定義・維持するリポジトリです。運営原則は以下の3点に集約されます：

1. **法定満了日の厳密な算出**：すべての関連特許について「出願日／優先日＋20年＋米国特許庁審査遅延延長（USPTO PTA 日数）」を個別に検証します。
2. **満了済み技術のみの採用**：保護期間が満了した機能のみをベースライン仕様に採用し、有効期間中の拡張命令はアセンブラとハードウェアデコーダの双方で自動的にブロックします。
3. **2026〜2036年の段階的解禁**：2027年以降に満了を迎える特許拡張を `--epoch 2026..2036` フラグにより年次ロードマップに沿って順次解禁します。

> **独立性に関する声明**：本プロジェクトは Arm Limited とは一切関係がなく、第三者の登録商標をモジュール名や製品名に使用しません（詳細は [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md)）。

---

## リポジトリ構成

```mermaid
flowchart TD
    ROOT["Leg-RISC-Open-Source-Project-ISA"] --> V7["アーキテクチャ：Leg v7"]
    V7 --> SPEC["spec/ & isa/<br/>クリーンルーム ISA 仕様 + JSON 命令 DB"]
    V7 --> PAT["docs/ & patents/<br/>検証済み特許満了表 (47件) + 2026–2036 ロードマップ"]
    V7 --> TOOL["tools/ & tests/<br/>依存ゼロのアセンブラ / 逆アセンブラ / 特許監査 CLI"]
    V7 -. "ハードウェア分離リポジトリ" .-> CORES["Leg-RISC-Open-Source-Project-IP<br/>Radix-Embedded3 · Radix-RT4 · Radix-Max9"]
```

---

## Leg v7 の 3 プロファイル

| 項目 | `Legv7Embedded` | `Legv7Realtime` | `Legv7Max` |
| :--- | :---: | :---: | :---: |
| **互換ターゲット** | ARMv7-M | ARMv7-R | ARMv7-A |
| **命令エンコーディング** | `T16` + `T32` のみ | `A32` + `T16` + `T32` | `A32` + `T16` + `T32` |
| **`IT` 条件実行ブロック** | 対応（2024-12 満了済） | 対応 | 対応 |
| **ハードウェア除算 (`SDIV`/`UDIV`)** | 対応 | 対応 | 2032年解禁 |
| **メモリ保護 / 仮想記憶** | — | 8領域 `PMSAv7` MPU | 2段ページテーブル `VMSAv7` MMU |
| **単精度浮動小数点 (`VFPv3-D16`)** | — | — | 対応（`S0–S31`） |
| **特権・割り込みモデル** | `Thread`/`Handler` + `MSP`/`PSP` + 8語自動退避 | 7特権モード + 高速 `FIQ` 専用レジスタ群 | 8特権モード（第1世代 `SMC` モニタモード含む） |
| **CLI オプション** | `--profile embedded` | `--profile realtime` | `--profile max` |
| **リファレンス IP コア** | `Radix-Embedded3`（ピーク 1.0 IPC） | `Radix-RT4`（ピーク 2.0 IPC） | `Radix-Max9`（ピーク 2.0 OoO IPC） |

---

## 2026–2036 特許満了ロードマップ

```mermaid
flowchart LR
    W0["Leg v7.0<br/>2026.12 (現行)"] --> W1["Leg v7.1<br/>2027–2028"] --> W2["Leg v7.2<br/>2029–2030"] --> W3["Leg v7.3<br/>2031–2032"] --> W4["Leg v7.4<br/>2033–2034"] --> W5["Leg v7.5<br/>2035–2036"]
```

| バージョン | 時期 | `--epoch` | 解禁される主な機能 | 主な満了特許 |
| :---: | :---: | :---: | :--- | :--- |
| **`Leg v7.0`** | **2026.12** | `2026` | **現行ベースライン**：Thumb-2 + `IT` ブロック、`VFPv3-D16`、`VMSAv7` 2段ページテーブル、第1世代 `SMC`、`DMB`/`DSB`/`ISB` | `US7178011B2` · `US6282634B1` |
| `Leg v7.1` | 2027–2028 | `2028` | ノンブロッキング L1 D-Cache、M系 6サイクル割り込みテールチェイニング、同構成デュアルコア・ロックステップ | `US7856532B2` (`2027-12-05`) |
| `Leg v7.2` | 2029–2030 | `2030` | I-Cache プリデコード、SMP スヌープ、`VLD2..4` SIMD インターリーブ、`v7E-M` DSP 命令（`SMLAD`） | `US7917735B2` · `US9557994B2` |
| `Leg v7.3` | 2031–2032 | `2031` / `2032` | `VTBL`/`VZIP` 128-bit SIMD 並べ替え、`HVC`/`ERET` 仮想化命令、A系ハードウェア除算、初期 40-bit `LPAE` | `US8255446B2` · `US8418175B2` |
| `Leg v7.4` | 2033–2034 | `2034` | ヘテロジニアス・マルチクラスタ一貫性、`LPAE` 統合 Walk-Cache | `US9304923B2` · `US9684601B2` |
| `Leg v7.5` | 2035–2036 | `2035` / `2036` | 単一パス融合積和 `VFMA.F32`、半精度 `F16` 変換、Stage-1 + Stage-2 ネスト仮想化 MMU | `US9696964B2` · `US9996474B2` |

---

## 主要特許満了監査サマリ（全47件・USPTO PTA 加算済）

```mermaid
pie showData
    title 検証済み47件の特許ステータス（基準日 2026-12-16）
    "満了済・v7.0 ベースライン採用" : 10
    "2027–2036 順次解禁待機" : 26
    "2037年以降満了・恒久回避領域" : 11
```

| 状態 | 特許番号 | 技術内容 | 出願日 + PTA | 法定満了日 | 現行方針 |
| :---: | :--- | :--- | :---: | :---: | :--- |
| 満了済 | `US5568646A` | 16-bit `T16` 圧縮命令マッピング | `1994-09-19` (`0d`) | `2014-09-19` | 全プロファイルで有効 |
| 満了済 | `US6282634B1` | `VFPv3` スカラ／ベクタ共用レジスタバンク | `1998-05-27` (`0d`) | `2018-05-27` | `Legv7Max` で有効 |
| **満了済** | **`US7178011B2`** | **`T32` `IT` 4命令条件実行ブロック** | `2004-01-29` (`+318d`) | **`2024-12-12`** | **全プロファイルで有効** |
| 待機中 | **`US7856532B2`** | ノンブロッキング L1 キャッシュ制御 | `2006-11-03` (**`+397d PTA`**) | **`2027-12-05`** | PTA により存続中！ダイレクトマップ・ライトスルーで回避 |
| 待機中 | `US9557994B2` | Nウェイ SIMD インターリーブ（`VLD2..4`） | `2009-10-14` (`+206d`) | `2030-05-08` | `--epoch 2030` までブロック |
| 待機中 | `US9696964B2` | 単一パス融合浮動小数点積和（`VFMA.F32`） | `2014-12-11` (`+259d`) | `2035-08-27` | 非融合 `VMLA` で代替、`2035` 解禁 |
| 回避領域 | `US10528355B2` | リネーム段階でのゼロサイクル `MOV` 除去 | `2015-12-24` (`+394d`) | `2037-01-21` | 恒久回避（通常 ALU パイプで実行） |

---

## クイックスタート（Python 3.9+・外部パッケージ依存ゼロ）

```bash
# 1. エンコーディング・逆アセンブラ・特許エポック制御の単体テスト実行
python -m unittest discover -s tests -v

# 2. 2026年特許ベースラインでアセンブル（未満了命令は特許番号と解禁年を表示してエラー停止）
python tools/legv7_asm.py --profile embedded --epoch 2026 demo.s -o demo.hex

# 3. 逆アセンブル
python tools/legv7_asm.py -d --mode thumb demo.hex

# 4. 任意の年（2026..2036）における利用可能命令・特許監査レポート出力
python tools/legv7_patent_audit.py --epoch 2026 --verify-db
```

## バージョン命名規則（`Leg<YYYY>-<N>`）とライセンス

すべてのコミットおよびタグは **`Leg<西暦年>-<通番>`**（例：`Leg2026-1` 〜 `Leg2026-5`）に従います。ツール・スキーマ：**Apache-2.0**、仕様書・監査データ：**CC-BY-4.0**。
