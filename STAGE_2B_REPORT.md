# 阶段 2B 报告：全场景材质精修与环境表面细节（Stage 2B）

> **基线 Commit**：`20fde4d`（阶段 2A.1，82/100 有条件通过，确定 **Style C 主方向 + 吸收 Style B 自然冷暖关系**）  
> **开发分支**：`stage-1.6-blockout`  
> **独立工程**：`dragonspine_terrain_material_v2b.blend`（Git LFS 托管，完整保留 A/B/C 材质预设与冻结 1.6E 几何）  
> **物理验收引擎**：原版未修改 `verify_snow_physics.py`（继续保持 **19 / 19 PASS**，`max_hover_gap = 0.0m`）  
> **当前状态**：已完成 7 项材质精修与表面细节任务、全部 10 张 1920×1080 真实渲染图（重点特写 64 采样）及本地原作同机位对照，**停驻等待人工美术验收**（未进入阶段 2C）。

---

## 一、七项执行任务完成情况

### 1. 主景岩石材质精修（解决 2A.1 过度平滑问题）
- **节点组**：`NG_Dragonspine_Rock_V2B`（保留零周期性 `Wave BANDS` 架构，绝不回退横纹/斑马纹/棋盘格）。
- **核心升级**：
  - **两级链式法线凹凸**：中尺度断裂岩板与裂隙（`Meso_Bump = 0.60~0.68`, `Distance = 0.22`）串联微尺度风化碎石颗粒（`Micro_Bump = 0.28~0.40`, `Distance = 0.05`），彻底消除 2A.1 灰色塑料/白模平滑感；
  - **三类岩面分化**：通过 `Smooth F1` 岩板、`Multifractal Noise` 侵蚀面与法线朝向切面区分**断裂面（暗冷灰、较低粗糙度 `0.58`）**、**普通岩面（中性冷灰）**与**侵蚀风化面（浅灰/微暖矿脉、哑光粗糙度 `0.88`）**；
  - **按地质走向分配纹理**：左山体（`Dip_Rot_Y = 26°, Z = 34°`）与右山体（`Dip_Rot_Y = -24°, Z = -32°`）分别匹配各自实际断层倾角。

### 2. 近 / 中 / 远景三级材质层级
不再使用同一套参数覆盖全部山体：
- **近景（`MAT_V2B_Rock_Near`）**：应用于 `GEO_FG_Perched_Ledge`、左右近景岩台与冻树岩片（`Plate_Scale = 0.14`, `Micro_Scale = 3.0`, `Meso_Bump = 0.68`, `Micro_Bump = 0.40`, `Crack_Amount = 0.56`），强调清晰裂隙与风化质感；
- **中景（`MAT_V2B_Rock_Mid_Left` / `MAT_V2B_Rock_Mid_Right`）**：应用于左右主山体与中景岩丘（`Plate_Scale = 0.085`, `Micro_Scale = 2.0`, `Meso_Bump = 0.60`, `Micro_Bump = 0.28`），强化主岩层结构与冷暖变化；
- **远景（`MAT_V2B_Rock_Far` via `NG_Dragonspine_FarMountain_V2B`）**：应用于 `BG1/BG2/BG3` 与远景岩体（`Bump = 0.14`，零高频噪声），突出山体大轮廓、岩面明暗与积雪覆盖关系。

### 3. 雪地材质精修（`NG_Dragonspine_Snow_V2B` -> `MAT_V2B_Snow_Thick`）
- 增强风吹雪纹（Sastrugi `Bump = 0.36`）与微晶粗糙度起伏（`0.48–0.74`），避免均匀白色平面；
- 引入 `Ambient Occlusion (1.4m)` 冰川冷蓝接触阴影，强化 19 组实体积雪边缘厚度感与落地接触层次；
- 保持克制 `BURLEY` 次表面散射（`SSS_Weight = 0.14, Scale = 0.06`）与洁净雪面观感。

### 4. 谷底「覆雪之路」道路材质（`NG_Dragonspine_ValleyRoad_V2B` -> `MAT_V2B_ValleyRoad`）
- 重点参考原作 `Snow-Covered_Path.png`：沿谷底自然曲折中线（经低频噪声剧烈扭曲，绝无现代道路直边或规则车辙）构建三级渐变：
  - **路心不规则露土与碎石**：冷褐灰冻土（`0.145, 0.138, 0.114`）叠加 `Voronoi` 冷石板碎石凹凸（`Bump = 0.65`, `Roughness = 0.88`，并自动屏蔽 SSS）；
  - **过渡压实雪路**：不规则压实雪面（`Roughness = 0.48`）；
  - **两侧厚雪渐变**：自然过渡至洁白松软路侧雪坡（`Roughness = 0.64`），完整保持道路曲折关系与 `1.75m` 通行尺度。

