# 阶段 2D 报告：灯光、环境氛围与场景统一（Stage 2D）

> **基线 Commit**：`bf8de28`（阶段 2C 人工验收通过，88/100）  
> **开发分支**：`stage-1.6-blockout`  
> **独立工程**：`dragonspine_lighting_env_v2d.blend`（Git LFS 托管，完整冻结 1.6E 地貌、寒天之钉及历史资产与预设）  
> **物理验收引擎**：原版未修改 `verify_snow_physics.py`（继续保持 **19 / 19 PASS**，`max_hover_gap = 0.0m`）  
> **当前状态**：已完成 6 项灯光/氛围/构图任务与 4 项 2C 遗留顺手优化，输出全部 10 张 1920×1080 公开渲染图与本地原作对照，**停驻等待人工美术验收**（未进入阶段 2E）。

---

## 一、六项核心任务与 2C 遗留优化完成情况

### 1. 高寒日间总体灯光系统（任务 1）
- **高寒天光（`World_Dragonspine_V2D`）**：地平线清透淡冰蓝 `(0.68, 0.78, 0.90)` → 中天高寒蓝 `(0.36, 0.52, 0.76)` → 天顶深高海拔冰蓝 `(0.18, 0.34, 0.60)`（`Strength = 0.95`），自然赋予背光雪坡与岩壁冷反射。
- **主方向光（`SUN_Alpine_Key_V2A1`）**：将冬日太阳俯仰角微降至 **`27°`**，增强至 `energy = 3.65`、柔影角 `5.5°`、微暖冬日白金 `(1.00, 0.96, 0.88)`，强力刻画山体折面体积、雪坡微起伏与拱门长影。
- **北向冷轮廓补光（`SUN_Alpine_Rim_V2D`）**：极克制 `energy = 0.36`、柔角 `24°` 淡青蓝补光，用于分离背光山脊与冰晶边缘而不冲淡主阴影。

### 2. 冷暖对比与火盆视觉焦点（任务 2 + 2C 遗留 3）
- 3 座古遗迹石质暖火盆升级至 **`900–1050W`** 暖橘点光（`(1.00, 0.45, 0.12)`, `shadow_soft_size = 0.35m`），炭火核心发光提升至 `18.0` 并配合合成器高阈值柔光（`Fog Glow`, `Threshold = 2.4`, `Strength = 0.22`，仅捕捉火盆与高光闪点，绝不过曝雪地）。
- 在白昼高寒环境下，火盆在覆雪之路、遗迹拱门基座及近旁雪松枝干上投射出清晰可读的局部暖金反射，成为视觉锚点而不破坏日景基调。

### 3. 空气透视与克制高寒氛围（任务 3–4）
- **无缝远景空气透视**：通过 Cycles 合成器 `Mist` 通道实现（`start = 52m`, `depth = 370m`, `QUADRATIC`, 最大混合权重 `0.38`, 冰川冷雾色 `(0.58, 0.70, 0.84)`），自然拉开近景 → 中景岩丘 → 远景主峰层次，同时保持 `BG2/BG3` 主峰与雪脊清晰可读（排查并移除了会在 `Mist` 通道产生矩形边界的透明寒雾面片）。
- **克制微粒飘雪**：在峡谷中近景空中布置 `155` 颗微小透光飘雪微粒（`ENV_SnowMotes_Light`, `visible_shadow = False`），轻盈捕捉冬日阳光而不掩盖任何材质细节。

### 4. 2C 遗留问题顺手精修与资产融入（任务 5–6）
1. **雪松去低模层叠感**：在保留全部 14 棵雪松精确射线落地坐标的前提下，将 3 套雪松网格升级为 **9–11 层密实错落枝簇**（增加每层枝数、随机高度错开、柔和厚雪冠与微雪凹凸），显著消除 2C 的规整伞状层叠缝隙；
2. **冰晶存在感与透光性增强**：放大英雄冰晶簇至 `1.38×`，增强深冰青折射（`Transmission = 0.80`, `Coat = 0.60`, `Roughness = 0.06`）并压低自发光至 **`0.08`**（彻底避免发光宝石感），同时为每簇冰晶新增贴地暗石板基座，在白雪上形成极佳可读性；
3. **防止中景岩壁裂纹被侧光过度放大**：将 `MAT_V2B_Rock_Mid_Left / Right` 的 `Crack_Amount` 由 `0.44` 微调至 `0.28`、`Micro_Bump` 由 `0.28` 微调至 `0.20`，使低角度侧光突出大尺度山体体积而非细碎裂纹；
4. **视线引导与 HeroShot**：新增 `CAM_2D_HeroShot`，沿前景暖火盆与遗迹拱门 → 覆雪之路 → 中景冰晶与雪松 → 远景主峰建立自然叙事引导线。

---

## 二、原版物理验收与交付文件清单

- **原版 `verify_snow_physics.py` 独立复测**（`renders/stage_2d/snow_physics_audit_v2d.json`）：
  - **19 / 19 PASS**，`whole_floating_count = 0`，`local_floating_count = 0`，`max_hover_gap_scene_m = 0.0 m`，`total_floating_regions = 0`，`total_self_intersections = 135`（冻结 1.6E 几何零漂移）。
- **工程与脚本**：`dragonspine_lighting_env_v2d.blend`（Git LFS）、`build_lighting_env_v2d.py`、`render_stage_2d.py`
- **报告与审计**：`STAGE_2D_REPORT.md`、`renders/stage_2d/snow_physics_audit_v2d.json`、`renders/stage_2d/stage_2d_lighting_metadata.json`
- **10 张 `1920×1080` 公开验收渲染图（`renders/stage_2d/`，Cycles CPU + AgX - Medium High Contrast, Exposure `-0.18`, 18–24 spp + OpenImageDenoise）**：
  1. `Stage2D_Panorama.png`
  2. `Stage2D_RefMatch_View.png`
  3. `Stage2D_Lighting_Overview.png`
  4. `Stage2D_Ruin_Brazier_Light.png`
  5. `Stage2D_ValleyRoad_Atmosphere.png`
  6. `Stage2D_LeftCliff_Atmosphere.png`
  7. `Stage2D_IceCrystal_Light.png`
  8. `Stage2D_Midground_Depth.png`
  9. `Stage2D_vs_Stage2C_Comparison.png`
  10. `Stage2D_HeroShot.png`
- **仅本地保留原作对照图（不上传 GitHub）**：`renders/stage_2d/LocalOnly_RefVsStage2D_Match.png`

---

## 三、诚实观察与后续阶段（2E / 3）展望

1. `Stage2D_Ruin_Brazier_Light.png` 近景机位刚好被前景雪松枝干部分遮挡了火盆本体，但火盆暖光在雪松与雪地上的漫反射清晰可见，且 `Stage2D_ValleyRoad_Atmosphere.png`、`Stage2D_HeroShot.png` 与 `Stage2D_RefMatch_View.png` 均完整展示了火盆本体与暖光锚点效果。
2. 寒天之钉本体、动态暴风雪粒子特效与最终多镜头序列渲染严格冻结留待后续阶段。
