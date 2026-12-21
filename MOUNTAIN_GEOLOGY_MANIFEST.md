# Mountain Geology Manifest — Stage 3A.2A-R

> **工程文件**：`dragonspine_canyon_blockout_v3a2ar.blend`（SHA-256：`f3017ce24beb4afc08f944a27b0181e51cb06a15de8a2052b825650cfc1aafbc`）  
> **开发分支**：`stage-3a2ar-geology-refinement`（基于 Stage 3A.2A 基线 `894b7d0ab3e66968de708fd55e8bb66dcaa96972` 独立创建）  
> **构建脚本**：`build_canyon_v3a2ar.py`  
> **审计脚本**：`verify_canyon_v3a2ar.py`  
> **源资产库**：`dragonspine_rock_library_v3a1r1.blend`（只读复用，未修改，SHA-256：`ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490`）

---

## 一、三级地质结构总览（3-Tier Geological Architecture）

为根治 Stage 3A.2A 人工评审（68/100）暴露的 P0「平坦底板上排列巨型岩石（沙盘感）」与 P1「高倍缩放岩石肥皂化/岩壁拼装孤立感」问题，本阶段重构为**三级地质结构**：

| 层级 | 对应 Blender Collection | 组成对象 | 地质职能与构造原则 |
|---|---|---|---|
| **一级：分区山体地质主体** | `CANYON_GEOLOGY_CORE`（6 个）<br>`BACKGROUND_EXTENSION`（3 个） | 9 个手工控制脊线、斜交构造网格、完全闭合流形的分区山地核心体 | 建立连续山脚至山顶的宏观体积、非对称主脊与支脊、24°–28° 连续阶梯岩层；在峡谷通行带内侧退让 `rhw + 12.5m` 位于正式岩壁之后，仅承担宏观体积与山体延伸，绝不以大面积光滑斜坡遮挡峡谷近景岩壁。 |
| **二级：主要断层岩壁与山脊岩群** | `PRIMARY_FAULT_WALLS`（36 实例）<br>`PRIMARY_MOUNTAIN_MASSES`（34 实例） | 复用的 `A01/A03` + 2 款非破坏性派生多岩峰资产 `D01`/`D02` | 峡谷下层主断层岩壁直接落座于 `TERRAIN_PATH` 并向上与后方退让山体主体咬合，彻底封闭 `Y=135–165m` 左侧缺口与出口垭口；山脊岩群沿主脊与侧向支脊组成连续咬合的岩脊链（最大缩放严格控制在 `2.85×`，零孤立岩包）。 |
| **三级：次级岩层、连接楔块与坡脚碎岩过渡** | `SECONDARY_ROCK_LAYERS`（20 实例）<br>`GEOLOGY_CONNECTIONS`（18 实例）<br>`TALUS_TRANSITIONS`（24 实例）<br>`TERRAIN_PATH`（1 实体） | `A02`/`A04`/`A05`/`A06` + 雕刻微起伏谷底与实心基座裙边 | 全部坡脚碎岩（`A06`/`A04`）与低位岩台（`A02`/`A05`）严格落座于 `TERRAIN_PATH` 曲折路肩（零悬空跳板感），封堵岩壁转折暗缝，并支撑 2 处露天承雪回归测试。 |

---

## 二、一级山体核心体清单（9 个分区闭合流形网格）

全部 9 个分区地质核心体均采用斜交走向 `(u, v)` 网格 + 显式非对称脊线 + 连续阶梯岩层构造，拓扑全为 `closed=True, open=0, nm=0, deg=0, incN=0, illegalIntra=0`。

