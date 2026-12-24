# Stage 3A.2B.0.2 / 0.2R / 1A / 1B — 峡谷分区扩建资产与地质结构清单（CANYON_EXPANSION_MANIFEST）

> **最新阶段**：Stage 3A.2B.1B（性能预算优化 B1B.0 + 西岸南段 `Z-02B` 地质扩建，基线 B1A `99f489f98556b50459f4f25882746e5c85a4fb41`）  
> **最新分支**：`stage-3a2b1b-west-south-expansion`  
> **最新交付工程（B1B）**：`dragonspine_canyon_expansion_v3a2b1b.blend`（Git LFS 托管，SHA-256：`373928db3a735ae4d4ca881a6bd09552f57de2240f1d9d456361f3c082897348`，体积 `11.212 MB`，全场景 **`1,430,968` 三角面**，B1B.0 释放 `109,240` 面，最终较 B1A **净减 `-21,330` 面**且距 `1.5M` 硬上限富余 `69,032` 面）  
> **冻结基线工程（B1A）**：`dragonspine_canyon_expansion_v3a2b1a.blend`（Git LFS 托管，SHA-256：`12ceb3511efd57e6c61e4d0755819d53c09018191d896ae0ead2a7407703b02a`，体积 `10.118 MB`，100% 冻结未改动）  
> **历史保留工程（B0.2R / B0.2 / B0.1）**：`v3a2b02r.blend`、`v3a2b02.blend` 与 `v3a2b01.blend` 100% 完整保留零覆盖。

---

## 一、实际施工区域与边界锁定

- **施工分区**：`Z-01`（东翼中段近中景断崖与错落台肩区）
- **主体世界坐标范围**：`X = [+12.0, +92.0] m`（深 `80.0 m`），`Y = [124.0, 208.0] m`（长 `84.0 m`），`Z = [4.5, 104.34] m`
- **北缘实心咬合带**：`Y = [204.0, 214.0] m`——`Z01_GEO_Core_EastMid_Sculpted` 北翼山鞍与过渡护领自然伸入冻结 B0.1 基体南腹内部并平滑潜伏，在不修改 B0.1 任何顶点的前提下实现 `1,211` 对核对核真实三角面咬合与总计 `9,718` 对跨区真实接触；
- **西侧道路红线保护**：`X_foot(y) = 24.8 - 7.3 × smoothstep(154, 204, y)`，完整避让 S 形通行道路净宽；
- **归档替换旧岩体（15 个）**：原 3A.2A-R 位于 Z-01 内的 `FW_R06/07/08/13/14`、`PM_R06/07`、`CONN_R04/05/09`、`SEC_R05/06`、`TAL_R08/09/10` 完整归档至隐藏集合 `Z01_BASELINE_REFERENCE`（零数据删除）；
- **局部内凹旧核心（3 个）**：`GEO_Core_04_Right_MG_FaultSpur`、`GEO_Core_02_Right_FG_Flank`、`GEO_Core_06_Back_East_PeakRange` 仅在 `X=[12..92], Y=[124..208]` 内部下沉 `444` 个顶点，**区外全部顶点 SHA-256 漂移为 `0.000 m`**。

---

## 二、独立山体地质基体清单（1 个新建）

| 对象名称 | 所属集合 | 顶点数 | 三角面数 | 包围盒尺寸 `X×Y×Z (m)` | 峰顶海拔 | 拓扑审计 |
|---|---|---:|---:|---|---:|---|
| `Z01_GEO_Core_EastMid_Sculpted` | `Z01_GEOLOGY_CORE` | `34,876` | `69,748` | `80.0 × 90.0 × 101.6` | `104.34 m` | 单连通全闭合，`open=0, nm=0, deg=0, incN=0, illegalIntra=0` |

