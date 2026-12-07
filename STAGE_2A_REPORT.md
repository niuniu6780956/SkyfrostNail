# 阶段 2A 报告：龙脊雪山材质样板与基础环境美术（Stage 2A）

> **基线 Commit**：`d24a690`（阶段 1.6E 白模 82/100 有条件通过，白模阶段正式结束）  
> **开发分支**：`stage-1.6-blockout`  
> **独立工程**：`dragonspine_terrain_material_v2a.blend`（Git LFS 托管，未覆盖任何历史版本）  
> **物理验收引擎**：原版未修改 `verify_snow_physics.py`（继续保持 **19 / 19 PASS**，`max_hover_gap = 0.0m`）  
> **当前状态**：已完成 3 套可复用材质节点组、高寒基础灯光环境、统一材质样板台及全部 8 张 1080p 渲染图，**停驻等待人工美术验收**（未进入阶段 2B）。

---

## 一、材质节点组架构与可调参数清单

本阶段所有材质均在 `build_terrain_material_v2a.py` 中以**独立可复用 Shader Node Group** 形式构建，暴露全部核心美术参数供后续人工微调；**零外部贴图依赖（`external_textures_count = 0`）**，无缺失贴图风险，无未经授权的第三方付费或版权素材。

### 1. 岩石与岩雪交界节点组：`NG_Dragonspine_Rock_V2A`
- **映射方式**：世界坐标（`Geometry -> Position`）经断层倾角旋转与各向异性拉伸（`Strata_Stretch = 3.8`），再叠加中频**域扭曲（Domain Warping）**，彻底消除普通程序化纹理的重复感与 Voronoi 网格感。
- **分层纹理结构**：
  - **大尺度（Macro）**：`Noise (Scale=0.025)` 驱动冷石板蓝灰与局部微暖矿脉（`Color_Mineral_Warm`）过渡；
  - **中尺度（Meso）**：域扭曲 `Wave (BANDS, Z, SAW)` + `Noise (Detail=7)` 生成沿地质走向延伸的风格化写实岩层条带，叠加经宏观噪声遮罩的**局部选择性细裂隙（Hairline Voronoi `0.0 -> 0.024`）**；
  - **小尺度与风化区分**：`Ambient Occlusion (dist=2.6m)` 加深裂隙暗部，`Pointiness` 适度提亮断裂棱线，`Roughness` 围绕 `0.78` 做 `±0.13` 破面（`Metallic = 0.0`，`Specular IOR Level = 0.36`，零塑料感）；
  - **岩雪交界分支（任务 4）**：以 `Normal.Z` 配合中频噪声破开阈值（`Frost_Slope_Min = 0.60`）并扣除裂隙深度（`0.72`），在裸岩向阳肩部叠加薄霜与碎雪残留，**保留底层岩层断裂清晰穿透，无统一白描边、无大面积糊化**。
- **场景实例**：
  - `MAT_DS_Rock_Primary`（主景左右山体、中景岩丘及近景岩块：`Texture_Scale = 0.085, Frost_Amount = 0.56, Bump = 0.58`）
  - `MAT_DS_Rock_Far`（远景 `BG1/BG2/BG3`：`Texture_Scale = 0.032`，更清浅的冷蓝灰基底以配合远景空气透视）

### 2. 实体积雪节点组：`NG_Dragonspine_Snow_V2A`
- **核心结构**：沿龙脊雪山主导风向（`40°`）各向异性拉伸的 `Noise` 生成风吹雪纹（Sastrugi），叠加微尺度 `Voronoi (Scale=18.0)` 模拟雪粒粗糙度微起伏（`0.42–0.70`）；采用 `BURLEY` 次表面散射（`SSS_Weight = 0.28, SSS_Scale = 0.12m, Radius = (0.38, 0.68, 1.00)`）呈现克制的冰蓝边缘透光；迎风波峰以 `Coat Weight (0.16–0.22)` + `Coat Roughness (0.22)` 表现局部薄冻冰壳。
- **场景实例**：
  - `MAT_DS_Snow_Volumetric`（19 组冻结实体积雪几何：`Compacted_Factor = 0.0, Roughness_Base = 0.56`）
  - `MAT_DS_Snow_ValleyRoad`（谷底覆雪通行道路：`Compacted_Factor = 0.58, Roughness_Base = 0.48`，呈现压实雪面微冷滑感与道路可辨识度）

### 3. 古代遗迹石材节点组：`NG_Dragonspine_RuinStone_V2A`
- **核心结构**：比山岩更深沉的冷炭蓝灰古石板基底（`Color_Stone_Dark/Mid`），以世界坐标投影 `Brick Texture` 赋予相邻石块自然色差与灰缝凹凸；`Ambient Occlusion (dist=1.4m)` 与局部裂缝 `Voronoi` 强化风化暗槽；`Pointiness` 提亮石块倒角磨损边缘；仅在 `Normal.Z > 0.72` 水平线脚处叠加破碎积雪残留，彻底避免现代水泥建筑观感。
- **场景实例**：`MAT_DS_Ruin_Ancient`（应用于 `PH_Ruin_Archway`、`PH_Upper_Steps`、`PH_Frostbearing_Tree_Site`）。

