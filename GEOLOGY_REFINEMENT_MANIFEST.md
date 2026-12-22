# Stage 3A.2A-R.2 局部山体地质精修资产清单（GEOLOGY_REFINEMENT_MANIFEST）

> **阶段**：Stage 3A.2A-R.2（局部山体地质融合、基体全翼雕刻、山脊无阶梯化与山脚/积雪精修）  
> **开发分支**：`stage-3a2ar2-geology-refinement`（基于 `stage-3a2ar1-geology-fusion` @ `48a81e8d5a643ea6badd53e1fa392f4c871f3790` 创建）  
> **最终工程**：`dragonspine_geology_refinement_v3a2ar2.blend`（Git LFS 托管）  
> **最终工程 SHA-256**：`f2dcc078dfada32f71055b24459e2819992c27d52858f1e4bb3b2ac5ad073698`（`6.484 MB`）  
> **基线工程（完整保留零覆盖）**：`dragonspine_geology_fusion_v3a2ar1.blend`（SHA-256：`746ba8b1f8c0438925c935fb49e644a829a302d984ca2dc48b5fdc706ff15471`，`5.356 MB`）  
> **测试区域范围（严格锁定）**：`X = [+10.0, +80.0]m`，`Y = [204.0, 262.0]m`，`Z = [12.5, 103.5]m`（区外 154 对象及全部几何 SHA-256 100% 零改动）

---

## 一、前后几何复杂度与工程规模对比（R1 vs R2）

数据全部直接导出自 `renders/stage_3a2ar2/geology_topology_audit.json`：

| 指标 | Stage 3A.2A-R.1（修改前） | Stage 3A.2A-R.2（修改后） | 变化量 (Delta) |
|---|---:|---:|---:|
| 测试区岩石实例数 | `23` | `23` | `0`（零堆叠扩充） |
| 测试区局部连接结构数 | `6` | `6` | `0`（原位升级重构） |
| 雕刻地质基体三角面数 | `36,604` | `73,462` | `+36,858`（实心接地 + 陡壁各向同性细分） |
| 测试区总三角面数 | `183,552` | `223,546` | `+39,994` |
| 全场景实例化总三角面数 | `1,126,784` | `1,166,778` | `+39,994`（`+3.55%`） |
| Blender 工程文件大小 | `5.356 MB` | `6.484 MB` | `+1.128 MB` |
| 活跃网格对象 / 唯一网格数据块 | `171 / 30` | `171 / 30` | `0 / 0` |
| 缺失外部贴图/依赖 | `0` | `0` | `0` |

---

## 二、Collection 组织清单

- **既有 formal Collection（100% 保留架构）**：`R1_TEST_REGION` → `R1_BASELINE_REFERENCE`（未改基线封存）、`R1_GEOLOGY_CORE`（1 实心雕刻基体）、`R1_PRIMARY_STRATA`（7 主断层岩体）、`R1_SECONDARY_FRACTURES`（8 次级断层与岩台）、`R1_CONNECTION_GEOMETRY`（4 楔形地质过渡桥 + 2 块面冲沟倒石堆扇）、`R1_TALUS_TRANSITION`（8 重力分选坡脚岩块/碎石）、`R1_SNOW_TEST`（1 风积局部雪层）、`R1_SCALE_REFERENCE`（`1.75m` 人物参考）、`R1_REVIEW_CAMERAS`（12 台 R1 正式相机 100% 参数未动）。
- **新增独立无遮挡验收相机集合**：`R2_INSPECTION_CAMERAS`（8 台专用相机：`R2_CAM_Core_Front/Back/Left/Right/Oblique`、`R2_CAM_Back/Left/Right_Unobstructed`，绝不改动任何 `CAM_*` 或 `R1_CAM_*` 正式相机）。

---

## 三、基体与连接网格拓扑审计清单（全闭合、零非流形、零退化、零非法自交）

