<div align="center">

<img src="./assets/leg_risc_horizontal.svg" width="420" alt="Leg RISC Logo" />

# Leg RISC — ISA Specifications & Patent Roadmap

Open-source ISA specifications and zero-dependency assembler tools built from scratch, compatible with patent-expired ARMv6 / ARMv7.  
Patent-epoch gating unlocks features as patents expire, backed by 10 open-source SystemVerilog processor cores and standalone SoC platforms.

[简体中文](./README.md) · **English** · [日本語](./README.ja.md) · [Org Home](https://github.com/Leg-RISC-Open-Source-Project-Team) · [IP Cores Repo](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP) · [SoC Repo](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-SoC)

</div>

> Disclaimer: Independent open-source project unaffiliated with Arm Limited. Processor cores are named Leg Radix and include only patent-expired features. See [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md).

---

## ISA Profiles

| Profile | Target | Key Features | Reference Cores |
| :--- | :--- | :--- | :--- |
| **Legv6Embedded** | ARMv6-M (M0/M0+) | 56 instructions + VTOR + MPU | Radix-Embedded0 / 0Plus |
| **Legv6Max** | ARMv6K (MPCore) | A32/T16 + SCU coherency + VFP | Radix-Max0 |
| **Legv7Embedded** | ARMv7-M (M3) | Thumb-2 + IT blocks + HW divide | Radix-Embedded3 |
| **Legv7Realtime** | ARMv7-R (R4) | A32/T32 + 8-region MPU + FIQ | Radix-RT4 |
| **Legv7Max** | ARMv7-A | A32/T32 + 2-level MMU + VFPv3 | Max0Plus / Max0P / Max9 / Max9P / Max9Ultra |

---

## Patent Compliance (2026–2036 Roadmap)

Each feature is verified against filing date + 20 years + USPTO PTA; active patents are blocked by `--epoch`:

| Release | Window | Unlocked Features |
| :--- | :--- | :--- |
| **Leg v7.0 / v6** | 2026 (Current) | Full v6, Thumb-2 + IT, VFPv3-D16, 2-level MMU, transparent big.LITTLE (SW-scheduled) |
| **Leg v7.1** | 2027–2028 | Non-blocking L1 D$, tail-chaining, R-lockstep |
| **Leg v7.2** | 2029–2030 | MOESI migration, interleaved SIMD, v7E-M DSP |
| **Leg v7.3** | 2031–2032 | HVC/ERET virt, A-profile divide, 40-bit LPAE |
| **Leg v7.4** | 2033–2034 | Optional HW multi-cluster ACE/CCI, LPAE walk-cache |
| **Leg v7.5** | 2035–2036 | Single-pass VFMA, F16 convert, 2-stage MMU |

---

## How to Browse

- **ISA specifications**: [`spec/LEGV7_ISA_SPEC_2026.md`](./spec/LEGV7_ISA_SPEC_2026.md) and [`spec/LEGV6_ISA_SPEC_2026.en.md`](./spec/LEGV6_ISA_SPEC_2026.en.md).
- **47-patent audit & roadmap**: [`docs/CORE_PATENT_EXPIRATION_TABLE.md`](./docs/CORE_PATENT_EXPIRATION_TABLE.md) and [`docs/ROADMAP_2026_2036.md`](./docs/ROADMAP_2026_2036.md).
- **Zero-dependency CLI**: run `python tools/legv7_asm.py --help` or `python tools/legv7_patent_audit.py`.
- **Hardware RTL cores**: visit [Leg-RISC-Open-Source-Project-IP](https://github.com/Leg-RISC-Open-Source-Project-Team/Leg-RISC-Open-Source-Project-IP).