- **地质构造特征（与 B0.1 差异化设计，严禁复制）**：
  - 主构造走向沿峡谷 S 弯自南向北由 **`-34°` 平滑偏转至 `-26°`**，自然衔接 B0.1 既定 `-26°` 走向；
  - 造型为“南肩错落台地 → 居中单主花岗岩尖峰（`104.34 m`）→ 双斜切侵蚀冲沟 → 北缘高海拔连脊鞍部（`80.76 m`）→ 无缝升入 B0.1 南峰（`96.0 m`）与北主峰（`119.8 m`）”；
  - 采用 3D 法向定向 `F2-F1` 晶体花岗岩解理 + 2 轮 **48 平面连续半空间仅内削（scrape-only）**硬质平面切削 + `13.0°` 锐边标记，360° 全实心自然收坡，零切蛋糕立面、零软泥球感、零脊线锯齿鳍。

---

## 三、三级多尺度岩层实例清单（26 个，100% 复用 8 款冻结共享源网格）

> **源资产合规声明**：8 款共享网格（`ROCK_A01..A06`, `ROCK_D01..D02`）全部 100% 只读复用，SHA-256 与上游 B0.1 基线零差异。全部 26 个实例通过真实三角面接地支撑检查（`floating = 0`, `talus_ungrounded = 0`）。

### 3.1 一级结构：`Z01_PRIMARY_STRATA`（9 个）
| 实例名称 | 共享源网格 | 世界坐标 `(X, Y)` | 缩放 `(SX, SY, SZ)` | 地质职责 |
|---|---|---|---|---|
| `Z01_PRIM_01_MainBastionSummit_D01` | `ROCK_D01_StratifiedRidgeMass` | `(69.5, 178.5)` | `(1.76, 1.56, 1.84)` | Z-01 中段主峰层状岩堡冠体 |
| `Z01_PRIM_02_SouthRidgeCrest_D01` | `ROCK_D01_StratifiedRidgeMass` | `(62.5, 150.5)` | `(1.64, 1.48, 1.70)` | 南侧次级山脊错落岩肩 |
| `Z01_PRIM_03_TransColHorn_A03` | `ROCK_A03_JaggedRidgePeak` | `(61.5, 200.5)` | `(2.10, 1.84, 2.20)` | 新旧连脊高鞍衔接尖脊（与 B0.1 `R1_PRIM_07` 真实嵌入 `293` 对三角） |
| `Z01_PRIM_04_SouthEscarp_A01` | `ROCK_A01_TiltedFaultWall` | `(45.5, 138.5)` | `(2.15, 1.88, 2.16)` | 南翼 `-35°` 倾斜主断崖壁 |
| `Z01_PRIM_05_CentralProw_D02` | `ROCK_D02_FracturedCliffEscarpment` | `(46.0, 157.5)` | `(1.78, 1.58, 1.98)` | 中段突前裂面岩鼻 |
| `Z01_PRIM_06_UpperMidWall_A01` | `ROCK_A01_TiltedFaultWall` | `(56.0, 169.5)` | `(2.20, 1.90, 2.18)` | 中上部大尺度阶梯断崖 |
| `Z01_PRIM_07_NorthBastionWall_D02` | `ROCK_D02_FracturedCliffEscarpment` | `(45.5, 184.5)` | `(1.80, 1.60, 2.02)` | 北翼主断崖岩壁 |
| `Z01_PRIM_08_TransCliffBridge_A01` | `ROCK_A01_TiltedFaultWall` | `(42.5, 202.2)` | `(2.22, 1.94, 2.20)` | **核心跨区桥接断崖**（与 B0.1 基体/护领/`R1_PRIM_01`/`04` 真实嵌入 `1,780` 对三角） |
| `Z01_PRIM_09_TransUpperStrata_D02` | `ROCK_D02_FracturedCliffEscarpment` | `(54.0, 194.5)` | `(1.74, 1.56, 1.90)` | 跨区上部岩层斜向衔接体 |

