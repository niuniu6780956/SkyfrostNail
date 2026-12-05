# 阶段 1.6B.1：参考图驱动的山体造型返工报告（纯白模）

> **当前验收状态**：已完成独立建模、多视角 1080p 白模渲染与对照图生成，**尚未通过人工美术验收**，现停驻等待人工审查。

---

## 一、返工背景与阶段 1.6B 问题复盘

阶段 1.6B（`354bd14`）虽解决了阶段 1.5 的独立巨石拼装沙盘感，但人工美术验收指出以下结构性问题：
1. 统一横截面放样导致左右山体呈现**巨大的光滑曲面**，缺乏龙脊雪山标志性的硬朗切面与地质断层感。
2. 峡谷呈现**过度平行、过度光滑的人工沟渠状**。
3. 远景山脊呈**简单三角形挡板状**，缺乏真实三维纵深与体量。

阶段 1.6B.1 完整保留了历史工程 [dragonspine_terrain_blockout_v16.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_blockout_v16.blend) 与 [build_terrain_blockout_v16.py](file:///D:/Projects/SkyfrostNail/build_terrain_blockout_v16.py)，另建完全独立的工程 [dragonspine_terrain_blockout_v16_b1.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_blockout_v16_b1.blend) 与生成脚本 [build_terrain_blockout_v16_b1.py](file:///D:/Projects/SkyfrostNail/build_terrain_blockout_v16_b1.py)。

---

## 二、建模前参考图轮廓描摹分析（原作实景观察 vs 推测设定）

> **严格区分声明**：以下 2D 归一化坐标 `(u, v)` 均**直接观察并描摹**自本地原作实景截图 `references/v6/landmarks/Snow-Covered_Path.png`；所有 3D 世界坐标、海拔高度、纵深距离与遗迹米制尺寸均为基于 `1.75m` 人物尺度锚点的**【推测 / 模型设定值】**，非原作官方实测数据。

### 1. 轮廓描摹产物
- **公开结构描摹图（无版权底图）**：[Stage16B1_Ref_Contour_Tracing.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/Stage16B1_Ref_Contour_Tracing.png)
- **结构化描摹坐标 JSON**：[stage_1_6b1_contour_data.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/stage_1_6b1_contour_data.json)
- **描摹生成脚本**：[generate_stage_1_6b1_ref_tracing.py](file:///D:/Projects/SkyfrostNail/generate_stage_1_6b1_ref_tracing.py)
- **本地专属原图叠画校验图（`.gitignore` 隔离，不上传）**：`renders/stage_1_6b1/LocalOnly_Ref_ContourTracing_Overlay.png`

### 2. 原作地貌分层拆解（直接观察）
| 区域编号 | 地貌要素（原作实景观察） | 2D 归一化位置范围 `(u, v)` | 造型与地质特征 |
| :--- | :--- | :--- | :--- |
| **L1** | 左侧主山脊与斜向支脉 | `u: 0.09–0.42, v: 0.00–0.35` | 强烈左上向右下倾斜（约 48°–55°），含 3 条清晰斜向岩肋（`L_SPUR_1/2/3`）与顶部山肩平台 |
| **L2** | 左侧缺口山肩峰 | `u: 0.38–0.53, v: 0.15–0.38` | `u≈0.40` 存在明显鞍部缺口，随后凸起独立山肩峰（`u≈0.43, v≈0.155`）并沿切面斜插入谷底 |
| **R1 / R2** | 右侧阶梯断崖与内凹岩壁 | `u: 0.76–1.00, v: 0.02–0.75` | 右上切入的陡峭阶梯断崖，中段具明显山肩转折与内凹阴影岩壁（`R2`），底部衔接低矮岩台 |
| **MID** | 中景阶梯岩丘 | `u: 0.51–0.76, v: 0.34–0.51` | 位于拱门后方开阔盆地中央，左为切面拱丘、右为宽阔平顶岩台 |
| **BG1 / BG2 / BG3** | 远景多层山脉 | `u: 0.48–0.89, v: 0.14–0.31` | `BG1` 为中远景平缓断崖带；`BG2/BG3` 为更远处的斜倾楔形山体，上方留出宽阔开阔天空 |
| **BENCH / ARCH** | 左上高台步道与 3/4 遗迹拱门 | `u: 0.00–0.42, v: 0.32–0.86` | 谷底非对称：左侧抬升高台带石阶，向右下跌落至宽阔盆地；双柱拱门呈 3/4 斜向透视 |

---

## 三、阶段 1.6B.1 核心建模架构（废弃统一断面放样）

新脚本 [build_terrain_blockout_v16_b1.py](file:///D:/Projects/SkyfrostNail/build_terrain_blockout_v16_b1.py) 彻底废弃统一横截面放样，改用 **6 组独立三维控制网格** 构建连续主次山体：

1. **`GEO_Valley_Asymmetric_Basin`（非对称阶梯谷底与开放盆地）**：
   - 构建左上高台步道（高出下谷约 `4.2m`，`[推测/设定值]`）、右下低矮岩台（约 `+2.6m`，`[推测/设定值]`）与拱门后迅速展开的宽阔开放盆地，消除人工平行沟渠感。
2. **`GEO_Left_Mountain_Massif`（左侧主山体控制网格）**：
   - 以不规则三维主山脊为骨架，挂接 7 条非对称斜向支脉（`len: 17.5–28.5m`，`[推测/设定值]`），支脉间自动雕刻内凹冲沟与鞍部缺口，并在 `Y≈76m -> 92m` 还原 `L2` 缺口山肩峰；叠加双尺度倾斜地质岩层切面（倾角 `52°`）与宏观 XY 扭曲，采用硬朗平面切面着色（Flat Faceted）。
3. **`GEO_Right_Cliff_Massif`（右侧断崖控制网格）**：
   - 与左侧完全非对称：近景右侧陡峭突进（`R1`），中段雕刻内凹岩壁（`R2`）与下部岩台，后段自 `Y≈66m` 起向右退让，彻底打破平行峡谷壁结构。
4. **`GEO_Midground_Stepped_Outcrop`（中景阶梯岩丘控制网格）**：
   - 独立三维块状切面岩丘（左穹顶高约 `14.8m`、右宽平岩台高约 `11.4m`，`[推测/设定值]`），嵌入开阔盆地。
5. **`GEO_Far_BG1_Escarpment` / `GEO_Far_BG2_TiltedMassif` / `GEO_Far_BG3_FarRightPeak`（三层真实三维远景山脉）**：
   - 严禁简单三角形挡板：每座远景山脉均具备 `120–178m` 前后三维厚度（`[推测/设定值]`）、完整后坡体量与多级山肩，且在 `Stage16B1_Side_And_Overhead.png` 侧视与俯视图中可清晰验证其立体体积。
6. **尺度参照与地标占位**：
   - `REF_Human_175cm`：精确 `1.750m` 人物比例参照。
   - `PH_Ruin_Archway`：高 `8.20m`（约 `4.69×` 人高，`[推测/设定值]`），按 `Snow-Covered_Path.png` 3/4 斜向角度放置于高台与下谷交界处。
   - 未通过刻意放大山体来掩盖造型问题（左侧近景主脊高度 `52–62m`、右侧主崖 `46–50m`，`[推测/设定值]`）。

---

## 四、几何与拓扑质量量化核验

数据来源：[blockout_v16_b1_metrics.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/blockout_v16_b1_metrics.json)

| 资产对象 | 三角面数 | 非流形边 (`NM`) | 退化面 (`Deg`) | 包围盒尺寸 `X × Y × Z (m)` `[推测/设定值]` |
| :--- | ---: | ---: | ---: | :--- |
| `GEO_Left_Mountain_Massif` | 1,106 | 0 | 0 | `93.73 × 167.90 × 65.68` |
| `GEO_Right_Cliff_Massif` | 746 | 0 | 0 | `94.77 × 109.10 × 50.15` |
| `GEO_Midground_Stepped_Outcrop` | 566 | 0 | 0 | `33.66 × 60.51 × 23.33` |
| `GEO_FG_Perched_Ledge` | 266 | 0 | 0 | `24.39 × 42.35 × 22.49` |
| `GEO_Far_BG1_Escarpment` | 566 | 0 | 0 | `158.34 × 120.21 × 28.66` |
| `GEO_Far_BG2_TiltedMassif` | 566 | 0 | 0 | `163.05 × 178.01 × 55.49` |
| `GEO_Far_BG3_FarRightPeak` | 566 | 0 | 0 | `150.09 × 173.79 × 52.07` |
| `GEO_Valley_Asymmetric_Basin` | 798 | 80* | 0 | `132.00 × 201.00 × 17.11` |
| `PH_Ruin_Archway` | 120 | 0 | 0 | `6.45 × 2.05 × 8.20` |
| `PH_Upper_Steps` | 72 | 0 | 0 | `5.09 × 6.30 × 0.88` |
| `REF_Human_175cm` | 72 | 0 | 0 | `0.67 × 0.22 × 1.75` |
| **合计** | **5,444** | **80*** | **0** | — |

*\*注：`GEO_Valley_Asymmetric_Basin` 为单层开放地形网格，80 条非流形边全部为地形外框边界边；全部 7 座山体/岩丘及 3 个地标参照均为封闭流形网格（`NM = 0, Deg = 0`）。*

---

## 五、实际渲染图与对照图清单（1920×1080，纯白模 Cycles CPU）

- **同机位参考匹配视角**：[Stage16B1_RefMatch_View.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/Stage16B1_RefMatch_View.png)
- **高位峡谷全景**：[Stage16B1_Panorama.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/Stage16B1_Panorama.png)
- **第一人称 1.65m 视角**：[Stage16B1_FirstPerson_165cm.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/Stage16B1_FirstPerson_165cm.png)
- **侧视 + 俯视三维体量校验图**：[Stage16B1_Side_And_Overhead.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/Stage16B1_Side_And_Overhead.png)
- **阶段 1.6B vs 阶段 1.6B.1 白模对比图**：[Stage16B1_vs_Stage16B_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b1/Stage16B1_vs_Stage16B_Comparison.png)
- **本地专属原作同机位对照图（`.gitignore` 隔离，不上传）**：`renders/stage_1_6b1/LocalOnly_RefVsStage16B1_Match.png`

---

## 六、客观自检与待人工审查项

1. **已明显改善**：彻底消除阶段 1.6B 的光滑曲面、人工平行沟渠与远景三角形挡板；左右山体切面、斜向支脉、缺口山肩、中景阶梯岩丘及三层立体远景山脉已形成清晰主次层级。
2. **客观仍存局限（供人工审查参考）**：
   - 从正上方俯视（`Stage16B1_Side_And_Overhead.png` 右侧）观察时，左右山体支脉沿主脊排布仍带有一定程序化肋条规律感；
   - 前景左下角近景岩台（`GEO_FG_Perched_Ledge`）在同机位镜头中处于画面最下缘边缘，入画比例较原作略少；
   - 当前为纯白模一级地形块面，尚未叠加次级断崖岩体、实体积雪或植被（遵循阶段 1.6B.1 约束，不进入 1.6C）。

---

## 七、约束执行确认

- 寒天之钉本体及材质保持冻结未动。
- 阶段 1.6B 及更早全部历史 `.blend` 工程完整保留未覆盖。
- 未添加积雪、正式材质、雾效或灯光特效掩盖白模结构。
- 原作截图及含原作底图的 `LocalOnly_*` 对照图均仅保留于本地，未上传公共仓库。
- 未进入阶段 1.6C，停驻等待人工美术验收。
