# 项目开发状态（STATUS）

> **最后更新**：2026-12-20  
> **当前开发分支**：`stage-3a1-refinement`（基于 `stage-3-high-fidelity` 基线 `2dfdaad7e8f409275540a2fd5d347bdfe6974b7b` 创建，未合并）  
> **交付规范**：每个子阶段完成后均单独提交并推送 GitHub，样板未获人工验收前禁止推广至全场景。  
> **验收状态**：**阶段 3A.1 独立人工验收未通过；现已完成阶段 3A.1R（岩石资产库与局部岩壁精修）全部修复、独立拓扑/BVH 接触/原版雪层物理审计与 17 张全新 1920×1080 中性验收图渲染，并推送至独立修复分支 `stage-3a1-refinement`。技术检测通过不代表人工美术验收通过，现停驻等待第二轮独立人工审查（未合并分支，未进入 3A.2）。**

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

## 3. 阶段 1.6B.1 完成情况（参考图驱动的山体造型返工 — Commit `a4eecb7`）

- **状态**：**初步人工审查通过（方向正确，保留整体结构，不推倒重来）**，作为阶段 1.6B.2 微调基础。

---

## 4. 阶段 1.6B.2 验收归档（一级地貌造型微调 — Commit `3a634a2`）

- **人工验收结论**：**通过（76/100）**，正式结束一级地貌迭代，作为阶段 1.6C 二级地质精修母体基线完整保留。

---

## 5. 阶段 1.6C 验收归档（主景岩体融合与地质结构精修 — Commit `d108c5b`）

- **人工验收结论**：**有条件通过（83/100）**，作为阶段 1.6D 几何修复与实体积雪基线完整保留。

---

## 6. 阶段 1.6D 历史归档（实体积雪初版 — Commit `487f11c`，暂未通过验收）

- **人工审查反馈**：存在 `bot_positions` 未实际用于底面挤出、远景山脊白色管道描边、中景零散贴片、左侧外挂岩块观感及缺少物理接触/悬空/自交检测等问题；保留为历史版本不覆盖。

---

## 7. 阶段 1.6D.1 完成情况（积雪算法修复、局部精修与物理验证 — 纯白模）

- **状态**：已完成 5 项必改问题修复、5 项物理与几何专项检测、7 张 `1920×1080` 验收图及 `DRAGONSPINE_TERRAIN_STANDARD.md` 修订，**停驻等待人工美术验收**。
- **核心修复**：
  1. 修复 `bot_positions` 真正基于原始裸岩坐标垂直向下嵌入；
  2. 过滤远景后坡探出与 1 面宽条带，消除远景山脊白色管道状积雪；
  3. 提高中景连通域阈值并羽化边界，消除零散贴片；
  4. 对左侧残留外挂岩块执行表面贴合与 `BOOLEAN UNION` 局部网格融合；
  5. 提升谷底雪坡与雪堤网格精度，保持道路清晰可辨。
- **公开发布交付物（零第三方版权图）**：
  - `dragonspine_terrain_snow_v16_d1.blend`（Git LFS 托管，54 网格 / 101,346 三角面，19 组积雪 `NM = 0, Deg = 0, floating = 0`，自交 251 对已如实列明）
  - `build_terrain_snow_v16_d1.py` · `render_stage_1_6d1.py`
  - `STAGE_1_6D1_REPORT.md` · `DRAGONSPINE_TERRAIN_STANDARD.md`（修订版） · `renders/stage_1_6d1/snow_v16_d1_metrics.json`
  - 7 张 `1920×1080` 验收图：`Stage16D1_Panorama.png` · `Stage16D1_RefMatch_View.png` · `Stage16D1_LeftCliff_Closeup.png` · `Stage16D1_RightCliff_Closeup.png` · `Stage16D1_SnowRock_Closeup.png` · `Stage16D1_BareRock_Check.png` · `Stage16D1_vs_Stage16D_Comparison.png`
- **仅本地评审材料（已 `.gitignore`，不上传公共仓库）**：
  - `renders/stage_1_6d1/LocalOnly_RefVsStage16D1_Match.png`

---

## 8. 雪层物理验收算法修复与真实审计（基于冻结基线 `12f4827`）

