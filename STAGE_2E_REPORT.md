# 阶段 2E 报告：核心资产升级、动态风雪与寒天之钉场景整合

- **仓库**：`niuniu6780956/SkyfrostNail`
- **分支**：`stage-1.6-blockout`
- **基线提交**：`6d89f57`（`dragonspine_lighting_env_v2d.blend`，阶段 2D 灯光专项通过、整体美术初评 81/100）
- **输出工程**：`dragonspine_final_env_v2e.blend`（Git LFS）
- **构建与渲染脚本**：`build_final_env_v2e.py`、`render_stage_2e.py`
- **雪层物理校验（原版 `verify_snow_physics.py`）**：**19/19 PASS**（`max_hover_gap = 0.0m`，`total_floating_regions = 0`，报告见 `renders/stage_2e/snow_physics_audit_v2e.json`）
- **重构资产独立接地审计**：**37/37 PASS**（0 处悬空，报告见 `renders/stage_2e/asset_grounding_audit_v2e.json`）

---

## 一、核心任务完成情况

### 1. 雪松资产彻底重构（最高优先级）
- **问题根治**：彻底摒弃阶段 2C/2D 的菱形纸片与层叠瓦片结构。
- **技术方案**：
  - 程序化绘制 512×512 羽毛状冰霜松针 RGBA 贴图（`textures_v2e/TEX_V2E_PineFrond_RGBA.png`，已打包进 `.blend`），并在 Cycles 中采用二值硬切 Alpha 裁剪与自然冷暖微调。
  - 建立自然弯曲且根部下沉 `-0.90m` 接地的树干、3D 下垂主枝与次级分叉枝条。
  - 先完成单棵样板特写内部质检，发现初代枝上积雪球略呈孤立“蘑菇帽”感，随后重构为**沿弯曲枝干自然包裹收尖的凹底雪冠层（`add_branch_snow_drape`）**，消除贴片感与硬边。
  - 制作 3 种剪影差异明显的近景 Hero 变体（高耸尖塔型 `TallSpire`、宽冠高山型 `BroadAlpine`、迎风倾斜型 `WindSwept`）与 1 种远景轻量化变体（`FarLOD`），全场景替换 14 棵雪松，并微调 `ENV_Pine_01` 避开覆雪之路与寒天之钉主视线。
- **验收图**：`renders/stage_2e/Stage2E_Pine_Before_After.png`、`renders/stage_2e/Stage2E_Pine_Closeup.png`。

### 2. 枯树与小型环境资产精修
- **枯树去接缝**：6 棵枯树（`ENV_DeadTree_01..06`）全部重构为连续无缝曲线管体（`add_tube_bm`），彻底消除圆柱分段接缝，增加自然分叉、折断细枝与枝干积雪边缘。
- **细微地面点缀**：沿覆雪之路与雪坡边缘增补 8 处冰霜枯草丛（`ENV_V2E_FrostGrass_01..08`）与 3 根半埋风化倒木（`ENV_V2E_FallenLog_01..03`），全部通过射线检测贴地嵌入，克制不杂乱。
- **白模比例假人隐藏**：将遗留的白模比例假人 `REF_Human_175cm` 设为 `hide_render = True`，避免在最终场景画面中穿帮。

### 3. 冰晶资产重构与去托盘化
- **移除独立托盘**：删除全部 6 个独立石台底座（`ENV_IceCrystal_01..06_RockBase`）。
- **自然嵌入与不规则断裂造型**：重建 3 种不规则多棱面斜向冰晶簇（5~7 边不对称横截面、斜切断裂尖端、底部深埋 `-0.55m` 嵌入雪坡与岩缝），消除机械六棱柱与塑料宝石感。
- **冰体材质校准**：`MAT_V2C_IceCrystal` 采用物理水冰折射率 `IOR = 1.31`、内部冰裂纹噪波调制粗糙度（`0.06..0.26`）、Fresnel 冷白边缘高光与克制自发光（`0.035`），杜绝霓虹发光感。
- **验收图**：`renders/stage_2e/Stage2E_Ice_Closeup.png`。