### 3.2 二级结构：`Z01_SECONDARY_FRACTURES`（9 个）
| 实例名称 | 共享源网格 | 世界坐标 `(X, Y)` | 缩放 `(SX, SY, SZ)` | 地质职责 |
|---|---|---|---|---|
| `Z01_SEC_01_SnowTerraceMid_A02` | `ROCK_A02_SteppedTerrace` | `(36.2, 150.5)` | `(1.80, 1.66, 1.78)` | 中段低海拔承雪阶梯岩台（承载 `Z01_SNOW_01_MidTerrace`） |
| `Z01_SEC_02_SnowShelfUpper_A02` | `ROCK_A02_SteppedTerrace` | `(43.2, 173.5)` | `(1.84, 1.68, 1.80)` | 中上部高海拔承雪岩台（承载 `Z01_SNOW_02_UpperShelf`） |
| `Z01_SEC_03_SnowBenchTrans_A02` | `ROCK_A02_SteppedTerrace` | `(31.8, 195.5)` | `(1.74, 1.62, 1.74)` | 新旧交界承雪岩台（承载 `Z01_SNOW_03_TransBench`） |
| `Z01_SEC_04_SouthLedge_A02` | `ROCK_A02_SteppedTerrace` | `(38.2, 135.5)` | `(1.68, 1.54, 1.68)` | 南端错落断层岩台 |
| `Z01_SEC_05_SouthRib_A05` | `ROCK_A05_ErodedPillar` | `(39.0, 162.5)` | `(1.62, 1.48, 2.00)` | 南冲沟斜切侵蚀岩肋 |
| `Z01_SEC_06_NorthCouloirRib_A05` | `ROCK_A05_ErodedPillar` | `(36.5, 184.5)` | `(1.64, 1.50, 2.02)` | 北冲沟斜切侵蚀岩肋 |
| `Z01_SEC_07_TransRib_A05` | `ROCK_A05_ErodedPillar` | `(34.0, 203.5)` | `(1.60, 1.48, 1.98)` | 新旧交界二面角衔接岩肋（与 B0.1 真实嵌入 `1,189` 对三角） |
| `Z01_SEC_08_MidShearBlock_A04` | `ROCK_A04_FracturedBoulder` | `(52.0, 158.0)` | `(1.74, 1.58, 1.74)` | 中段崩裂剪切断块 |
| `Z01_SEC_09_TransShearBlock_A04` | `ROCK_A04_FracturedBoulder` | `(51.5, 204.0)` | `(1.80, 1.62, 1.78)` | 交界中上部断层锁合岩块 |

### 3.3 三级结构：`Z01_TALUS_TRANSITION`（8 个，全部严守 S 弯道路净宽）
| 实例名称 | 共享源网格 | 世界坐标 `(X, Y)` | 缩放 `(SX, SY, SZ)` | 地质职责 |
|---|---|---|---|---|
| `Z01_TAL_01_SouthFootBlock_A04` | `ROCK_A04_FracturedBoulder` | `(31.5, 139.5)` | `(1.42, 1.28, 1.26)` | 南冲沟坡脚崩塌大块 |
| `Z01_TAL_02_MidFootBlock_A04` | `ROCK_A04_FracturedBoulder` | `(30.2, 160.5)` | `(1.40, 1.26, 1.24)` | 中段崖脚嵌入岩块 |
| `Z01_TAL_03_CouloirFootBlock_A04` | `ROCK_A04_FracturedBoulder` | `(27.5, 180.5)` | `(1.38, 1.26, 1.24)` | 北冲沟坡脚崩塌大块 |
| `Z01_TAL_04_TransFootBlock_A04` | `ROCK_A04_FracturedBoulder` | `(24.8, 198.5)` | `(1.38, 1.25, 1.22)` | 交界坡脚衔接岩块（与 B0.1 倒石堆/`R1_SEC_02` 真实接触） |
| `Z01_TAL_05_SouthScree1_A06` | `ROCK_A06_TalusScreeCluster` | `(27.5, 142.5)` | `(1.50, 1.36, 1.22)` | 南冲沟扇缘碎石堆 |
| `Z01_TAL_06_MidScree2_A06` | `ROCK_A06_TalusScreeCluster` | `(27.5, 155.5)` | `(1.48, 1.34, 1.22)` | 中段路肩碎石过渡 |
| `Z01_TAL_07_NorthScree3_A06` | `ROCK_A06_TalusScreeCluster` | `(24.5, 175.5)` | `(1.48, 1.35, 1.22)` | 北冲沟扇缘碎石堆 |
| `Z01_TAL_08_TransRoadApron_A06` | `ROCK_A06_TalusScreeCluster` | `(22.0, 191.5)` | `(1.46, 1.34, 1.22)` | 交界路肩坡脚碎石裙边 |

