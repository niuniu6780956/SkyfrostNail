# 阶段 2F 报告：原作还原校准、最终美术精修与成片交付

- **仓库**：`niuniu6780956/SkyfrostNail`
- **分支**：`stage-1.6-blockout`
- **基线提交**：`1087ee7`（`dragonspine_final_env_v2e.blend`，阶段 2E 初评 85/100 有条件通过）
- **输出工程**：`dragonspine_final_v2f.blend`（Git LFS，全部外部贴图已打包）
- **构建与渲染脚本**：`build_final_v2f.py`、`render_stage_2f.py`
- **雪层物理校验（原版 `verify_snow_physics.py`，未修改）**：**19 / 19 PASS**（`max_hover_gap_scene_m = 0.0m`，`total_floating_regions = 0`，报告见 `renders/stage_2f/snow_physics_audit_v2f.json`）
- **环境资产接地与穿插审计**：**55 / 55 PASS**（0 处悬空，报告见 `renders/stage_2f/asset_grounding_audit_v2f.json`）

---

## 一、任务 1：原作还原度专项审计（按视觉影响排序）

重新审阅本地原作参考图库（`Dragonspine.png`、`Snow-Covered_Path.png`、`Restored_Full.png`、`Skyfrost_Nail.png`、`Peak_of_Vindagnyr.png`），与阶段 2E 实际渲染逐项比对，建立如下差异清单：

| 优先级 | 对比维度 | 原作参考实际表现 | 阶段 2E 现存差异 | 阶段 2F 校准措施 |
|---|---|---|---|---|
| **P0（最高）** | 寒天之钉对比度、朝向与光晕 | `Restored_Full.png` 中寒天之钉**严格垂直悬浮**于深青蓝高空，柱身无乳白雾球遮挡，象牙石、古金纹饰与冰蓝镶嵌锐利分明 | 2E 存在 `4.5°` 侧倾、`1.85×` 略偏大、浅灰蓝背景反差弱、大体积乳白 `FX_Nail_CryoAura` 雾化遮挡柱身细节 | 校回严格垂直（`0°` 倾角）、比例校准至 `1.58×`（~41m）；移除遮挡柱身的乳白雾球，仅保留尖端极克制冰蓝微光；压深高空青蓝渐变与 `38000W` 暖阳勾边光 |
| **P1** | 寒天之钉环绕浮石与冰屑 | `Restored_Full.png` 周围环绕**大小错落的暗青灰古代遗迹断裂石块/柱头**，底部尖端近处簇拥细碎发光冰晶 | 2E 使用 12 块形态趋同的小白二十面体碎块，缺少遗迹巨石体量感与层次差异 | 替换为 10 块不同尺度倒角阶梯状暗青灰遗迹浮石（`FX_V2F_NailRuinSlab_01..10`）+ 14 块底部尖端细碎冰晶（`FX_V2F_NailCryoSplinter_01..14`） |
| **P2** | 主视觉可见山体与尖锥岩块 | `Dragonspine.png` 与 `Snow-Covered_Path.png` 山脊呈层状风化花岗岩断面，无巨型平滑三角面或规则四棱锥 | 2E 远景主峰 `GEO_Far_BG2_TiltedMassif` 峰顶存在大三角平滑面，冰晶后方 `GEO_C_FrostTree_Shard_01..05` 呈生硬四棱棕锥 | 采用 KDTree 锁定全部 19 组积雪 `2.6m` 接触带，仅对裸岩大面执行局部细分与层状岩脊雕刻（共精修 11,266 裸岩顶点），并将 5 处四棱棕锥倒角重塑并统一为冷灰岩材质 |
| **P3** | 冰晶透光层次与雪地融合 | `Skyfrost_Nail.png` 冰晶通透折射、带冷白内裂纹与边缘高光，根部与雪坡自然过渡 | 2E 冰晶已去托盘但内部冰裂纹理偏弱，根部与雪面交界偏直接 | 升级 `MAT_V2C_IceCrystal` 加入 Voronoi `DISTANCE_TO_EDGE` 内部冷白冰裂纹 + `IOR 1.31` 高透折射 + Fresnel 边缘冰霜反光；增补 6 组贴地雪堆包裹（`ENV_V2F_IceSnowCollar_01..06`）与 12 处路缘半埋碎石 |
| **P4** | 雪松微调与近景风雪颗粒 | `Snow-Covered_Path.png` 针叶层次立体自然、雪冠不重复、飘雪细腻 | 2E 雪松骨架达标，但部分枝上雪帽略趋同、近景雪花颗粒偏粗 | 保持 2E 架构不重构，对 3 套 Hero 雪松网格施加非重复风蚀雪冠微调并增强松针表面清漆微反光；将近景雪花缩细至 `0.72×` |

---

## 二、核心保护与工程审计结果