### 5. 古代遗迹石材精修（`NG_Dragonspine_RuinStone_V2B` -> `MAT_V2B_Ruin_Ancient`）
- 增加**柱脚低温湿痕**（世界高度 `Z < 16.4m` 处加深暗石并降低粗糙度 `-0.26`）；
- 增加**背阴凹槽细微苔霜**（`AO × 纵向水痕` 驱动的低饱和灰绿苔霜 `(0.082, 0.105, 0.088)`）；
- 增加**域扭曲不规则石块裂纹**、**强烈倒角边缘磨损（`Wear_Strength = 0.72`）**及顶部水平檐口碎雪残留，彻底消除均匀灰块与现代水泥感。

### 6. 全场景色彩统一与原作同机位对照
- 以 **Style C（原神式大色块）+ Style B（中性暖受光 + 冷蓝阴影）** 统一全场景色彩体系；
- 本地生成 `renders/stage_2b/LocalOnly_RefVsStage2B_Match.png`（不上传 GitHub）与原作 `Snow-Covered_Path.png` 同机位核对，确认岩石冷暖、覆雪之路、遗迹暗石与整体辨识度持续向原作收敛。

---

## 二、渲染设置与原版物理验收结果

- **渲染引擎与色彩管理**：Cycles CPU，`1920×1080`，`AgX - Medium High Contrast`，`Exposure = -0.15`，`OpenImageDenoise`，`max_bounces = 4`（`diffuse = 2, glossy = 1`）。
- **采样设置**：
  - **5 张重点特写（`64 spp`）**：`Stage2B_Rock_Closeup.png`、`Stage2B_Snow_Closeup.png`、`Stage2B_SnowRock_Interface.png`、`Stage2B_ValleyRoad.png`、`Stage2B_Ruin_Closeup.png`（`adaptive_threshold = 0.025`，噪声干净无涂抹）；
  - **4 张全景/中景（`32 spp`）**：`Stage2B_Panorama.png`、`Stage2B_RefMatch_View.png`、`Stage2B_LeftMountain.png`、`Stage2B_RightMountain.png`。
- **原版 `verify_snow_physics.py` 独立复测**（`renders/stage_2b/snow_physics_audit_v2b.json`）：
  - **19 / 19 PASS**，`whole_floating_count = 0`，`local_floating_count = 0`，`max_hover_gap_scene_m = 0.0 m`，`total_floating_regions = 0`，`total_self_intersections = 135`（冻结 1.6E 几何零漂移）。

---

## 三、交付文件清单

- **工程与脚本**：`dragonspine_terrain_material_v2b.blend`（Git LFS，完整保留 A/B/C 预设）、`build_terrain_material_v2b.py`、`render_stage_2b.py`
- **报告与审计**：`STAGE_2B_REPORT.md`、`renders/stage_2b/snow_physics_audit_v2b.json`、`renders/stage_2b/stage_2b_material_metadata.json`
- **10 张 `1920×1080` 公开验收图（`renders/stage_2b/`）**：
  1. `Stage2B_Panorama.png`
  2. `Stage2B_RefMatch_View.png`
  3. `Stage2B_LeftMountain.png`
  4. `Stage2B_RightMountain.png`
  5. `Stage2B_Rock_Closeup.png`（64 spp）
  6. `Stage2B_Snow_Closeup.png`（64 spp）
  7. `Stage2B_SnowRock_Interface.png`（64 spp）
  8. `Stage2B_ValleyRoad.png`（64 spp）
  9. `Stage2B_Ruin_Closeup.png`（64 spp）
  10. `Stage2B_vs_Stage2A1_Comparison.png`
- **仅本地保留原作对照图（不上传 GitHub）**：`renders/stage_2b/LocalOnly_RefVsStage2B_Match.png`

---

## 四、诚实已知问题与下一阶段建议

1. **左侧岩壁近距特写中的局部 Voronoi 裂隙闭环**：在 `Stage2B_Rock_Closeup.png` 与 `Stage2B_LeftMountain.png` 近距离视角下，局部中尺度 `Voronoi DISTANCE_TO_EDGE` 裂隙在少数大块面上仍隐约可见闭合多边形轮廓；后续可在不引入周期条纹前提下改用各向异性折线噪波（Ridged Multifractal）替代 Voronoi 裂隙以进一步自然化。
2. **右侧近景小岩块尖锐低模棱边**：`Stage2B_RightMountain.png` 右下角几块 1.6C 英雄岩体因保留原网格锐角（未做平滑细分），近看棱角较硬，属冻结几何边界。
3. **植被、火盆光源与飘雪粒子**：严格遵守本阶段边界未引入，留待后续阶段（2C/3）统一制作。