### 4. 高寒天空与大气层次升级
- 在 `World_Dragonspine_V2D` 世界着色器中建立分层高海拔雪山天空：深邃高空天顶蓝 → 清冽冷调中天 → 略带暖散射的高寒地平线。
- 采用上半球穹顶透视投影（`Z > 0.04`）生成程序化高层卷云与积云（暖白受光云顶 + 冷灰蓝云底），不使用透明卡片网格，确保远景山脊轮廓锐利且无 Cycles `Mist` 灰框穿帮。
- **验收图**：`renders/stage_2e/Stage2E_Sky_Atmosphere.png`。

### 5. 动态风雪系统与三档可切换预设
- 移除阶段 2D 静态雪点 `ENV_SnowMotes_Light`，新建独立可开关集合 `15_Stage2E_DynamicWeather`。
- **分层风雪结构**：近景雪花（`FX_Snow_Near_*`）、中景雪花（`FX_Snow_Mid_*`）、远景高空雪幕（`FX_Snow_Far_*`）、贴地吹雪丝（`FX_Snow_Spindrift`）及强风雪专属阵风层（`FX_Snow_BlizzardGust`），统一受盛行高山风向 `(-0.26, -0.18, -0.22) m/frame` + 正弦湍流驱动，配合 `use_motion_blur = True` 形成自然风雪运动拖尾。
- **三档预设**：通过 `apply_weather_preset()` 支持一键切换 `LightSnow`（轻雪）、`NormalWindSnow`（普通风雪，默认）与 `StrongWindSnow`（较强风雪），所有风雪对象独立可隐藏/调节。
- **验收图与动态视频**：`renders/stage_2e/Stage2E_Weather_Comparison.png`、`renders/stage_2e/Stage2E_WindSnow_Test.mp4`。

### 6. 冻结寒天之钉无损整合（核心视觉主体）
- **严格复原未重建**：从冻结工程 `skyfrost_nail_final.blend`（集合 `Skyfrost_Nail_Detailed`）**原封不动追加**全部 8 个原始网格（`SM_Nail_Shaft`、`SM_Nail_CollarRing`、`SM_Nail_UpperCapital`、`SM_Nail_FiligreeTrim`、`SM_Nail_CrystalInlays`、`SM_Nail_CryoVeins`、`SM_Nail_BottomCrystalTip`、`SM_Nail_BottomShards`）及全部 5 个原始材质（`M_Celestia_IvoryStone`、`M_Celestia_CollarStone`、`M_Celestia_AntiqueGold`、`M_Cryo_LuminousCrystal`、`M_Cryo_EnergyVein`），归入 `16_Stage2E_SkyfrostNail` 集合并挂载于 `ROOT_SkyfrostNail_Floating`。
- **空间位置与取舍说明（如实记录）**：
  - 将寒天之钉悬浮定位于远景主山体 `GEO_Far_BG2_TiltedMassif`（峰顶 `Z = 68.9m`）正上方 `(52.0, 272.0, 77.5)`，缩放 `1.85×`，辅以柔和的冰元素渐变光晕（`FX_Nail_CryoAura`）、12 块缓慢环绕旋转的碎石/冰晶浮石（`FX_Nail_OrbitShard_01..12`）与微弱缓沉动画（1~120 帧）。
  - **取舍说明**：为保留原版覆雪之路低机位参考视角 `CAM_RefMatch` 的冻结参数（微俯仰 `-7°`），在 `CAM_RefMatch` 中仅可见寒天之钉底部冰蓝光晕与下方浮石；在新建的三大终版构图（`Stage2E_SnowCoveredPath.png`、`Stage2E_SkyfrostNail_Wide.png`、`Stage2E_SkyfrostNail_HeroShot.png`）中则完整呈现出寒天之钉高悬于雪山主峰之上的壮观全貌。