---

## 二、高寒基础灯光环境与渲染设置

- **天光环境（World）**：程序化高寒渐变冷蓝天光（地平线淡冰蓝 `#B8CDE5` → 天顶冷灰蓝 `#6B8FB8`，`Strength = 0.92`），自然赋予雪地背光面冰川蓝阴影。
- **主方向光（`SUN_Alpine_Key`）**：柔边冬日斜射主光（`energy = 2.85`，`angle = 7.5°`，微冷白 `(0.96, 0.98, 1.00)`，俯仰 `31°`），侧掠断崖与拱门刻画清晰体积与长影。
- **轻度远景空气透视**：通过 Cycles 合成器 `Mist` 通道实现（`start = 72m, depth = 380m, QUADRATIC`，最大混合权重严格限幅于 `0.34`，冷雾色 `(0.48, 0.60, 0.76)`），仅柔和拉开远景 `BG1/BG2/BG3` 层次，近中景零雾遮挡。
- **色彩管理与渲染参数**：Cycles CPU，`AgX` + `AgX - Medium High Contrast`，`Exposure = -0.10`，`1920×1080`，`16–20` 自适应采样（`adaptive_threshold = 0.03`）+ `OpenImageDenoise`，`max_bounces = 4`（`diffuse = 2, glossy = 1`）。

---

## 三、物理验收与 135 对自交候选面复核

1. **原版 `verify_snow_physics.py` 独立复测**（结果见 `renders/stage_2a/snow_physics_audit_v2a.json`）：
   - **19 / 19 PASS**，`whole_floating_count = 0`，`local_floating_count = 0`，`max_hover_gap_scene_m = 0.0 m`，`total_floating_regions = 0`，`total_self_intersections = 135`（与 1.6E 完全一致，零几何漂移）。
2. **135 对自交候选面实拍核查**：在全景、原作匹配视角、岩石特写及岩雪交界特写中逐图检查 `SNOW_A_LeftMassif_Shoulders`（85 对）与 `SNOW_E_MidOutcrop_Main`（50 对）区域，未出现可见破面或着色黑斑，因此严格遵守冻结约束未改动任何白模几何。

---

## 四、交付文件清单

- **Blender 工程与脚本**：`dragonspine_terrain_material_v2a.blend`（Git LFS）、`build_terrain_material_v2a.py`、`render_stage_2a.py`
- **文档与审计**：`STAGE_2A_ART_DIRECTION.md`、`STAGE_2A_REPORT.md`、`renders/stage_2a/snow_physics_audit_v2a.json`、`renders/stage_2a/stage_2a_material_metadata.json`
- **8 张 `1920×1080` 公开渲染图（`renders/stage_2a/`，零版权素材）**：
  1. `Stage2A_Panorama.png`（整体材质预览）
  2. `Stage2A_RefMatch_View.png`（原作匹配视角）
  3. `Stage2A_Rock_Material.png`（岩石材质特写）
  4. `Stage2A_Snow_Material.png`（积雪材质特写）
  5. `Stage2A_SnowRock_Interface.png`（岩雪交界特写）
  6. `Stage2A_Ruin_Material.png`（遗迹石材特写）
  7. `Stage2A_Material_Showcase.png`（4 材质统一样板展示）
  8. `Stage2A_vs_Stage16E_Comparison.png`（1.6E 白模与 2A 材质同机位对比）
- **仅本地评审对照图（已 `.gitignore`，不上传公共仓库）**：`renders/stage_2a/LocalOnly_RefVsStage2A_Match.png`

---

## 五、已知局限与阶段 2B 优化方向

1. **远景 `BG1` 网格低模棱面**：在强冷暖岩层条带下，`GEO_Far_BG1_Escarpment` 前坡仍隐约可见大尺度三角面切折，阶段 2B 可在不改变主轮廓前提下适度细化远景法线平滑或局部细分。
2. **谷底覆雪道路细节**：当前道路仅以压实雪粗糙度/微色差区分；阶段 2B 可叠加沿路中线分布的局部露土、冻草碎石痕迹与车辙压痕遮罩，进一步贴近原作「覆雪之路」路面叙事。
3. **遗迹石材进阶风化**：当前为第一版基础古石材样板，阶段 2B 可按区域细化柱脚苔霜、古老浮雕纹样贴花及局部崩裂碎石着色。
4. **寒天之钉与植被/氛围**：本阶段严格冻结寒天之钉本体，未引入雪松、枯枝、火盆光源与飘雪粒子，留待阶段 2B/3 统筹推进。
