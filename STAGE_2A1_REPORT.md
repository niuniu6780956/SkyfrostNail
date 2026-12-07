# 阶段 2A.1 报告：岩石材质重构与美术风格校准（Stage 2A.1）

> **基线 Commit**：`0fd598d`（阶段 2A，工程有条件通过，人工美术初评 76/100）  
> **几何基线**：`dragonspine_terrain_snow_v16_e.blend`（冻结 1.6E 几何，未改动任何顶点或拓扑）  
> **开发分支**：`stage-1.6-blockout`  
> **独立工程**：`dragonspine_terrain_material_v2a1.blend`（Git LFS 托管，完整内置 A/B/C 三套可切换材质预设）  
> **物理验收引擎**：原版未修改 `verify_snow_physics.py`（继续保持 **19 / 19 PASS**，`max_hover_gap = 0.0m`）  
> **当前状态**：已完成岩石/远景/积雪/遗迹重构及 A/B/C 三套风格同机位渲染对照，**停驻等待人工选择最终材质风格**（未自行淘汰任何方案，未进入阶段 2B）。

---

## 一、原作视觉观察 vs 自主美术设计边界（任务 1）

基于本地原作截图 `references/v6/landmarks/Snow-Covered_Path.png`（仅本地分析，不上传公共仓库）重新核对：

| 维度 | 原作实际观察（Observed） | 本阶段自主设计/技术取舍（Designed） |
|---|---|---|
| **岩石基色与明暗** | 受光岩面呈低饱和度冷灰/灰紫石板色，暗部转深蓝灰，并非高饱和纯蓝；体块明暗对比以大岩面为主 | 提供 A（冷灰蓝低饱和）、B（中性岩灰+冷蓝影）、C（偏手绘大色块）三套预设交由人工选定 |
| **岩层走向与密度** | 纹理随崖面断层倾斜分布，大块面干净概括，极少出现贯穿整山的水平平行条带 | 彻底删除周期性 `Wave BANDS/SAW` 与高倍 Z 向压缩，改用三维非周期多尺度色块 + 法线朝向明暗 |
| **积雪边缘与接触** | 厚雪边缘圆润厚实，向光呈自然洁净雪白，背光呈克制冰蓝；裸岩肩部仅有稀疏破碎薄霜 | 保持 1.6E 实体积雪几何，压低 2A 过强 SSS（`0.28->0.13~0.16`）与冰壳高光（`0.18->0.05~0.09`） |
| **阳光与阴影冷暖** | 冬日阳光呈中性偏微暖白光，阴影由冷天光染出清透蓝灰，并非整画面套蓝滤镜 | 主光由 2A 冷白 `(0.96,0.98,1.00)` 校准为中性微暖 `(1.00,0.96,0.90)`，天光负责冷影 |

---

## 二、阶段 2A 条纹与远景棋盘格成因诊断及节点修改前后对照（任务 2–3）

### 1. 实证根因分析
1. **规律性横向条纹（近中景岩壁）**：2A 中 `NG_Dragonspine_Rock_V2A` 使用了 `ShaderNodeTexWave (wave_type='BANDS', bands_direction='Z', wave_profile='SAW')` 并叠加 `Strata_Stretch = 3.8` 的垂直压缩，强行在所有崖面生成周期性水平锯齿条带。
2. **远景斑马纹与棋盘格（`GEO_Far_BG1_Escarpment` 等）**：
   - **材质侧原因**：2A 的 `MAT_DS_Rock_Far` 直接复用了带 `Wave BANDS` 的近景岩石节点组，产生大尺度水平斑马纹；同时锐利的 `Normal.Z >= 0.56` 薄霜阈值跨过平直着色三角面产生高反差格状跳变。
   - **网格法线侧定量诊断**：在 Blender 中对冻结工程 `GEO_Far_BG1_Escarpment` 执行实测：`faces = 1930`，`smooth_polys = 0`（全平直着色三角化四边形网格），跨过 `Normal.Z = 0.56` 阈值的邻接棱多达 **`322` 条**。在 2A.1 彻底移除周期条纹与硬阈值后（见 `FarRidge_Before_After.png` 右图），斑马纹与高反差跳变已完全消除，但 `BG1` 左下坡仍隐约可见由 `use_smooth = False` 低模三角网格法线引起的轻微灰阶明暗格——**实证为网格法线属性所致，本阶段严格遵守“不得未经验证擅改冻结几何”约束，未修改 `BG1` 拓扑或法线**，留待选定风格后统一评估是否对远景启用平滑着色/自动平滑。

### 2. 节点架构修改前后对比

