# Stage 3A.2A-R.1 局部山体地质融合资产清单（GEOLOGY_FUSION_MANIFEST）

> **阶段**：Stage 3A.2A-R.1（山体表面地质结构精修与融合验证）  
> **工程文件**：`dragonspine_geology_fusion_v3a2ar1.blend`（Git LFS 托管）  
> **工程 SHA-256**：`746ba8b1f8c0438925c935fb49e644a829a302d984ca2dc48b5fdc706ff15471`  
> **基线工程**：`dragonspine_canyon_blockout_v3a2ar.blend`（SHA-256：`f3017ce24beb4afc08f944a27b0181e51cb06a15de8a2052b825650cfc1aafbc`，零覆盖、零改动）  
> **分支**：`stage-3a2ar1-geology-fusion`（基于 `bc9bbfc90601873098fc90ac55af91ea5e81fd31` 独立创建）  
> **测试区域范围（严格限定，外部 100% 零改动）**：  
> - **世界坐标包围盒**：`X = [+10.0, +80.0]m`（坡面进深 `70.0m`），`Y = [204.0, 262.0]m`（沿峡谷方向主聚焦 `50.0m` + 两侧 `4.0m` 自然过渡带），`Z = [12.5, 103.5]m`（自谷底道路至东侧出口锯齿山脊高差约 `91.0m`）  
> - **选区位置**：峡谷出口东翼典型问题区（3A.2A-R 验收中光滑沙丘核心体、孤立贴片岩石与出口山脊残缺暴露最严重的迎光迎检面，涵盖 `GEO_Core_04` / `GEO_Core_06` 交界、主断崖、岩层转折、山脊线、山脚倒石堆与谷底道路过渡）

---

## 1. Collection 组织结构（`R1_TEST_REGION`）

| Collection | 对象数 | 角色说明 | 渲染默认状态 |
|---|---:|---|---|
| `R1_BASELINE_REFERENCE` | 12 | 完整封存 3A.2A-R 测试区内未修改的 10 个旧岩石实例与 2 个旧核心体克隆（`BASE_*`），专用于同机位前后对照 | 隐藏（仅 Baseline / Core Before 对照开启） |
| `R1_GEOLOGY_CORE` | 1 | `R1_GEO_Core_ExitEast_Sculpted`：分段平面多面体花岗岩解理雕刻核心体（闭合流形，36,604 三角面） | 开启 |
| `R1_PRIMARY_STRATA` | 7 | 沿 `-26°` 主断层走向深度嵌入（35–48%）的主断层岩壁与山脊峰角（共享 `D02`/`A01`/`D01`/`A03`） | 开启 |
| `R1_SECONDARY_FRACTURES` | 8 | 阶梯承雪岩台、共轭二面角岩肋与次级崩裂岩块（共享 `A02`/`A05`/`A04`） | 开启 |
| `R1_CONNECTION_GEOMETRY` | 6 | 4 个定制平面花岗岩护领过渡桥 + 2 个定向冲沟重力倒石堆锥（全闭合流形，单件 1,580 三角面） | 开启 |
| `R1_TALUS_TRANSITION` | 8 | 按重力分选布置的坡脚崩塌大块（`A04`×3）与下坡碎石裙（`A06`×5），沿 29° 倒石堆顺坡俯倾落座 | 开启 |
| `R1_SNOW_TEST` | 1 | `R1_SNOW_ExitTerrace`：纯露天局部积雪回归验证体（位于 `R1_SEC_01_SnowTerrace_A02` 承雪台面） | 默认隐藏（仅 `SnowRock_Local_Test.png` 开启） |
| `R1_SCALE_REFERENCE` | 1 | `R1_REF_Human_175cm_Foot`：`1.75m` 人物尺度标尺，位于 `(11.5, 224.0)` 谷底倒石堆前缘 | 开启 |
| `R1_REVIEW_CAMERAS` | 12 | 全部 12 台 R1 专用评审相机，100% 固化保存在 `.blend` 内且全部通过开阔空间 BVH 净空校验 | 相机对象 |