---

## 四、贴坡花岗岩地质连接与倒石堆扇清单（`Z01_CONNECTION_GEOMETRY`，8 个）

全部为单连通全闭合流形，`open=0, nm=0, deg=0, incN=0, illegalIntra=0`，零竖直柱体/平盖观感：

| 对象名称 | 类型 | 顶点数 | 三角面数 | 真实接地/嵌入审计 |
|---|---|---:|---:|---|
| `Z01_CONN_01_Collar_SouthEscarp` | 贴坡角面花岗岩护领桥 | `960` | `1,916` | PASS（与 Z01 核心/地形真实嵌入） |
| `Z01_CONN_02_Collar_CentralProw` | 贴坡角面花岗岩护领桥 | `960` | `1,916` | PASS |
| `Z01_CONN_03_Collar_NorthWall` | 贴坡角面花岗岩护领桥 | `960` | `1,916` | PASS |
| `Z01_CONN_04_Collar_UpperBastion` | 贴坡角面花岗岩护领桥 | `960` | `1,916` | PASS |
| `Z01_CONN_05_TransRidgeCollar` | **跨区山脊地质过渡桥** | `960` | `1,916` | PASS（与 B0.1 基体/主岩真实嵌入 `1,885` 对三角） |
| `Z01_CONN_06_TransWallWedge` | **跨区岩壁地质过渡桥** | `960` | `1,916` | PASS（与 B0.1 基体/护领/岩壁真实嵌入 `1,701` 对三角） |
| `Z01_CONN_07_TalusFan_SouthCouloir` | 多级块面崩塌倒石堆扇 | `1,144` | `2,284` | PASS（边缘 `-1.15m` 潜入地形，零路边闪烁） |
| `Z01_CONN_08_TalusFan_NorthCouloir` | 多级块面崩塌倒石堆扇 | `1,144` | `2,284` | PASS |

---

## 五、局部风积雪验证体清单（`Z01_SNOW_TEST`，3 个新增 + 3 个保留 = 6/6 PASS）

全部通过未修改原版 `verify_snow_physics.verify_snow_object`（SHA-256：`0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd`）：

| 雪层名称 | 承雪天空敞露岩台 | 顶点数 / 三角面数 | 物理检测结果 |
|---|---|---:|---|
| `Z01_SNOW_01_MidTerrace` | `Z01_PRIM_06_UpperMidWall_A01`（`(46.0, 174.0, 55.2)`） | `468` / `932` | **PASS**（`max_hover=0.0m, float=0.0%, regions=0, nm=0, deg=0, selfInt=0`） |
| `Z01_SNOW_02_UpperShelf` | `Z01_PRIM_07_NorthBastionWall_D02`（`(36.5, 192.0, 52.5)`） | `686` / `1,368` | **PASS**（`max_hover=0.0m, float=0.0%, regions=0, nm=0, deg=0, selfInt=0`） |
| `Z01_SNOW_03_TransBench` | `Z01_PRIM_02_SouthRidgeCrest_D01`（`(50.5, 145.5, 46.1)`） | `526` / `1,048` | **PASS**（`max_hover=0.0m, float=0.0%, regions=0, nm=0, deg=0, selfInt=0`） |
| `R1_SNOW_ExitTerrace`（保留） | `R1_SEC_01_SnowTerrace_A02` | 既有冻结 | **PASS** |
| `SNOW_3A2AR_FG_Terrace`（保留） | `SEC_L_FG_HeroTerrace_A02` | 既有冻结 | **PASS** |
| `SNOW_3A2AR_Mid_Ledge`（保留） | `SEC_L_MG_HeroTerrace_A02` | 既有冻结 | **PASS** |