| 模块 | 阶段 2A (`0fd598d`) | 阶段 2A.1（本次重构） |
|---|---|---|
| **岩石主纹理** | `Wave (BANDS, Z, SAW)` + `Strata_Stretch=3.8`（周期性横向条纹） | **彻底移除 `Wave` 与 Z 向压缩**；改用非周期 `Macro Noise (0.03)` + 域扭曲 `Meso Noise (0.15)` + `Normal` 朝向切面明暗 |
| **岩石裂隙** | 较高密度 `Voronoi` 覆盖较大岩面 | 稀疏宏观断层遮罩（`Macro > 0.54`）+ 极细裂隙（`0.0 -> 0.018`），仅局部出现 |
| **远景材质** | 复用近景 `NG_Dragonspine_Rock_V2A` | 独立节点组 `NG_Dragonspine_FarMountain_V2A1`（宽幅柔和大块面 + 宽区间高度/坡度积雪，零周期条纹） |
| **整体色彩与灯光** | 蓝岩 `(0.08,0.11,0.19)` × 冷光 `(0.96,0.98,1.00)` × 蓝雾（整图偏蓝） | 降饱和冷灰/中性岩灰 × 中性微暖主光 `(1.00,0.96,0.90)` × 清冷天光阴影 × 淡灰蓝轻雾（上限 `0.26`） |
| **积雪材质** | `SSS_Weight=0.28`, `Ice_Glaze=0.18`（偏滑偏蓝） | `SSS_Weight=0.13~0.16`, `SSS_Scale=0.06`, `Ice_Glaze=0.05~0.09`，洁净雪白 + 清晰压实路雪分化 |
| **遗迹石材** | 规则 `Brick Texture` 砖缝 + `Voronoi` 裂纹 | 移除规则砖缝与网格裂纹；改用域扭曲有机石块风化色差 + 纵向水痕风化 + `AO` 暗槽 + 边缘磨损 |

---

## 三、三套可切换材质风格预设参数表（任务 7）

三套预设均以 `use_fake_user = True` 完整保存在 `dragonspine_terrain_material_v2a1.blend` 中（可随时通过 `apply_style_preset("StyleA" | "StyleB" | "StyleC")` 一键切换），并在**完全相同的真实峡谷场景、相机（`CAM_RefMatch`）、灯光与曝光（`AgX`, `Exposure = -0.15`）**下渲染对照：

| 预设方案 | 核心风格定位 | 主岩基色 (`Color_Mid_Rock`) | 受光/矿脉色 (`Light` / `Warm`) | `Facet_Contrast` / `Bump` / `Micro` | 视觉特征小结 |
|---|---|---|---|---|---|
| **Style A** | 冷灰蓝风格化岩石，低饱和度，强调结构 | `(0.118, 0.135, 0.172)` | `(0.210, 0.232, 0.272)` / `(0.172, 0.178, 0.198)` | `0.44` / `0.54` / `0.34` | 最贴近原作清冷石板蓝灰调，同时较 2A 大幅降饱和、结构切面利落 |
| **Style B** | 中性岩灰与冷蓝阴影结合，强调自然冷暖变化 | `(0.148, 0.150, 0.158)` | `(0.252, 0.250, 0.252)` / `(0.232, 0.214, 0.196)` | `0.36` / `0.46` / `0.34` | 暖阳受光中性灰与冷天光冰蓝阴影冷暖对比最自然，层次最丰富 |
| **Style C** | 偏游戏手绘质感，强化大色块与清晰岩面 | `(0.138, 0.152, 0.184)` | `(0.245, 0.262, 0.295)` / `(0.205, 0.200, 0.212)` | `0.62` / `0.24` / `0.14` | 弱化程序化细碎凹凸，突出大色块与游戏风格化干净体块 |

---

## 四、原版物理验收与交付清单

- **原版 `verify_snow_physics.py` 独立复测**（`renders/stage_2a1/snow_physics_audit_v2a1.json`）：
  - **19 / 19 PASS**，`whole_floating_count = 0`，`local_floating_count = 0`，`max_hover_gap_scene_m = 0.0 m`，`total_floating_regions = 0`，`total_self_intersections = 135`（零几何漂移）。
- **交付文件**：
  - 工程与脚本：`dragonspine_terrain_material_v2a1.blend`（Git LFS）、`build_terrain_material_v2a1.py`、`render_stage_2a1.py`
  - 报告与审计：`STAGE_2A1_REPORT.md`、`renders/stage_2a1/snow_physics_audit_v2a1.json`、`renders/stage_2a1/stage_2a1_presets_metadata.json`
  - **9 张 `1920×1080` 公开渲染图（`renders/stage_2a1/`）**：
    1. `Style_A.png`
    2. `Style_B.png`
    3. `Style_C.png`
    4. `Style_ABC_Comparison.png`
    5. `Rock_Before_After.png`
    6. `FarRidge_Before_After.png`
    7. `SnowRock_Interface.png`
    8. `Ruin_Material.png`
    9. `Snow_Material.png`

---

## 五、已知问题与待人工决策事项

1. **远景 `BG1` 平直着色网格法线**：经实测确认左下坡隐约残留的轻微灰阶方块源于 `GEO_Far_BG1_Escarpment` 的 `use_smooth = False` 低模三角法线（非材质问题）；待人工选定最终风格后，如允许仅调整远景平滑着色（不改顶点拓扑），可彻底消除。
2. **岩雪交界特写中的几何贴合边缘**：中景岩丘极陡侧边因 1.6E 白模三角面跨度较大，近距特写可见清晰多边形切边，属于白模网格密度边界，留待后续资产精修阶段处理。
3. **待人工选定风格**：请从 `Style_A`、`Style_B`、`Style_C`（或组合微调方向）中确认最终龙脊雪山材质方向，确认后再进入下一阶段。