1. **寒天之钉主体保护**：全部 8 个冻结原始网格（`SM_Nail_Shaft`、`SM_Nail_CollarRing`、`SM_Nail_UpperCapital`、`SM_Nail_FiligreeTrim`、`SM_Nail_CrystalInlays`、`SM_Nail_CryoVeins`、`SM_Nail_BottomCrystalTip`、`SM_Nail_BottomShards`）与 5 套原始材质（`M_Celestia_*`、`M_Cryo_*`）**零改动完整保留**。
2. **雪层物理验收（原版 `verify_snow_physics.py`）**：因裸岩细分精修严格通过 KDTree 锁定全部雪层接触区，经未经修改的 `verify_snow_physics.py` 实测继续保持 **19 / 19 PASS**（`max_hover_gap_scene_m = 0.0m`、`total_floating_regions = 0`、`failed_count = 0`）。
3. **资产接地与穿插审计**：55 件环境资产（14 棵雪松 + 6 棵枯树 + 6 组冰晶 + 8 处冻草 + 3 根倒木 + 6 组冰晶雪堆包裹 + 12 处路缘碎石）全部通过射线接地检测，**55 / 55 PASS**（0 处悬空）。
4. **辅助对象清理与工程可移植性**：`REF_Human_175cm`、`LINEUP_SnowPlinth` 及 `13_Stage2C_AssetLineup` 集合均已关闭渲染可见性（保留于工程中供调试）；执行 `bpy.ops.file.pack_all()` 打包全部贴图，确保 `dragonspine_final_v2f.blend` 跨机零缺失贴图。

---

## 三、渲染配置、硬件限制与交付清单

- **硬件与引擎限制（如实说明）**：
  - 本机无头环境下 `BLENDER_EEVEE` 触发 GPU 驱动 `HW_UNSUPPORTED`（`E_SC_NOTSUPPORTED`），全程采用 **Cycles CPU + Adaptive Sampling + OpenImageDenoise + AgX** 渲染。
  - 主视觉 `Stage2F_SkyfrostNail_HeroShot.png` 以 **`2560×1440`、`128 spp`** 高规格输出；寒天之钉细节展示 `Stage2F_SkyfrostNail_Closeup.png` 以 `1920×1080`、`96 spp` 输出；其余 8 张静态图均为 `1920×1080`（`48–64 spp`）。
  - 动态风雪视频先渲染 4 帧连续稳定性检查帧（f001 / f040 / f080 / f120）确认无闪烁与风格一致，随后渲染完整 5 秒（24fps / 120 帧）真实连续视频 `Stage2F_WindSnow_Final.mp4`；受 CPU 算力限制（720p 需 ~53 分钟），采用 **`854×480`（480p）、`4 spp` + OIDN + 物理运动模糊**（较 2E 的 `360p` 清晰度显著提升，全 120 帧真实逐帧渲染无插帧伪造）。

| 编号 | 交付文件路径 | 规格 | 用途 |
|---|---|---|---|
| 1 | `renders/stage_2f/Stage2F_SkyfrostNail_HeroShot.png` | `2560×1440 @ 128 spp` | 构图 C：寒天之钉电影级主视觉 |
| 2 | `renders/stage_2f/Stage2F_SkyfrostNail_Wide.png` | `1920×1080 @ 48 spp` | 构图 B：雪山与寒天之钉宏观空间关系 |
| 3 | `renders/stage_2f/Stage2F_SkyfrostNail_Closeup.png` | `1920×1080 @ 96 spp` | 构图 D：寒天之钉模型与材质细节展示 |
| 4 | `renders/stage_2f/Stage2F_SnowCoveredPath.png` | `1920×1080 @ 64 spp` | 构图 A：覆雪之路原作还原视角 |
| 5 | `renders/stage_2f/Stage2F_RefMatch_View.png` | `1920×1080 @ 48 spp` | 冻结参考机位视图 |
| 6 | `renders/stage_2f/Stage2F_Valley_LookUp.png` | `1920×1080 @ 64 spp` | 构图 E：峡谷道路仰望寒天之钉沉浸镜头 |
| 7 | `renders/stage_2f/Stage2F_Mountain_Detail.png` | `1920×1080 @ 64 spp` | 主视觉山体局部精修与岩雪边界展示 |
| 8 | `renders/stage_2f/Stage2F_Pine_Detail.png` | `1920×1080 @ 64 spp` | 终版微调雪松特写 |
| 9 | `renders/stage_2f/Stage2F_Ice_Detail.png` | `1920×1080 @ 64 spp` | 终版冰晶内裂折射与雪堆融合特写 |
| 10 | `renders/stage_2f/Stage2F_vs_Stage2E_Comparison.png` | `1920×1080` | 阶段 2E vs 2F 四宫格前后对比 |
| 11 | `renders/stage_2f/Stage2F_WindSnow_Final.mp4` | `854×480` / 24fps / 120 帧 | 5 秒真实连续动态风雪与浮石环绕视频 |
| 本地 | `renders/stage_2f/LocalOnly_RefVsStage2F_Match.png` | `1920×1080` | **仅留本地评审，绝不上传 GitHub** |