- **状态**：已完成独立物理验收引擎与 5 组回归测试，对冻结工程 `dragonspine_terrain_snow_v16_d1.blend` 重新执行物理审计，**未修改任何山体、积雪、材质、灯光或相机**。
- **回归测试（5 / 5 通过）**：`test_verify_snow_physics.py` 验证通过正常贴合、局部翘起、完全悬空、上方岩石干扰、无有效底面五组场景。
- **冻结工程真实物理审计结论（14 PASS / 5 FAIL）**：
  - 实测检出 **5 组实际悬空网格**（此前被旧脚本过期矩阵/向上射线/整体嵌入率掩盖）：
    - 整体悬空（3 组）：`SNOW_A_Far_BG1_Slopes`（`2.051m`, `100%`）、`SNOW_A_Far_BG2_Leeward`（`1.963m`, `96.5%`）、`SNOW_A_Far_BG3_Leeward`（`1.961m`, `100%`）；
    - 局部悬空（2 组）：`SNOW_A_LeftMassif_Shoulders`（`3.164m`, `0.8%`, `3` 处区域）、`SNOW_D_RuinArchway_Caps`（`2.418m`, `41.0%`, `24` 处区域）；
  - 场景最大悬空间距 `3.164m`，连续悬空区域 `33` 处，非邻接自交 `251` 对。
- **新增审计交付物**：
  - `verify_snow_physics.py` · `test_verify_snow_physics.py`
  - `SNOW_PHYSICS_AUDIT_REPORT.md`
  - `renders/stage_1_6d1/snow_physics_regression_tests.json` · `renders/stage_1_6d1/snow_physics_audit_v16_d1.json`

---

## 9. 阶段 1.6D.2 归档（全部 5 组物理悬空问题修复 — Commit `71285c0`，物理专项有条件通过，初评 72/100）

- **状态**：物理悬空专项经原版 `verify_snow_physics.py` 复测达成 **19 / 19 PASS**（`max_hover_gap = 0.0m`, `regions = 0`, 自交 213 对），人工美术初评 72/100，完整保留作为阶段 1.6E 精修基线。

---

## 10. 阶段 1.6E 验收归档（地质造型与白模美术精修 — Commit `d24a690`，82/100 有条件通过）

- **人工验收结论**：**有条件通过（82/100）**，白模阶段正式结束，完整保留 `dragonspine_terrain_snow_v16_e.blend` 作为阶段 2A 冻结几何基线。

---

## 11. 阶段 2A 归档（龙脊雪山材质样板初版 — Commit `0fd598d`，工程有条件通过，美术初评 76/100）

- **人工验收反馈**：存在岩石规律性横向条纹、远景斑马纹/棋盘格、整体过度偏蓝、积雪偏平滑及遗迹风化不足等问题；完整保留作为阶段 2A.1 重构对照基线。

---

## 12. 阶段 2A.1 验收归档（岩石材质重构与风格校准 — Commit `20fde4d`，82/100 有条件通过）

- **人工验收结论**：**有条件通过（82/100）**，确定 **Style C 为主美术方向并吸收 Style B 的自然冷暖色彩关系**，A/B/C 三套预设继续完整保留在后续工程中。

---

## 13. 阶段 2B 归档（全场景材质精修 — Commit `b16f617`）

- **状态**：已完成 Style C + Style B 全场景材质精修与 10 张 1080p 渲染图（重点特写 64 采样），作为阶段 2C 环境资产整合基线完整保留。

---

## 14. 阶段 2C 验收归档（环境资产制作与整合 — Commit `bf8de28`，88/100 通过）

- **人工验收结论**：**通过（88/100）**，环境资产达到推进标准，作为阶段 2D 灯光与氛围统一基线完整保留。

---

## 15. 阶段 2D 验收归档（灯光、环境氛围与场景统一 — Commit `6d89f57`，灯光专项通过，整体初评 81/100 有条件进入 2E）

- **人工验收结论**：**灯光专项通过，整体美术初评 81/100，有条件进入阶段 2E**，完整保留 `dragonspine_lighting_env_v2d.blend` 作为阶段 2E 升级基线。