---

## 六、专用验收相机集合（`Z01_REVIEW_CAMERAS`，16 台，全部净空 PASS）

原有 33 台正式相机（`REVIEW_CAMERAS` 13 + `R1_REVIEW_CAMERAS` 12 + `R2_INSPECTION_CAMERAS` 8）及 B0.2 新增 16 台 `Z01_CAM_01..16` 共 **49 台既有正式相机 100% 零改动**（`camera_drifts = []`），且全部通过全场景岩壁/核心体净空审计（`16/16 PASS`）。

---

## 七、Stage 3A.2B.0.2R 增量精修清单（严格限定 Z-01，零重构整山）

> **约束核验**：B0.1 全部 `R1_*` 对象、`166` 个严格冻结对象、`8` 款共享源网格、`49` 台既有相机及 `9` 份历史保护文件（含 `v3a2b02.blend`）SHA-256 均 100% 零改动；全场景三角面净增 `+24,120`（≤ `+50,000` 预算）。

### 7.1 核心原地精修（`+0` 三角面）
- `Z01_GEO_Core_EastMid_Sculpted`：东北背坡（`X>64, Y>170`）平滑内收 `-12.1m` 至 `X=79.8m` 对齐冻结 B0.1 东麓 `X=80.0m`；SE 岩肩微锯齿区局域两轮弛豫；下中段（`Z=14..42m`）新增 6 道定向仅内削硬质花岗岩切面（保持 `34,876` 顶点 / `69,748` 面全闭合零自交）。

### 7.2 既有 Z-01 岩石实例位姿深度嵌入精修（14 个）
- 岩台与主壁融合：`Z01_SEC_04_SouthLedge_A02`、`Z01_SEC_01_SnowTerraceMid_A02`、`Z01_SEC_02_SnowShelfUpper_A02`、`Z01_PRIM_05_CentralProw_D02`、`Z01_PRIM_07_NorthBastionWall_D02`、`Z01_SEC_05_SouthRib_A05`、`Z01_SEC_06_NorthCouloirRib_A05`、`Z01_SEC_07_TransRib_A05`、`Z01_SEC_08_MidShearBlock_A04`（位移 `+2.0..+3.0m X`, `-1.8..-3.2m Z`，顺应 `-26°..-34°` 主断层倾角）；
- 路缘碎石黑缝消除：`Z01_TAL_02_MidFootBlock_A04`（`-0.95m Z`）、`Z01_TAL_05/06/07/08`（`-0.55..-0.65m Z`）。

### 7.3 新增/重建地质连接体（`Z01_CONNECTION_GEOMETRY` 扩至 11 个，全部全闭合流形）
| 对象名称 | 变更类型 | 顶点数 | 三角面数 | 地质职责与接触审计 |
|---|---|---:|---:|---|
| `Z01_CONN_06_TransWallWedge` | 重建加厚 | `960` | `1,916` | `-27°` 跨区岩壁桥接（与 B0.1 真实嵌入 `1,734` 对三角） |
| `Z01_CONN_09_BackSlope_ContinuityBridge` | **新建** | `1,904` | `3,804` | `X=[56..79.8], Y=[188..224]` 6 平面切削背坡连续桥（与 Z-01 咬合 `1,522` 对、与 B0.1 咬合 `999` 对，彻底消除背坡竖直折痕） |
| `Z01_CONN_10_MidWall_FusionWedge` | **新建** | `960` | `1,916` | 中段岩壁与核心交界定向融合楔（`-30°`） |
| `Z01_CONN_11_TalusFan_MidApron` | **新建** | `1,144` | `2,284` | 中段山脚多级块面缓冲倒石堆扇（道路 100% 净空） |

