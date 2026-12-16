# 贡献指南（Contributing to Leg RISC Open Source Project — Leg v7）

感谢您参与 **`Leg RISC Open Source Project — Leg v7`** 开源社区建设！为确保每一条纳入 `Leg v7` 的指令与微架构机制均具备无可争议的公有领域法律洁净度，所有 Pull Request（PR）必须严格遵守本指南规定的**版本提交标识规范**与**法定专利期满核验清单**。

---

## 一、官方 Git 提交与版本号规范（`Leg<YYYY>-<N>`）

本项目的每一次主干提交（Commit）与发行标签（Git Tag）必须严格采用 **`Leg<年份>-<提交次数>`** 命名格式：

- **命名语法**：
  ```text
  Leg<YYYY>-<N>: <简明英文或中文变更摘要>
  ```
  其中 `<YYYY>` 为四位公历纪元年份，`<N>` 为该自然年内的第 `N` 次主干合入提交（从 `1` 开始递增）。
- **标准示例**：
  - `Leg2026-1: initial Leg v7 ISA specification, 2026-2036 scavenging roadmap & patent expiration table`（首发提交及 `Leg2026-1` 标签）
  - `Leg2026-2: add T32 disassembler edge-case coverage for barrel-shifted loads`
  - `Leg2027-1: unlock non-blocking L1 D-Cache microarchitecture spec after US7856532B2 expiration (2027-12-05)`
  - `Leg2030-1: unlock SIMD_NWAY_INTERLEAVE (VLD2..4.8) and PACKED_DSP_EMBEDDED4 after US9557994B2 expiration`

> [!IMPORTANT]
> 切勿使用 `v1.0.0`、`v2026.12.0` 等非标准标签作为主干版本标识；每次合入主干请同步在 [`CHANGELOG.md`](./CHANGELOG.md) 中登记对应的 `Leg<YYYY>-<N>` 记录。

---

## 二、提交新“捡垃圾”指令或特性的法定专利核验清单（PR Checklist）

当您提交 PR 提议将某项指令集扩展加入到基线或某一 `--epoch` 解锁波次时，必须在 PR 描述中完整填写以下 **6 项法定核验材料**：

- [ ] **1. 核心专利号与同族树排查（Patent ID & Family Audit）**  
  提供覆盖该指令编码或硬件机制的核心美国专利号（如 `US9557994B2`）及 Google Patents / USPTO 链接，并确认同一优先权家族下无更晚失效的延续案（Continuation）或分案（Divisional）锁定该特性。
- [ ] **2. 最早优先权日与最早有效非临时申请日（Priority & Effective Filing Date）**  
  精确到 `YYYY-MM-DD` 格式，区分外国优先权日（如 GB 优先权）、PCT 国际申请日与美国非临时申请日。
- [ ] **3. USPTO 专利期调整（PTA）天数与终端放弃声明核查**  
  必须核实专利扉页或 USPTO Patent Center Transaction History 中的 **USPTO PTA 天数**（`35 U.S.C. § 154(b)`）。严禁遗漏 PTA 导致将仍处于顺延有效期内的专利误判为过期！
- [ ] **4. 确切法定失效日与目标 `--epoch` 对齐**  
  确认 `statutory_expiration_date <= <unlock_epoch>-12-31`（对于 `2026` 首发基线，必须 `<= 2026-12-16`）。若该专利因未缴年费提前失效（Expired - Fee Related），须附上 USPTO 法定宽限期届满证明。
- [ ] **5. 同步更新机器可读数据库与商标洁净检查**  
  - 更新 [`patents/core_patents_2026_2036.json`](./patents/core_patents_2026_2036.json) 与 [`patents/core_patents_2026_2036.csv`](./patents/core_patents_2026_2036.csv)（保持按失效日升序且字段 100% 一致）；
  - 更新 [`isa/legv7_isa_db.json`](./isa/legv7_isa_db.json)（符合 [`isa/legv7_isa_schema.json`](./isa/legv7_isa_schema.json)）；
  - 确认所有新增标识符、注释与规范正文未引入任何受保护第三方商标（遵守 [`PATENT_AND_TRADEMARK_POLICY.md`](./PATENT_AND_TRADEMARK_POLICY.md)）。
- [ ] **6. 自动化测试 100% 零错误通过**  
  在 [`tests/test_legv7_isa.py`](./tests/test_legv7_isa.py) 中补充双向断言测试：
  1. 在 `--epoch = unlock_epoch - 1` 下汇编该指令**必须抛出 `PatentQuarantineError`**；
  2. 在 `--epoch = unlock_epoch` 下汇编该指令**必须成功生成精确机器码并通过反汇编往返测试**。

---

## 三、本地提交前必跑验证命令

在发起 PR 前，请在仓库根目录执行以下三条零依赖检查命令，确保全部 `0` 错误退出：

```bash
python -B -m unittest discover -s tests -v
python -B tools/legv7_asm.py --selftest
python -B tools/legv7_patent_audit.py --epoch 2026 --verify-db
```