---

## 2. 共享岩石基础网格拓扑（全部零重建、零篡改）

| 资产 | 共享网格名称 | 顶点数 | 三角面数 | XYZ 尺寸 (m) | 连通分量 | 闭合流形 | 开口/非流形/退化/法线异常 | 非法网格内自交 |
|---|---|---:|---:|---|---:|:---:|---:|---:|
| A01 | `ROCK_A01_TiltedFaultWall` | 2,841 | 5,680 | `14.01 × 13.25 × 12.71` | 1 | True | `0 / 0 / 0 / 0` | 0 |
| A02 | `ROCK_A02_SteppedTerrace` | 3,101 | 6,200 | `11.11 × 12.38 × 3.86` | 1 | True | `0 / 0 / 0 / 0` | 0 |
| A03 | `ROCK_A03_JaggedRidgePeak` | 3,001 | 5,998 | `10.93 × 9.64 × 13.43` | 1 | True | `0 / 0 / 0 / 0` | 0 |
| A04 | `ROCK_A04_FracturedBoulder` | 2,696 | 5,396 | `14.56 × 6.75 × 4.94` | 1 | True | `0 / 0 / 0 / 0` | 0 |
| A05 | `ROCK_A05_ErodedPillar` | 2,348 | 4,700 | `9.87 × 9.22 × 10.53` | 1 | True | `0 / 0 / 0 / 0` | 0 |
| A06 | `ROCK_A06_TalusScreeCluster` | 2,705 | 5,400 | `8.46 × 5.79 × 2.09` | 5 | True | `0 / 0 / 0 / 0` | 0（注：479 对为合法多岩块间接触） |
| D01 | `ROCK_D01_StratifiedRidgeMass` | 3,954 | 7,908 | `20.30 × 18.04 × 20.60` | 1 | True | `0 / 0 / 0 / 0` | 0 |
| D02 | `ROCK_D02_FracturedCliffEscarpment` | 3,805 | 7,632 | `18.93 × 14.99 × 19.32` | 1 | True | `0 / 0 / 0 / 0` | 0 |

---

## 3. R1 新建局部地质核心体与连接网格拓扑（7 件全闭合零缺陷）

| 对象名称 | 所属 Collection | 顶点数 | 三角面数 | XYZ 尺寸 (m) | 闭合流形 | 开口/非流形/退化/法线异常 | 非法网格内自交 | 核心体/地面真实接触三角对 |
|---|---|---:|---:|---|:---:|---:|---:|---|
| `R1_GEO_Core_ExitEast_Sculpted` | `R1_GEOLOGY_CORE` | 18,304 | 36,604 | `70.00 × 58.00 × 121.75` | True | `0 / 0 / 0 / 0` | 0 | 局部主体核心体（底部深埋） |
| `R1_CONN_01_Collar_SouthWall` | `R1_CONNECTION_GEOMETRY` | 792 | 1,580 | `27.13 × 25.29 × 54.98` | True | `0 / 0 / 0 / 0` | 0 | Core `480` / Terrain `106`（PASS） |
| `R1_CONN_02_Collar_CentralProw` | `R1_CONNECTION_GEOMETRY` | 792 | 1,580 | `33.63 × 30.80 × 70.32` | True | `0 / 0 / 0 / 0` | 0 | Core `646` / Terrain `38`（PASS） |
| `R1_CONN_03_Collar_NorthWall` | `R1_CONNECTION_GEOMETRY` | 792 | 1,580 | `32.18 × 30.03 × 76.07` | True | `0 / 0 / 0 / 0` | 0 | Core `560` / Terrain `32`（PASS） |
| `R1_CONN_04_Collar_UpperRidge` | `R1_CONNECTION_GEOMETRY` | 792 | 1,580 | `33.06 × 30.73 × 73.72` | True | `0 / 0 / 0 / 0` | 0 | Core `812` / Terrain `0`（PASS） |
| `R1_CONN_05_TalusCone_MainCouloir` | `R1_CONNECTION_GEOMETRY` | 792 | 1,580 | `22.13 × 21.69 × 15.41` | True | `0 / 0 / 0 / 0` | 0 | Core `467` / Terrain `166`（PASS） |
| `R1_CONN_06_TalusCone_NorthCouloir` | `R1_CONNECTION_GEOMETRY` | 792 | 1,580 | `20.20 × 20.26 × 14.00` | True | `0 / 0 / 0 / 0` | 0 | Core `277` / Terrain `166`（PASS） |

