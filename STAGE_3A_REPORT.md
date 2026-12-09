# 阶段 3A 报告：高质量地貌重建样板与原作空间校准

- **仓库**：`niuniu6780956/SkyfrostNail`
- **独立分支**：`stage-3-high-fidelity`（基于 `fe35745` 创建，完整归档保护 2F 及所有历史工程）
- **新增独立样板工程**：`dragonspine_high_fidelity_prototype_v3a.blend`（Git LFS，全部贴图已打包）
- **构建、渲染与检测脚本**：`build_high_fidelity_v3a.py`、`render_stage_3a.py`、`verify_snow_physics_v3a.py`（原版 `verify_snow_physics.py` 源码零修改）
- **新雪层独立物理检测**：**5 / 5 PASS**（`max_hover_gap_scene_m = 0.0m`、`total_floating_regions = 0`，报告见 `renders/stage_3a/snow_physics_audit_v3a.json`）
- **样板资产接地审计**：**32 / 32 PASS**（0 处悬空，报告见 `renders/stage_3a/asset_grounding_audit_v3a.json`）

---

## 一、核心技术路线与样板成果

### 1. 原作空间结构分析（`STAGE_3A_REFERENCE_ANALYSIS.md`）
- 对照本地《原神》覆雪之路与龙脊雪山实机截图，量化确立了 **1:3.5 ~ 1:4.5 的非对称高山峡谷高宽比**、**24° 统一地质倾角下的 L1/L2/L3 三级岩体结构**、岩台承雪规律与 3–4 层远景山脊纵深，并严格区分了截图可确认关系与合理设计补全。

### 2. 高质量主景岩体样板（彻底摒弃旧版程序化三角面山体）
- **工艺管线**：多块倾斜地质支墩与阶梯岩台组装 → **体素重构（Voxel Remesh）**融合为水密雕塑体 → **3D 蜂窝平面削切（Voronoi Planar Faceting）+ 非周期宏观起伏 + 2 条深切垂直侵蚀沟槽（Couloir）** → **4 轮拉普拉斯后平滑**（彻底消除体素锯齿） → **坍缩平面精简（`COLLAPSE 0.22`）** + `28°` 折角锐边着色。
- **网格指标**：
  - 主景左崖 `HERO_V3A_LeftCliff_Massif`：`34,864` 顶点 / `54,980` 面；
  - 右侧峭壁 `HERO_V3A_RightCliff_Buttress`：`22,693` 顶点 / `36,075` 面；
- **白模实证**：在纯中性灰白模、无贴图无雾效的 [Stage3A_Rock_Clay.png](file:///D:/Projects/SkyfrostNail/renders/stage_3a/Stage3A_Rock_Clay.png) 中即可清晰读出 L1 错落支墩、L2 阶梯岩台/侵蚀沟槽与 L3 风格化岩面转折，与 2F 平直三角山壁形成显著代际差异（见 `Stage3A_Rock_Before_After.png`）。

### 3. 新岩体实体积雪重新适配与独立物理检测
- 基于新雕刻岩面的向上承雪面与连通域过滤（剔除零星碎点），通过 BVH 实体内部全角点校验提取有效承雪区，顶面采用拓扑环距离渐进增厚并平滑隆起（`0.08m → 0.78m`），外圈贴岩收薄，底面严格垂直向下嵌入岩体 `-0.12m`。
- 保留原版 `verify_snow_physics.py` 源码一字未改，通过 `verify_snow_physics_v3a.py` 直接调用原版 `verify_snow_object()` 核心引擎检测 5 组新积雪（`SNOW_V3A_LeftCliff_Ledges`、`SNOW_V3A_RightCliff_Ledges`、`SNOW_V3A_FarRidge_L1..L3`），全部达成 **5 / 5 PASS（`0.0m` 最大悬空，`0` 处连续悬空区域）**。

### 4. 覆雪之路峡谷空间样板
- 整合左右雕刻崖壁、自然弯曲缓降谷底雪路（`HERO_V3A_ValleyFloor`）、3 层雕刻远景峰脊（`HERO_V3A_FarRidge_L1..L3_Summit`），复用已验证的 2E/2F 资产（7 棵雪松、3 棵枯树、3 组去托盘冰晶与雪堆包裹、遗迹拱门、2 座暖光火盆、冻草/碎石及**冻结未改动的寒天之钉**），全部 32 件场景资产接地审计 **32 / 32 PASS**。

---

## 二、统一对照验收渲染清单（无浓雾 / 无景深 / 无过曝掩盖）

| 编号 | 交付文件 | 说明 |
|---|---|---|
| 1 | `renders/stage_3a/Stage3A_Rock_Clay.png` | 新主景岩体纯白模（无贴图、无雾效，验证几何本身质量） |
| 2 | `renders/stage_3a/Stage3A_Rock_Material.png` | 新主景岩体同机位冷灰花岗岩 PBR 材质效果 |
| 3 | `renders/stage_3a/Stage3A_SnowRock_Detail.png` | 新雕刻岩台与新适配实体积雪细节特写 |
| 4 | `renders/stage_3a/Stage3A_Valley_Prototype.png` | 覆雪之路高质量峡谷空间样板 |
| 5 | `renders/stage_3a/Stage3A_Rock_Before_After.png` | 2×2 统一对照：2F vs 3A 岩体白模（上）与材质（下）对比 |
| 6 | `renders/stage_3a/Stage3A_Valley_Before_After.png` | 统一对照：2F 峡谷 vs 3A 峡谷样板空间对比 |
| 本地 | `renders/stage_3a/LocalOnly_RefVsStage3A_Match.png` | **仅留本地评审，绝不上传 GitHub** |

---

## 三、如实记录的样板局限（待 3B 推广前参考）

1. **近景雪缘锯齿边**：在 `Stage3A_SnowRock_Detail.png` 近距特写下，因积雪轮廓直接按精简后的岩体三角面边界提取，部分岩台积雪边缘可见轻微三角锯齿；若样板通过进入 3B，可在雪层外圈增加边界细分松弛（保持底面顶点锁死）以获得完全圆润的自然雪檐。
2. **远景三层峰脊雪岩比例**：`Stage3A_Valley_Prototype.png` 中三层远景峰脊因 `MAT_V2B_Rock_Far` 覆雪比例较高且峰体偏圆润，略显“厚雪包”感；后续 3B 可压低远景覆雪阈值并强化尖锐花岗岩峰棱与冷蓝空气透视。
3. **停驻声明**：本阶段仅完成局部样板与三组对照验收，**未将新地貌推广至全场景，未自行进入阶段 3B，现停驻等待人工样板验收反馈**。