### 7. 三大终版构图与算力如实说明
- **构图 A（游戏视角沉浸感）**：`Stage2E_SnowCoveredPath.png`（`1920×1080 @ 64 spp`）——覆雪之路遗迹拱门、重构雪松、冰晶簇、暖光火盆、动态风雪与远方高悬寒天之钉同框。
- **构图 B（宽广空间关系）**：`Stage2E_SkyfrostNail_Wide.png`（`1920×1080 @ 36 spp`）——完整交代山谷、松林、主峰与寒天之钉的宏观空间层次。
- **构图 C（寒天之钉主视觉）**：`Stage2E_SkyfrostNail_HeroShot.png`（`1920×1080 @ 64 spp`）——完整收框寒天之钉柱冠、柱身、底部冰晶尖端、环绕浮石与雪峰轮廓。
- **5 秒动态风雪测试视频算力说明（如实记录）**：
  - 实测本机环境 `BLENDER_EEVEE` 在无头模式下报 GPU 驱动 `HW_UNSUPPORTED`（`E_SC_NOTSUPPORTED`），只能使用 Cycles CPU 渲染。
  - Cycles CPU 在 `1280×720 @ 4 spp` 实测需 `26.86s/帧`（120 帧需约 53 分钟）；因此在保证全部 10 张静态验收图均为 `1920×1080` 高清 Cycles 渲染的前提下，将 5 秒连续动态风雪测试视频 `Stage2E_WindSnow_Test.mp4` 调整为 **`640×360`、24fps、完整 120 帧、Cycles 4 spp + OIDN 降噪 + 动态模糊**（H.264 MP4），清晰验证风雪运动方向、湍流、拖尾与寒天之钉浮石环绕动画。

---

## 二、验收交付清单

| 类型 | 文件路径 | 说明 |
|---|---|---|
| 主工程 | `dragonspine_final_env_v2e.blend` | Git LFS，含打包松针贴图与完整场景 |
| 构建脚本 | `build_final_env_v2e.py` | 阶段 2E 全自动可复现构建脚本 |
| 渲染脚本 | `render_stage_2e.py` | 支持断点续渲染静态图与动态视频 |
| 雪层物理审计 | `renders/stage_2e/snow_physics_audit_v2e.json` | 原版 `verify_snow_physics.py` **19/19 PASS** |
| 资产接地审计 | `renders/stage_2e/asset_grounding_audit_v2e.json` | 37 件重构/新增资产 **37/37 PASS** |
| 静态图 1 | `renders/stage_2e/Stage2E_Pine_Before_After.png` | 2D vs 2E 同机位雪松前后对比 |
| 静态图 2 | `renders/stage_2e/Stage2E_Pine_Closeup.png` | 重构雪松特写（64 spp） |
| 静态图 3 | `renders/stage_2e/Stage2E_Ice_Closeup.png` | 去托盘冰晶与地面细节特写（64 spp） |
| 静态图 4 | `renders/stage_2e/Stage2E_Sky_Atmosphere.png` | 高寒云层天空与寒天之钉大气视图 |
| 静态图 5 | `renders/stage_2e/Stage2E_RefMatch_View.png` | 冻结参考机位视图 |
| 静态图 6 | `renders/stage_2e/Stage2E_SnowCoveredPath.png` | 构图 A：覆雪之路游戏沉浸视角（64 spp） |
| 静态图 7 | `renders/stage_2e/Stage2E_SkyfrostNail_Wide.png` | 构图 B：山谷与寒天之钉宽广构图 |
| 静态图 8 | `renders/stage_2e/Stage2E_SkyfrostNail_HeroShot.png` | 构图 C：寒天之钉电影感主视觉（64 spp） |
| 静态图 9 | `renders/stage_2e/Stage2E_Weather_Comparison.png` | 轻雪 / 普通风雪 / 较强风雪三档对比 |
| 静态图 10 | `renders/stage_2e/Stage2E_vs_Stage2D_Comparison.png` | 阶段 2D vs 2E 同机位总对比 |
| 动态视频 | `renders/stage_2e/Stage2E_WindSnow_Test.mp4` | 5 秒 / 24fps / 120 帧连续动态风雪测试视频 |
| 本地对照图 | `renders/stage_2e/LocalOnly_RefVsStage2E_Match.png` | **仅留本地，绝不上传 GitHub** |

---

## 三、现存局限与人工美术评审关注点

1. **远景主峰低多边形剪影边界**：由于阶段 1.6E 地形几何严格冻结，近距离仰拍寒天之钉（`Stage2E_SkyfrostNail_HeroShot.png`）时，左下角远景山尖仍可见少量大尺度转折硬棱；目前主要依赖大气透视与寒天之钉视觉重心弱化。
2. **动态视频分辨率**：受纯 CPU 算力限制，5 秒测试视频采用 `640×360 @ 4 spp` 连续帧方案，若后续有 GPU 环境可直接运行 `render_stage_2e.py --mode video --video_res 720p --video_samples 16` 一键升档至高清成片。
3. **当前状态**：已完成全部阶段 2E 任务并推送至 `stage-1.6-blockout` 分支，**未自行进入 2F 或宣布最终完成，等待人工美术验收反馈**。