---

## 4. 测试区 23 个岩石实例地质用途与真实三角嵌入审计

> 注：所有数值均来自 `renders/stage_3a2ar1/geology_connection_audit.json` 的真实世界坐标 BVH 三角相交审计（绝不以 AABB 重叠充当融合成功）。

| 实例名称 | 层级 Collection | 资产 | 结构用途 | 缩放 `(X,Y,Z)` | 核心体真实接触三角对 | 地面接触三角对 | 连接桥接触三角对 | 邻接岩块真实接触数 (vs AABB) | 支撑状态 |
|---|---|---|---|---|---:|---:|---:|---:|:---:|
| `R1_PRIM_01_SouthFaultWall_D02` | `R1_PRIMARY_STRATA` | D02 | 南段主断层岩壁 | `(1.72, 1.54, 1.98)` | 1,282 | 335 | 1,144 | `8 / 12` | PASS |
| `R1_PRIM_02_CentralProw_D02` | `R1_PRIMARY_STRATA` | D02 | 中段断层突出岩角 | `(1.82, 1.62, 2.05)` | 1,103 | 0 | 1,327 | `7 / 11` | PASS |
| `R1_PRIM_03_NorthExitWall_A01` | `R1_PRIMARY_STRATA` | A01 | 北出口主倾斜断崖 | `(2.15, 1.88, 2.25)` | 795 | 0 | 785 | `3 / 5` | PASS |
| `R1_PRIM_04_MidStrataTurn_A01` | `R1_PRIMARY_STRATA` | A01 | 中层岩层转折面 | `(2.25, 1.98, 2.20)` | 856 | 0 | 807 | `6 / 8` | PASS |
| `R1_PRIM_05_UpperBastion_D01` | `R1_PRIMARY_STRATA` | D01 | 上部山脊主堡垒岩体 | `(1.76, 1.56, 1.82)` | 1,398 | 0 | 1,603 | `5 / 8` | PASS |
| `R1_PRIM_06_RidgeCrestHorn_A03` | `R1_PRIMARY_STRATA` | A03 | 东出口主锯齿峰角 | `(2.25, 1.98, 2.35)` | 617 | 0 | 593 | `0 / 1` | PASS |
| `R1_PRIM_07_SouthRidgeSpur_A03` | `R1_PRIMARY_STRATA` | A03 | 南翼次山脊锋刃 | `(2.10, 1.85, 2.15)` | 543 | 0 | 0 | `0 / 2` | PASS |
| `R1_SEC_01_SnowTerrace_A02` | `R1_SECONDARY_FRACTURES` | A02 | 坡脚露天承雪岩台 | `(1.75, 1.64, 1.75)` | 392 | 234 | 1,003 | `6 / 7` | PASS |
| `R1_SEC_02_SouthBench_A02` | `R1_SECONDARY_FRACTURES` | A02 | 南端坡脚阶梯岩台 | `(1.68, 1.56, 1.68)` | 567 | 200 | 541 | `2 / 5` | PASS |
| `R1_SEC_03_MidShelf_A02` | `R1_SECONDARY_FRACTURES` | A02 | 中坡横向层间岩阶 | `(1.82, 1.68, 1.80)` | 335 | 0 | 564 | `5 / 5` | PASS |
| `R1_SEC_04_NorthGateLedge_A02` | `R1_SECONDARY_FRACTURES` | A02 | 北出口门廊岩台 | `(1.88, 1.75, 1.88)` | 138 | 258 | 281 | `2 / 4` | PASS |
| `R1_SEC_05_DihedralRib1_A05` | `R1_SECONDARY_FRACTURES` | A05 | 中下段侵蚀二面角岩肋 | `(1.62, 1.48, 2.02)` | 337 | 0 | 810 | `5 / 5` | PASS |
| `R1_SEC_06_DihedralRib2_A05` | `R1_SECONDARY_FRACTURES` | A05 | 中上段侵蚀二面角岩肋 | `(1.68, 1.54, 2.08)` | 357 | 0 | 830 | `3 / 5` | PASS |
| `R1_SEC_07_FractureBlock1_A04` | `R1_SECONDARY_FRACTURES` | A04 | 中坡崩裂转角块体 | `(1.65, 1.52, 1.68)` | 384 | 0 | 1,486 | `4 / 7` | PASS |
| `R1_SEC_08_FractureBlock2_A04` | `R1_SECONDARY_FRACTURES` | A04 | 上坡山脊前缘裂块 | `(1.85, 1.68, 1.85)` | 576 | 0 | 962 | `2 / 6` | PASS |
| `R1_TAL_01_CouloirBlock_A04` | `R1_TALUS_TRANSITION` | A04 | 主冲沟口崩落大块 | `(1.36, 1.24, 1.24)` | 421 | 252 | 992 | `3 / 7` | PASS |
| `R1_TAL_02_ProwFootBlock_A04` | `R1_TALUS_TRANSITION` | A04 | 中段岩角坡脚大块 | `(1.32, 1.22, 1.20)` | 213 | 355 | 577 | `5 / 7` | PASS |
| `R1_TAL_03_NorthBlock_A04` | `R1_TALUS_TRANSITION` | A04 | 北冲沟口崩落大块 | `(1.38, 1.26, 1.22)` | 186 | 102 | 660 | `3 / 6` | PASS |
| `R1_TAL_04_FanScree1_A06` | `R1_TALUS_TRANSITION` | A06 | 主扇南侧碎石群 | `(1.46, 1.34, 1.24)` | 113 | 203 | 734 | `3 / 5` | PASS |
| `R1_TAL_05_FanScree2_A06` | `R1_TALUS_TRANSITION` | A06 | 主扇前缘碎石群（近人物） | `(1.42, 1.30, 1.20)` | 489 | 310 | 370 | `2 / 7` | PASS |
| `R1_TAL_06_RoadShoulder_A06` | `R1_TALUS_TRANSITION` | A06 | 道路东肩碎岩过渡 | `(1.44, 1.32, 1.22)` | 0 | 84 | 541 | `3 / 7` | PASS |
| `R1_TAL_07_NorthFan1_A06` | `R1_TALUS_TRANSITION` | A06 | 北扇中段碎石群 | `(1.48, 1.36, 1.24)` | 302 | 189 | 339 | `3 / 5` | PASS |
| `R1_TAL_08_NorthFan2_A06` | `R1_TALUS_TRANSITION` | A06 | 北扇外缘碎石群 | `(1.50, 1.38, 1.26)` | 166 | 100 | 322 | `2 / 3` | PASS |