| 网格名称 | 所属 Collection | 走向角 | 网格旋转角 | 顶点数 | 三角面数 | 包围盒 XYZ（m） | 区域职责 |
|---|---|---:|---:|---:|---:|---|---|
| `GEO_Core_01_Left_FG_Massif` | `CANYON_GEOLOGY_CORE` | `+28°` | `+14°` | 6,032 | 12,060 | `268.6 × 245.3 × 74.3` | 左侧近景主山体及西南/西北侧向支脊 |
| `GEO_Core_02_Right_FG_Flank` | `CANYON_GEOLOGY_CORE` | `-24°` | `-16°` | 6,032 | 12,060 | `273.2 × 251.3 × 66.7` | 右侧近景低位阶梯山坡（与左山体形成强不对称） |
| `GEO_Core_03_Left_MG_Bastion` | `CANYON_GEOLOGY_CORE` | `+26°` | `+12°` | 7,424 | 14,844 | `323.8 × 293.0 × 108.0` | 左侧中景高耸山体堡垒，无缝闭合 `Y=135–165m` 缺口 |
| `GEO_Core_04_Right_MG_FaultSpur` | `CANYON_GEOLOGY_CORE` | `-25°` | `-14°` | 7,424 | 14,844 | `329.7 × 300.6 × 106.4` | 右侧中景突伸断层山嘴（驱动 S 形弯道视线）与东侧山体 |
| `GEO_Core_05_Back_West_PeakRange` | `CANYON_GEOLOGY_CORE` | `+28°` | `+18°` | 7,680 | 15,356 | `416.1 × 390.4 × 164.2` | 后部西侧高山主峰脊线，自然承接左中景延伸至 V 形天际线 |
| `GEO_Core_06_Back_East_PeakRange` | `CANYON_GEOLOGY_CORE` | `-26°` | `-18°` | 7,680 | 15,356 | `416.1 × 390.4 × 164.3` | 后部东侧错位高山峰脊，与西峰共同构筑远景地标视觉通道 |
| `GEO_Ext_07_Far_Saddle_Horizon` | `BACKGROUND_EXTENSION` | `+16°` | `+5°` | 5,544 | 11,084 | `616.4 × 311.0 × 155.6` | 远景中央垭口与深远背景天际线山脉（消除峰后空白区） |
| `GEO_Ext_08_Outer_West_Slopes` | `BACKGROUND_EXTENSION` | `+24°` | `+11°` | 6,336 | 12,668 | `392.8 × 582.6 × 134.2` | 西侧外围低山丘陵与斜坡延伸（消除鸟瞰/俯视沙盘边缘） |
| `GEO_Ext_09_Outer_East_Slopes` | `BACKGROUND_EXTENSION` | `-23°` | `-10°` | 6,336 | 12,668 | `350.3 × 557.9 × 123.4` | 东侧外围低山丘陵与斜坡延伸（消除鸟瞰/俯视沙盘边缘） |

---

## 三、岩石资产清单（6 款基础 CC0 资产 + 2 款非破坏性派生资产）

### 3.1 基础岩石库（只读复用自 `dragonspine_rock_library_v3a1r1.blend`，零覆盖）

| 编号 | 网格名称 | 许可来源 | 顶点数 | 面数 | 包围盒 XYZ（m） | 连通块 | 闭合/非流形/退化/非法自交 | 场景实例数 |
|---|---|---|---:|---:|---|---:|---|---:|
| `A01` | `ROCK_A01_TiltedFaultWall` | Poly Haven CC0（3A.1R.1） | 2,841 | 5,680 | `14.01 × 13.25 × 12.71` | 1 | `True / 0 / 0 / 0` | 21 |
| `A02` | `ROCK_A02_SteppedTerrace` | Poly Haven CC0（3A.1R.1） | 3,101 | 6,200 | `11.11 × 12.38 × 3.86` | 1 | `True / 0 / 0 / 0` | 14 |
| `A03` | `ROCK_A03_JaggedRidgePeak` | Poly Haven CC0（3A.1R.1） | 3,001 | 5,998 | `10.93 × 9.64 × 13.43` | 1 | `True / 0 / 0 / 0` | 20 |
| `A04` | `ROCK_A04_FracturedBoulder` | Poly Haven CC0（3A.1R.1） | 2,696 | 5,396 | `14.56 × 6.75 × 4.94` | 1 | `True / 0 / 0 / 0` | 19 |
| `A05` | `ROCK_A05_ErodedPillar` | Poly Haven CC0（3A.1R.1） | 2,348 | 4,700 | `9.87 × 9.22 × 10.53` | 1 | `True / 0 / 0 / 0` | 10 |
| `A06` | `ROCK_A06_TalusScreeCluster` | Poly Haven CC0（3A.1R.1 + 1.2cm 局部微自交修复） | 2,705 | 5,400 | `8.46 × 5.79 × 2.09` | 5 | `True / 0 / 0 / 0`（块间合法接触 479） | 16 |