### 7.4 新增重力分级山脚碎岩实例（`Z01_TALUS_TRANSITION` 扩至 11 个，全部复用冻结源网格）
| 实例名称 | 共享源网格 | 世界坐标 `(X, Y)` | 潜深 / 缩放 | 接地审计 |
|---|---|---|---|---|
| `Z01_TAL_09_MidApronUpperBlock_A04` | `ROCK_A04_FracturedBoulder` | `(34.8, 165.0)` | `2.85m` / `(1.36, 1.24, 1.20)` | PASS |
| `Z01_TAL_10_MidApronSlab_A04` | `ROCK_A04_FracturedBoulder` | `(29.8, 154.0)` | `2.35m` / `(1.18, 1.08, 1.02)` | PASS |
| `Z01_TAL_11_MidApronScree_A06` | `ROCK_A06_TalusScreeCluster` | `(25.8, 162.5)` | `1.65m` / `(1.42, 1.30, 1.15)` | PASS |

### 7.5 同步重算 Z-01 风积雪（`Z01_SNOW_TEST`，原版未改 `verify_snow_physics` 6/6 PASS）
- `Z01_SNOW_01_MidTerrace`（`932` 面）、`Z01_SNOW_02_UpperShelf`（`1,288` 面）、`Z01_SNOW_03_TransBench`（`1,052` 面）全部 `max_hover=0.0m, float=0.0%, regions=0, nm=0, deg=0, selfInt=0` PASS。

---

## 八、Stage 3A.2B.1A 西岸北段（`Z-02A`）新增资产清单

> **施工范围**：`X=[-95.0, -10.0]m, Y=[185.0, 255.0]m`（南/北/西实心咬合 `Y∈[178,263], X∈[-102,-10]`）；归档 13 个旧 Z-02A 岩体至 `Z02A_BASELINE_REFERENCE`（`-81,776` 面）；仅局部内凹 `GEO_Core_03 / GEO_Core_05` 内区 `428` 顶点（区外 `0.000m` 漂移）。东岸 `B0.1 (R1_*)`、`Z-01 (Z01_*)`、`213` 严格冻结对象、`8` 共享岩源与 `49` 既有相机 100% 零改动。

### 8.1 独立西岸花岗岩核心（`Z02A_GEOLOGY_CORE`，1 个）
- `Z02A_GEO_Core_WestNorth_Sculpted`：`25,956` 顶点 / `51,908` 三角面，`maxZ=114.80m`，`+22°→+28°` 反向共轭走向 + 47 平面连续内削 + `13.0°` 锐边，单连通全闭合零自交。

### 8.2 三级西岸岩体实例（20 个，100% 复用 8 款冻结共享源网格，`floating=0`）
- **一级主岩体（`Z02A_PRIMARY_STRATA`，7 个）**：`Z02A_PRIM_01_NorthBastionCrown_D01`、`Z02A_PRIM_02_SouthBendBastion_D01`、`Z02A_PRIM_03_NorthAreteSpur_A03`、`Z02A_PRIM_04_LowerBendCliff_A01`、`Z02A_PRIM_05_CentralCirqueWall_D02`、`Z02A_PRIM_06_UpperNorthWall_A01`、`Z02A_PRIM_07_ExitGateButtress_D02`；
- **二级次级岩层（`Z02A_SECONDARY_FRACTURES`，7 个）**：`Z02A_SEC_01_SouthSnowTerrace_A02`、`Z02A_SEC_02_CirqueSnowShelf_A02`、`Z02A_SEC_03_NorthGateBench_A02`、`Z02A_SEC_04_SouthCouloirRib_A05`、`Z02A_SEC_05_NorthCouloirRib_A05`、`Z02A_SEC_06_SouthTransitionBlock_A04`、`Z02A_SEC_07_UpperShearBlock_A04`；
- **三级坡脚碎岩（`Z02A_TALUS_TRANSITION`，6 个，道路零侵入）**：`Z02A_TAL_01_SouthFootBlock_A04`、`Z02A_TAL_02_MidCouloirBlock_A04`、`Z02A_TAL_03_NorthGateBlock_A04`、`Z02A_TAL_04_SouthRoadScree_A06`、`Z02A_TAL_05_MidBendScree_A06`、`Z02A_TAL_06_NorthExitScree_A06`。

