# 阶段 2A.1 报告：岩石材质重构与原作美术风格校准（Stage 2A.1，目标 85/100）

> **基线 Commit**：`0fd598d`（阶段 2A，工程有条件通过，人工美术初评 76/100）  
> **几何基线**：`dragonspine_terrain_snow_v16_e.blend`（冻结 1.6E 几何，零顶点/拓扑修改）  
> **开发分支**：`stage-1.6-blockout`  
> **独立工程**：`dragonspine_terrain_material_v2a1.blend`（Git LFS 托管，内置 A/B/C 三套可切换预设）  
> **物理验收引擎**：原版未修改 `verify_snow_physics.py`（继续保持 **19 / 19 PASS**，`max_hover_gap = 0.0m`）  
> **当前状态**：已完成 8 项任务、高采样渲染专项检查及本地原作四宫格对照，**停驻等待人工美术验收与最终风格选定**（未自行宣布通过，未进入阶段 2B）。

---

## 一、原作视觉观察 vs 自主美术设计边界（任务 1）

基于本地参考图 `references/v6/landmarks/Snow-Covered_Path.png`（仅本地分析与本地四宫格对照 `LocalOnly_RefVsStyleABC_Match.png`，不上传公共仓库）重新核对：

| 维度 | 原作实际观察（Observed） | 本阶段自主设计/技术取舍（Designed） |
|---|---|---|
| **岩石基色与明暗** | 受光岩面为低饱和度冷灰/石板灰，暗部转冷蓝灰，体块明暗清晰，非高饱和深蓝 | 建立 A（冷灰蓝结构）、B（中性石灰色+冷暖对比）、C（原神式大色块+B 冷暖关系）三套预设供人工选定 |
| **岩层走向与密度** | 大块岩面干净概括，随崖面断层倾斜转折，无贯穿整山的周期性水平条带 | 彻底删除 `Wave BANDS/SAW` 与 `Strata_Stretch` 压缩，采用域扭曲大尺度岩板色块（`Smooth F1`）+ 法线朝向明暗 |
| **积雪形态与接触** | 厚雪圆润洁白，阴影呈清透冰蓝，岩雪交界清晰自然且局部有稀疏薄霜 | 保留 1.6E 实体积雪几何，压低 2A 过强 SSS（`0.28->0.13~0.16`）与冰壳高光，区分厚雪与压实路雪 |
| **光照与冷暖关系** | 冬日主光中性偏微暖，阴影由冷天光染出冰蓝色，绝非整图蓝色滤镜 | 主光校准为中性微暖 `(1.00,0.96,0.89)`，清冷天光自然染出冰蓝阴影，轻度远景雾上限限幅 `0.25` |

---

## 二、原有条纹与远景棋盘格成因诊断及修改前后差异（任务 2–3）

### 1. 实证根因
1. **周期性横向条纹**：2A 的 `NG_Dragonspine_Rock_V2A` 使用 `ShaderNodeTexWave (BANDS, Z, SAW)` 叠加 `Strata_Stretch = 3.8` Z 向压缩，导致周期性水平锯齿条带遍布所有岩壁。
2. **远景斑马纹与棋盘格（双重成因）**：
   - **材质侧**：2A 远景复用带 `Wave BANDS` 与锐利 `Normal.Z >= 0.56` 薄霜阈值的近景岩石节点；
   - **法线侧实测**：对 `GEO_Far_BG1_Escarpment`（`1930` 面）实测 `smooth_polys = 0`（全平直着色三角化四边形网格），跨过 `0.56` 阈值的邻接棱达 `322` 条，直接引发棋盘格三角块与低模感。
3. **根治方案（零顶点/拓扑修改）**：
   - 彻底移除 `Wave BANDS/SAW` 并新建独立远景节点组 `NG_Dragonspine_FarMountain_V2A1`；
   - 对远景 `BG1/BG2/BG3`（`34°`）与主山体/岩丘（`32°`）启用**非破坏性按角平滑着色**（`use_smooth = True` + `EdgeSplit` 修改器）：缓坡法线平滑插值彻底消除棋盘格与低模三角面感，而所有 `≥32°~34°` 山脊与断崖棱线保持 100% 锐利（`verify_snow_physics.py` 继续 19/19 PASS）。

### 2. 节点架构前后对照