- **汇总统计**：测试区共 `32` 个网格对象（含核心体、23 岩石实例、6 连接体、1 积雪体、1 人物参考），共 `183,552` 三角面；全场景共 `171` 活跃网格对象 / `30` 唯一网格数据块 / `1,126,784` 实例化三角面。
- **接触区分统计**：邻接岩石 AABB 重叠 `69` 对 vs 真实三角接触 `41` 对（过滤 `28` 对假接触）；跨对象有意嵌入三角对 `46,599` 对；单网格非法自交 **`0`** 对；悬空岩石 **`0`**；未接地碎石 **`0`**。

---

## 5. 12 台固化评审相机清单（全部保存于 `.blend`，12/12 PASS）

| 相机名称 | 投影 | 焦距/正交宽 | 世界坐标 `(X, Y, Z)` | 实测最近障碍净空 | 状态 |
|---|---|---|---:|---:|:---:|
| `R1_CAM_01_Overview` | PERSP | `20.0 mm` | `(-44.0, 144.0, 96.0)` | `113.07 m` | PASS |
| `R1_CAM_02_Front` | PERSP | `22.0 mm` | `(-32.0, 232.0, 52.0)` | `49.72 m` | PASS |
| `R1_CAM_03_Back` | PERSP | `28.0 mm` | `(136.0, 292.0, 124.0)` | `66.21 m` | PASS |
| `R1_CAM_04_Oblique` | PERSP | `24.0 mm` | `(-22.0, 298.0, 78.0)` | `64.76 m` | PASS |
| `R1_CAM_05_Top` | ORTHO | `114.0 m` | `(44.0, 233.0, 220.0)` | 正交俯视 | PASS |
| `R1_CAM_06_HumanEye` | PERSP | `22.0 mm` | `(-3.5, 190.0, 15.01)` | `19.62 m` | PASS |
| `R1_CAM_07_ConnCloseup01` | PERSP | `38.0 mm` | `(2.0, 212.0, 36.0)` | `21.47 m` | PASS |
| `R1_CAM_08_ConnCloseup02` | PERSP | `38.0 mm` | `(-2.0, 246.0, 62.0)` | `22.77 m` | PASS |
| `R1_CAM_09_FaultStrata` | PERSP | `40.0 mm` | `(-6.0, 198.0, 52.0)` | `38.50 m` | PASS |
| `R1_CAM_10_RidgeSilhouette` | PERSP | `28.0 mm` | `(-20.0, 224.0, 46.0)` | `39.13 m` | PASS |
| `R1_CAM_11_FootTransition` | PERSP | `28.0 mm` | `(0.5, 202.0, 15.95)` | `10.34 m` | PASS |
| `R1_CAM_12_SnowTest` | PERSP | `38.0 mm` | `(8.41, 214.94, 25.25)` | `10.54 m` | PASS |