### 3.2 新增非破坏性派生多岩峰资产（限 2 款，严守不覆盖 `A01–A06` 原则）

为解决中远景单体高倍缩放（`4×–9×`）造成的表面肥皂化与近景岩壁单块拼装感，基于 `A01–A05` 副本通过 `Pre-Decimate (0.52–0.54) + EXACT BOOLEAN UNION + 单壳流形清理 + 1-ring 局部去穿插 + 22° 锐边着色` 制作 2 款大型复合地质岩体：

| 编号 | 网格名称 | 派生构成 | 处理方式 | 顶点数 | 面数 / 三角面 | 1× 尺寸 XYZ（m） | 闭合/非流形/退化/非法自交 | 场景用途与实例数 |
|---|---|---|---|---:|---:|---|---|---|
| `D01` | `ROCK_D01_StratifiedRidgeMass` | `A03` 副本 + `A01` 副本 + `A02` 副本 | Exact Boolean Union + 流形清洗 + 底部中心原点归零 | 3,954 | `7,885 / 7,908` | `20.30 × 18.04 × 20.60` | `True / 0 / 0 / 0` | 中远景山脊与侧向支脊连续岩链（18 实例，缩放 `1.22×–2.35×`） |
| `D02` | `ROCK_D02_FracturedCliffEscarpment` | `A01` 副本 + `A05` 副本 + `A04` 副本 | Exact Boolean Union + 流形清洗 + 1-ring 局部松弛清零自交 | 3,805 | `7,609 / 7,632` | `18.93 × 14.99 × 19.32` | `True / 0 / 0 / 0` | 峡谷左右主断层陡壁连续岩墙（22 实例，缩放 `1.26×–2.15×`） |

> **缩放纪律复核**：全场景 132 个岩石实例最大缩放仅 **`2.85×`**（位于远景出口门柱 `FW_L11_ExitPortal_A03`），**0 个实例超过 `3.5×`**，彻底消除 3A.2A 中 `6×–9.2×` 拉伸导致的远景圆润肥皂块问题。

---

## 四、峡谷空间与道路连续性指标

- **峡谷纵深**：`220.0m`（`Y = 0..220m` 保留原始 S 形曲折走势：`X = -13.0m → +19.1m → -9.5m`）
- **通道实测净宽（高度 `Z+2.5m` 水平射线，计入全部核心体 + 峡谷岩体）**：最小 `14.19m`（`Y=120m` 中段缩窄险道），最大 `35.67m`（`Y=210m` 出口观景点），平均 `24.74m`
- **`Y=135–165m` 左侧缺口闭合复核**：`Y=130..170m` 左侧岩壁实测距离收敛为 `12.52m / 13.64m / 13.65m / 15.65m / 16.34m`（`y135_165_left_gap_closed = true`）
- **道路连续爬升与坡度**：总抬升 `+13.66m`，最大局部纵坡 `9.46%`（`road_continuous_and_passable = true`），不规则路肩宽度 `7.8–11.8m`
- **分带最高海拔（核心体 + 岩体综合）**：近景 `61.51m` · 中景 `116.38m` · 远景 `182.42m`
- **全部 13 台正式验收相机均直接保存在 `.blend` 的 `REVIEW_CAMERAS` 中**，净空审计 `13/13 PASS`。

---

## 五、局部积雪回归清单（`SNOW_TEST`，默认隐藏以保障裸岩白模评审）

- `SNOW_3A2AR_FG_Terrace`：位于 `SEC_L_FG_HeroTerrace_A02` 露天正面岩台（`(-7.89, 39.37, 5.40)`），加入物理向天可见性射线检测，确保积雪仅自然堆积于向天敞开的承雪岩面。原版 `verify_snow_physics.verify_snow_object` 结果：**PASS**（`max_hover_gap = 0.0m`, `floating_area_ratio = 0.0%`, `regions = 0`, `nm = 0`, `deg = 0`, `self_intersections = 0`）。
- `SNOW_3A2AR_Mid_Ledge`：位于 `SEC_L_MG_HeroTerrace_A02` 露天岩台（`(0.69, 132.39, 12.95)`）。原版检测结果：**PASS**（`max_hover_gap = 0.0m`, `floating_area_ratio = 0.0%`, `regions = 0`, `nm = 0`, `deg = 0`, `self_intersections = 0`）。