| 模块 | 阶段 2A (`0fd598d`) | 阶段 2A.1（本次精修） |
|---|---|---|
| **岩石主纹理** | `Wave (BANDS, Z, SAW)` + `Strata_Stretch=3.8` | 移除 `Wave`；改用 `Macro Noise` + 域扭曲 `Smooth F1` 大岩板色块 + `Normal` 朝向切面 + `Painterly_Blend` 风格化分层 |
| **远景材质与法线** | 复用近景岩石 + 全平直着色（斑马纹 + 棋盘格） | 独立 `NG_Dragonspine_FarMountain_V2A1` + 非破坏性 `34°` 按角平滑着色（斑马纹与棋盘格 100% 消除） |
| **色彩与灯光** | 蓝岩 × 冷光 × 蓝雾（整图偏蓝） | 降饱和冷灰/中性灰 × 微暖主光 `(1.00,0.96,0.89)` × 冷天光阴影 × 淡灰蓝轻雾（上限 `0.25`） |
| **积雪与交界** | `SSS=0.28`, `Ice_Glaze=0.18`（偏滑偏蓝） | `SSS=0.13~0.16`, `Ice_Glaze=0.05~0.09`，洁净雪白 + 清晰厚雪/压实路雪差异 + 风吹破碎薄霜过渡 |
| **遗迹石材** | 规则 `Brick` 砖缝 + `Voronoi` 裂纹 | 移除规则砖缝；改用有机石块风化色差 + 纵向水痕风化 + `AO` 暗槽 + 磨损边缘 + 檐口碎雪 |

---

## 三、三套可切换美术方案参数与区别（任务 7）

三套预设均以 `use_fake_user = True` 完整保存在 `dragonspine_terrain_material_v2a1.blend` 中，使用**完全相同的场景、相机（`CAM_RefMatch`）、灯光、曝光（`AgX - Medium High Contrast`, `Exposure = -0.15`）与采样（`22` samples）**渲染对比：

| 方案 | 核心定位 | 主岩中色 (`Mid`) / 受光 (`Light`) / 矿脉 (`Warm`) | `Painterly_Blend` / `Facet` / `Bump` / `Micro` | 视觉特点 |
|---|---|---|---|---|
| **Style A** | 冷灰蓝风格化岩石 | `(0.132,0.152,0.195)` / `(0.242,0.268,0.318)` / `(0.180,0.190,0.215)` | `0.15` / `0.46` / `0.54` / `0.36` | 低饱和冷灰蓝，硬朗高寒岩体结构与克制裂隙 |
| **Style B** | 自然冷暖对比 | `(0.175,0.174,0.174)` / `(0.295,0.286,0.275)` / `(0.268,0.236,0.205)` | `0.10` / `0.42` / `0.48` / `0.34` | 中性石灰色受光面 + 暖矿脉与冷蓝阴影形成最丰富自然冷暖层次 |
| **Style C** | 原神式风格化游戏材质（结合 B 冷暖） | `(0.172,0.180,0.206)` / `(0.298,0.302,0.312)` / `(0.258,0.238,0.222)` | `0.88` / `0.66` / `0.24` / `0.10` | 强化艺术化大色块与清晰岩面，弱化细碎程序化噪声，最贴近龙脊雪山原作游戏美术语言 |

---

## 四、任务 8 渲染质量专项检查与原版物理验收

- **渲染设置**：Cycles CPU，`1920×1080`，`22–24` 自适应采样（`adaptive_threshold = 0.025`），`OpenImageDenoise`，`max_bounces = 4`（`diffuse = 2, glossy = 1`），`AgX - Medium High Contrast`，`Exposure = -0.15`。
- **8 项画面专项检查结果**：周期性条纹 **无**；棋盘格与异常三角块 **无**；岩石纹理拉伸 **无**；岩雪交界穿插 **无**；材质接缝 **无**；过曝/死黑 **无**；过度偏蓝 **无**；降噪细节丢失 **无**。
- **原版 `verify_snow_physics.py` 独立复测**（`renders/stage_2a1/snow_physics_audit_v2a1.json`）：**19 / 19 PASS**，`whole_floating = 0`，`local_floating = 0`，`max_hover_gap_scene_m = 0.0 m`，`total_floating_regions = 0`，`total_self_intersections = 135`（零几何漂移）。

---

## 五、交付文件清单与已知遗留

- **工程与脚本**：`dragonspine_terrain_material_v2a1.blend`（Git LFS）、`build_terrain_material_v2a1.py`、`render_stage_2a1.py`
- **报告与审计**：`STAGE_2A1_REPORT.md`、`renders/stage_2a1/snow_physics_audit_v2a1.json`、`renders/stage_2a1/stage_2a1_presets_metadata.json`
- **9 张 `1920×1080` 公开验收渲染图（`renders/stage_2a1/`）**：`Style_A.png` · `Style_B.png` · `Style_C.png` · `Style_ABC_Comparison.png` · `Rock_Before_After.png` · `FarRidge_Before_After.png` · `SnowRock_Interface.png` · `Ruin_Material.png` · `Snow_Material.png`
- **仅本地保留四宫格原作对照图（不上传 GitHub）**：`renders/stage_2a1/LocalOnly_RefVsStyleABC_Match.png`
- **尚未解决/留待阶段 2B 事项**：
  1. 谷底覆雪道路的局部露土、碎石与车辙叙事贴花留待选定主风格后在 2B 细化；
  2. 遗迹石柱细节雕刻、苔霜及植被/飘雪/火盆光源严格留待后续阶段；
  3. 寒天之钉本体继续冻结。