---

## 6. 测试区外零改动与历史工程保护证明

- **测试区外活跃对象核查**：`139 / 139` 个外部对象存在且变换漂移 = `0`。
- **边界跨区核心体外部顶点逐点核查**：
  - `GEO_Core_04_Right_MG_FaultSpur`：区外 `6,990` 个顶点，`0` 个改动（仅区内缩进 `392` 个内部顶点以让位给雕刻核心体）。
  - `GEO_Core_06_Back_East_PeakRange`：区外 `7,466` 个顶点，`0` 个改动（仅区内缩进 `196` 个内部顶点）。
- **受保护基线 SHA-256 校验**：
  - `verify_snow_physics.py`：`0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd`（100% 未修改）
  - `dragonspine_canyon_blockout_v3a2ar.blend`：`f3017ce24beb4afc08f944a27b0181e51cb06a15de8a2052b825650cfc1aafbc`（100% 未覆盖）
  - `dragonspine_canyon_blockout_v3a2a.blend`：`95567855c3ca90bf94336a2af883c24c48273e11d3b92d43433a2c12c78bd58e`（100% 未覆盖）
  - `dragonspine_rock_library_v3a1r1.blend`：`ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490`（100% 未覆盖）
  - `dragonspine_final_v2f.blend`：`004aabebb9f8d85393d281e28a9f906c3919aac8c1a9231d5ea4dbeb97c6373b`（100% 未覆盖）