---

## 16. 阶段 2E 验收归档（核心资产升级、动态风雪与寒天之钉整合 — Commit `1087ee7`，初评 85/100 有条件通过）

- **人工验收结论**：**有条件通过（85/100）**，雪松重构、冰晶去托盘与寒天之钉场景整合达标，完整保留 `dragonspine_final_env_v2e.blend` 作为阶段 2F 最终精修基线。

---

## 17. 阶段 2F 验收归档（Commit `fe35745`，工程有条件通过，最终美术评分 78/100）

- **人工验收结论**：工程专项有条件通过，但因冻结 1.6E 低模地貌成为最终画质天花板（78/100 未达 92 分目标），完整归档 `dragonspine_final_v2f.blend`，正式切出独立分支 `stage-3-high-fidelity` 启动阶段 3 高质量地貌重建样板。

---

## 18. 阶段 3A 验收归档（Commit `390b523`，65/100 未通过）

- **人工验收结论**：**未通过（65/100）**，存在体素圆角积木感、远景雪包感、峡谷封闭、雪缘锯齿与岩壁流纹问题；完整保留不推广，切换至资产化制作路线进入阶段 3A.1。

---

## 19. 阶段 3A.1 验收归档（Commit `2dfdaad7`，未通过人工验收）

- **人工验收结论**：**未通过**。主要问题为 Decimate `0.015` 比例下限截断导致 `A02`/`A05`/`A06` 面数大幅超标且 `A05` 呈高频毛刺噪点、`A02`/`A06` 开放扫描薄片感、30m 岩壁呈多块岩板并排竖立且后方巨石脱节、积雪支撑对象报告与脚本不一致（`ASM_09_A02` vs `ASM_04_A01`）及脚本路径与源素材清单偏差。完整保留全部 3A.1 工程与渲染不覆盖，切出独立分支 `stage-3a1-refinement` 执行阶段 3A.1R 修复。

---

## 20. 阶段 3A.1R 完成情况（岩石资产库与局部岩壁精修 — 分支 `stage-3a1-refinement`）

- **状态**：已完成 4 大核心修复项、独立网格拓扑与真实 BVH 接触审计、原版 `verify_snow_physics.verify_snow_object` 双雪层物理校验（`SNOW_V3A1R_A02_Standalone` 与 `SNOW_V3A1R_ASM_A02_Ledge` 均 **PASS**，`maxGap = 0.0m`、`floatArea = 0.0%`、`regions = 0`）及 17 张全新 1920×1080 中性验收图，**停驻等待第二轮独立人工审查**。
- **公开发布交付物（100% CC0 合法源，全相对路径可移植脚本，`.blend` SHA-256 与渲染清单严格匹配）**：
  - `dragonspine_rock_library_v3a1r.blend`（Git LFS 托管，SHA-256：`e7d75b9ed581ca62cb91b813b794784f3f5366bed60fd719ed2765d01b9c2f60`）
  - `build_rock_library_v3a1r.py` · `verify_rock_library_v3a1r.py` · `render_stage_3a1r.py`
  - `STAGE_3A1R_REPORT.md` · `ROCK_ASSET_MANIFEST_V3A1R.md`
  - `renders/stage_3a1r/rock_library_audit_v3a1r.json` · `renders/stage_3a1r/snow_physics_audit_v3a1r.json` · `renders/stage_3a1r/render_manifest_v3a1r.json`
  - 17 张 `1920×1080` 中性验收图（六款资产排布白模/材质、六款资产各自 4 视图白模、30m 岩壁正面/斜侧/背面/俯视/人物高度白模与材质、A02 积雪特写与侧视、A05 修复前后对比、3A.1 vs 3A.1R 同机位对比）

---

## 21. 工程保护与停驻声明

- 3A.1、3A、2F 及全部历史工程（V5–V8、阶段 1–3A.1）、冻结寒天之钉主体与原版 `verify_snow_physics.py` 源码均完整保留未覆盖。
- **未合并分支，未重建完整峡谷，未替换全场景岩体，未自行进入 3A.2，技术检测通过不代表人工美术验收通过，停驻等待第二轮独立人工审查。**