### 8.3 全闭合地质连接与倒石堆扇（`Z02A_CONNECTION_GEOMETRY`，8 个，均 `open=0, nm=0, deg=0, intra=0`）
- `Z02A_CONN_01_Collar_SouthBend`（`1,916` 面）、`Z02A_CONN_02_Collar_CentralCirque`（`1,916` 面）、`Z02A_CONN_03_Collar_NorthWall`（`1,916` 面）、`Z02A_CONN_04_TransBridge_South`（`1,916` 面）、`Z02A_CONN_05_TransBridge_North`（`1,916` 面）、`Z02A_CONN_06_BackSlope_WestBridge`（`2,236` 面）、`Z02A_CONN_07_TalusFan_SouthCouloir`（`2,108` 面）、`Z02A_CONN_08_TalusFan_NorthGate`（`2,108` 面）。

### 8.4 局部风积雪验证体（`Z02A_SNOW_TEST`，5 个新增 + 6 个保留 = 11/11 PASS）
- `Z02A_SNOW_01_SouthTerrace`（`1,124` 面）、`Z02A_SNOW_02_CirqueBench`（`1,204` 面）、`Z02A_SNOW_03_MidWallShelf`（`1,044` 面）、`Z02A_SNOW_04_NorthUpperBench`（`980` 面）、`Z02A_SNOW_05_FootApronDrift`（`1,384` 面），全部通过未改版 `verify_snow_physics.py`。

### 8.5 专用验收相机（`Z02A_REVIEW_CAMERAS`，16 台全净空 PASS）
- 新增 `Z02A_CAM_01..16`（16/16 净空 PASS），既有 `49` 台正式相机 100% 零改动。

---

## 九、Stage 3A.2B.1B 性能优化（B1B.0）与西岸南段（`Z-02B`）新增资产清单

> **施工范围（经工程核验）**：`X=[-95.0, +4.0]m, Y=[115.0, 185.0]m`（含三向实心咬合 `X∈[-102,-5], Y∈[108,193]`）；归档 12 个旧 Z-02B 岩体至 `Z02B_BASELINE_REFERENCE`（`-75,766` 面）；仅局部内凹 `GEO_Core_03 / GEO_Core_01` 内区 `500` 顶点（区外 `0.000m` 漂移）。东岸 `B0.1 (R1_*)`、`Z-01 (Z01_*)`、西岸北段 `Z-02A (Z02A_*)`、`225` 严格冻结对象、`8` 原始共享岩源与 `65` 既有相机 100% 零改动。

### 9.1 B1B.0 独立远景 `LOD1_Far` 网格（4 个新建全闭合，仅替换 23 个非冻结远景背景岩体，释放 `109,240` 面）
- `ROCK_D01_LOD1_Far`（`2,180` 面，27.6%）、`ROCK_D02_LOD1_Far`（`2,170` 面，28.4%）、`ROCK_A01_LOD1_Far`（`1,704` 面，30.0%）、`ROCK_A03_LOD1_Far`（`1,738` 面，29.0%），全部单连通全闭合 `open=0, nm=0, deg=0, incN=0, intra=0`。

