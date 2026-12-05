# 项目开发状态（STATUS）

> **最后更新**：2026-12-06  
> **当前开发分支**：`stage-1.6-blockout`（基线 `main / 134a130`）  
> **交付规范**：自阶段 1.6 起，每个子阶段完成后均单独提交并推送 GitHub，不再等待整个大阶段统一上传。  
> **验收状态**：**阶段 1.6B 人工美术验收未通过（已作为历史版本保留）；阶段 1.6B.1 造型返工已完成并独立提交推送，现停驻等待人工美术验收（未自行宣布通过，未进入 1.6C / 1.6D / 阶段 2）**

---

## 1. 阶段 1.6A 完成情况（原作参考分析与空间控制点 — Commit `49df3e2`）

- **状态**：已完成并独立提交。
- **交付物（公开发布，零第三方版权图）**：
  - `STAGE_1_6A_REFERENCE_ANALYSIS.md`（原作观察 vs 推测边界、山体轮廓分析、空间布局与尺度推导）
  - `renders/stage_1_6/stage_1_6a_control_points.json`（10 组主峡谷横剖面控制点、中远景山脊点与尺度推导数据）
  - `renders/stage_1_6/Ref_Structure_Diagram.png`（1920×1080 公开安全结构拆解示意图）
- **仅本地评审材料（已 `.gitignore`，不上传公共仓库）**：
  - `renders/stage_1_6/LocalOnly_Ref_Annotated_SnowCoveredPath.png`
  - `renders/stage_1_6/LocalOnly_RefVsStage16_Match.png`

---

## 2. 阶段 1.6B 历史归档（统一断面放样初版 — Commit `354bd14`，验收未通过）

- **人工验收结论**：**未通过**。虽消除了阶段 1.5 独立巨石拼装感，但统一横截面放样导致山体呈光滑曲面、峡谷呈人工沟渠状、远景山脊呈三角形挡板状。
- **处理方式**：完整保留 `dragonspine_terrain_blockout_v16.blend` 与 `build_terrain_blockout_v16.py` 作为历史版本，不覆盖。

---

## 3. 阶段 1.6B.1 完成情况（参考图驱动的山体造型返工 — 纯白模）

- **状态**：已完成建模前轮廓描摹、独立三维控制网格山体返工、1080p 多视角渲染与对比图生成，**停驻等待人工美术验收**。
- **核心架构重构**：
  - 彻底废弃统一横截面放样与三角形远景挡板；
  - 输出原作轮廓描摹图（公开无版权示意图 + 本地原图叠画校验图）作为建模依据；
  - 采用 6 组独立三维控制网格（非对称阶梯谷底与开放盆地、带斜向支脉与 `L2` 缺口山肩峰的左侧主山体、非对称阶梯断崖与内凹岩壁的右侧山体、中景阶梯岩丘、以及 3 座厚体量真实三维远景山脉），保留硬朗岩壁切面、倾斜地质结构与局部凹陷；
  - 严格区分原作实景观察与基于 `1.75m` 人物尺度的`[推测/模型设定值]`。
- **公开发布交付物（零第三方版权图）**：
  - `dragonspine_terrain_blockout_v16_b1.blend`（Git LFS 托管）
  - `build_terrain_blockout_v16_b1.py` · `render_stage_1_6b1.py` · `generate_stage_1_6b1_ref_tracing.py`
  - `STAGE_1_6B1_REPORT.md`
  - `renders/stage_1_6b1/Stage16B1_Ref_Contour_Tracing.png` · `renders/stage_1_6b1/stage_1_6b1_contour_data.json` · `renders/stage_1_6b1/blockout_v16_b1_metrics.json`
  - `renders/stage_1_6b1/Stage16B1_RefMatch_View.png` · `Stage16B1_Panorama.png` · `Stage16B1_FirstPerson_165cm.png` · `Stage16B1_Side_And_Overhead.png` · `Stage16B1_vs_Stage16B_Comparison.png`
- **仅本地评审材料（已 `.gitignore`，不上传公共仓库）**：
  - `renders/stage_1_6b1/LocalOnly_Ref_ContourTracing_Overlay.png`
  - `renders/stage_1_6b1/LocalOnly_RefVsStage16B1_Match.png`

---

## 4. 工程保护与后续停驻

- 寒天之钉本体及材质、阶段 1（16 种次级岩石库）、阶段 1.5 / 1.5.1、阶段 1.6B 及 V5–V8 历史工程均完整保留未覆盖。
- 未添加积雪、正式材质、雾效或特效，未进入阶段 1.6C。
- **停驻等待阶段 1.6B.1 人工美术验收**。