| 对象名称 | 顶点数 | 三角面数 | XYZ 包围尺寸 (m) | 闭合流形 | 开口/非流形/退化/法线异常 | 非法网格内自交 | 核心/地面真实接触三角对 |
|---|---:|---:|---|:---:|---:|---:|---|
| `R1_GEO_Core_ExitEast_Sculpted` | 36,733 | 73,462 | `70.00 × 58.00 × 108.91` | True | `0 / 0 / 0 / 0` | 0 | 实心接地基体（底面深锚基岩） |
| `R1_CONN_01_Collar_SouthWall` | 960 | 1,916 | `33.24 × 30.86 × 60.41` | True | `0 / 0 / 0 / 0` | 0 | 实心嵌入基体与地面（PASS） |
| `R1_CONN_02_Collar_CentralProw` | 960 | 1,916 | `40.58 × 37.90 × 80.05` | True | `0 / 0 / 0 / 0` | 0 | 实心嵌入基体与地面（PASS） |
| `R1_CONN_03_Collar_NorthWall` | 960 | 1,916 | `38.78 × 28.55 × 71.09` | True | `0 / 0 / 0 / 0` | 0 | 实心嵌入基体与地面（PASS） |
| `R1_CONN_04_Collar_UpperRidge` | 960 | 1,916 | `38.18 × 35.50 × 70.57` | True | `0 / 0 / 0 / 0` | 0 | 实心嵌入基体（PASS） |
| `R1_CONN_05_TalusCone_MainCouloir` | 1,144 | 2,284 | `21.13 × 20.27 × 12.70` | True | `0 / 0 / 0 / 0` | 0 | 实心嵌入基体与地面（PASS） |
| `R1_CONN_06_TalusCone_NorthCouloir` | 1,144 | 2,284 | `20.64 × 19.12 × 12.10` | True | `0 / 0 / 0 / 0` | 0 | 实心嵌入基体与地面（PASS） |

---

## 四、共享源岩石网格与冻结资产哈希保护证明（`frozen_asset_integrity_audit.json`）

| 保护对象类别 | 核查数量 | SHA-256 / 变换校验结果 |
|---|---:|---|
| 冻结地标占位体（`BLOCKOUT_Landmark_Vista_Placeholder`） | 1 | 变换与网格几何 SHA-256 **100% 未变** |
| 共享岩石源网格（`A01–A06`, `D01–D02`） | 8 | 8/8 顶点与面索引 SHA-256 **100% 未变**，全闭合零非法自交 |
| 测试区外全部场景对象与网格几何 | 154 | 缺失 `0`、变换漂移 `0`、几何 SHA-256 漂移 `0`（**100% 未变**） |
| 全部既有正式相机（`CAM_*` + `R1_CAM_*`） | 25 | 25/25 位置/旋转/焦距/裁切参数 **100% 未变** |
| 受保护历史工程与原版验收器 | 6 | `verify_snow_physics.py`、`v3a2ar1`、`v3a2ar`、`v3a2a`、`v3a1r1`、`v2f` **100% 未变** |

---

## 五、局部岩石嵌入支撑与积雪物理汇总

- **23 个岩石实例**：`floating_rock_count = 0`，`talus_ungrounded_count = 0`，6/6 连接体全部 `PASS`；邻接 AABB 重叠 `76` 对过滤后真实三角接触 `47` 对；跨对象有意地质嵌入 `32,871` 三角对；单网格非法自交 **`0`**。
- **局部积雪（未改版 `verify_snow_physics.verify_snow_object`）**：**`3 / 3 PASS`**（重塑后的风积雪层 `R1_SNOW_ExitTerrace` 以及 2 处历史 A02 雪层均为 `max_hover_gap = 0.0m, floating_area = 0.0%, contiguous_regions = 0, nm = 0, deg = 0, self_intersections = 0`）。
- **相机净空**：`20 / 20 PASS`（12 台既有 `R1_REVIEW_CAMERAS` + 8 台新增 `R2_INSPECTION_CAMERAS`）。