### 9.2 独立西岸南段花岗岩核心（`Z02B_GEOLOGY_CORE`，1 个）
- `Z02B_GEO_Core_WestSouth_Sculpted`：`17,662` 顶点 / `35,320` 三角面，`maxZ=95.38m`，`+16°→+22°` 渐变共轭走向，360° 有机外轮廓与未改外翼核心无缝高程融合，主动包覆冻结 `Z02A_CONN_04_TransBridge_South` 南裙，单连通全闭合零自交。

### 9.3 三级西岸南段岩体实例（18 个，100% 只读复用 8 款冻结共享源网格，`floating=0`）
- **一级主岩体（`Z02B_PRIMARY_STRATA`，6 个）**：`Z02B_PRIM_01_NorthLinkBastion_D01`、`Z02B_PRIM_02_SouthSpurCrown_D01`、`Z02B_PRIM_03_CentralBendWall_A01`、`Z02B_PRIM_04_MidEscarpProw_D02`、`Z02B_PRIM_05_NorthTransCliff_D02`、`Z02B_PRIM_06_SouthFaultWall_A01`；
- **二级次级岩层（`Z02B_SECONDARY_FRACTURES`，6 个）**：`Z02B_SEC_01_SouthTerrace_A02`、`Z02B_SEC_02_MidBendBench_A02`、`Z02B_SEC_03_NorthTransLedge_A02`、`Z02B_SEC_04_MidCouloirRib_A05`、`Z02B_SEC_05_NorthTransRib_A05`、`Z02B_SEC_06_UpperShearBlock_A04`；
- **三级坡脚碎岩（`Z02B_TALUS_TRANSITION`，6 个，道路零侵入 `minClear=8.89m`）**：`Z02B_TAL_01_SouthFootBlock_A04`、`Z02B_TAL_02_MidBendBlock_A04`、`Z02B_TAL_03_NorthTransBlock_A04`、`Z02B_TAL_04_SouthRoadScree_A06`、`Z02B_TAL_05_MidBendScree_A06`、`Z02B_TAL_06_NorthExitScree_A06`。

### 9.4 全闭合地质连接与倒石堆扇（`Z02B_CONNECTION_GEOMETRY`，7 个，均 `open=0, nm=0, deg=0, intra=0`）
- `Z02B_CONN_01_Collar_MidBend`（`1,916` 面）、`Z02B_CONN_02_Collar_NorthWall`（`1,916` 面）、`Z02B_CONN_03_Collar_SouthWall`（`1,916` 面）、`Z02B_CONN_04_TransBridge_NorthZ02A`（`1,916` 面，直接咬合冻结 Z02A `836` 对）、`Z02B_CONN_05_TransBridge_SouthFG`（`1,916` 面）、`Z02B_CONN_06_TalusFan_MidCouloir`（`2,108` 面）、`Z02B_CONN_07_TalusFan_NorthCouloir`（`2,108` 面）。

### 9.5 极坐标平滑边缘风积雪（`Z02B_SNOW_TEST`，4 个新增 + 11 个保留 = 15/15 PASS）
- `Z02B_SNOW_01_SouthBendShelf`（`1,584` 面，锯齿拐点 `0`）、`Z02B_SNOW_02_CentralBendDrift`（`1,584` 面，锯齿拐点 `0`）、`Z02B_SNOW_03_NorthLinkBench`（`1,584` 面，锯齿拐点 `2`）、`Z02B_SNOW_04_UpperSpurDrift`（`1,584` 面，锯齿拐点 `0`），全部通过原版未改 `verify_snow_physics.py`（`15/15 PASS`）。

### 9.6 专用验收相机（`Z02B_REVIEW_CAMERAS`，16 台全净空 PASS）
- 新增 `Z02B_CAM_01..16`（`16/16` 净空 PASS），既有 `65` 台正式相机 100% 零改动。
