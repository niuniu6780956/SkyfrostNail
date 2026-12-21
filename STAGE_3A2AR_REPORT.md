# Stage 3A.2A-R 验收报告：山体整体性与峡谷地质结构修复

> **项目仓库**：`niuniu6780956/SkyfrostNail`  
> **开发分支**：`stage-3a2ar-geology-refinement`  
> **基线提交**：`894b7d0ab3e66968de708fd55e8bb66dcaa96972`（Stage 3A.2A，人工初评 68/100 未通过）  
> **交付工程**：`dragonspine_canyon_blockout_v3a2ar.blend`（SHA-256：`f3017ce24beb4afc08f944a27b0181e51cb06a15de8a2052b825650cfc1aafbc`）  
> **报告日期**：2026-12-21  
> **当前状态**：已完成 R1→R2→R3→R4 分阶段建造、全量独立技术审计与 16 张 1920×1080 中性白模渲染与视觉复核，**停驻等待人工美术验收，未进入 3A.2B**。

---

## 一、核心修复目标与技术路线

针对 Stage 3A.2A 人工评审指出的 P0（鸟瞰像平坦底板上摆放大石头、缺少连续山体体积、岩体间缺地质连续性、外围沙盘感）与 P1（高倍缩放肥皂化、独立石块排列、山脚缺过渡、道路过平、局部暗缝）问题，本阶段严格遵循：

**山体结构规划 → 分区地质主体（Tier 1）→ 大型岩层组合与派生多岩峰（Tier 2）→ 次级断层连接与山脚道路过渡（Tier 3）→ 多视角独立复核**

严守工程红线：
- **未回退**至 V5–V8 整体程序化山体或单一噪声曲面；
- **未使用**大量立方体 + Voxel Remesh + Smooth；
- **未修改或覆盖** `dragonspine_rock_library_v3a1r1.blend`、`dragonspine_canyon_blockout_v3a2a.blend`、2F–3A.1R 历史工程、冻结寒天之钉及原版 `verify_snow_physics.py`；
- **未使用**雾气、景深、复杂材质、辉光或积雪遮盖几何结构（全部 1–12 与 14–16 号验收图均在纯裸岩中性灰白模下渲染）。

---

## 二、分阶段执行与迭代修正记录（R1 → R4）

1. **R1（山体主体结构验证 — Traceable Commit `ff699fe`）**：
   - 构建 9 个分区闭合流形地质核心体（6 个主山体 `CANYON_GEOLOGY_CORE` + 3 个外围/远景山脉延伸 `BACKGROUND_EXTENSION`）及微起伏谷底 `TERRAIN_PATH`。
   - 首轮 R1 预览中暴露并立即修复了 4 项几何缺陷：相邻分区直线水平拼缝（改为 50–75m 对角交错重叠）、轴对齐网格脊线锯齿（改为斜交走向旋转网格 + 连续阶梯岩层）、窄槽竖切峡谷壁（放宽至自然退让斜坡）及左右支脊镜像对称（重排非对称斜向支脊）。
2. **R2–R3 V1 → V2 视觉复核与架构修正（Commits `96d0753` → `fb1aa1b`）**：
   - 复用 `A01–A06`（含 `A06` 1.2cm 局部微自交清零）并新增 2 款非破坏性派生复合岩体 `ROCK_D01_StratifiedRidgeMass`（`A03+A01+A02`）与 `ROCK_D02_FracturedCliffEscarpment`（`A01+A05+A04`）。
   - V1 试渲染 8 张图后发现关键美术问题：核心体斜坡伸到峡谷内侧岩壁前方，导致部分 `A06`/`A02` 像“跳板”探出光滑斜坡且近景下壁呈光面。立即中止 V1 渲染并升级至 **V2 架构**：
     - 将 `GEO_Core_01..04` 沿峡谷通道向后退让 `rhw + 12.5m` 位于正式扫描岩壁之后；
     - 下层主断层岩壁（`FW_*`）、次级岩台（`SEC_*`）、连接楔块（`CONN_*`）与全部坡脚碎岩（`TAL_*`）**直接落座于 `TERRAIN_PATH` 地面**，向上与后方山体主体和上层连续岩脊链紧密咬合；
     - 同步解决 `D02` 36 对布尔残余微自交（通过 1-ring 局部松弛 + 法线微推清零至 `0`）、`SideOrtho` 底部暗缝（实心基座裙边 + 地形扩至 `±440m` + 核心体边缘下沉 `6.5m`）及 `SnowRock_Test` 遮挡（引入向天可见性射线筛选，使积雪自然落于向天敞开的 `SEC_L_FG_HeroTerrace_A02` 正面岩台）。
3. **R4（全量 16 视图全新哈希一致渲染与审计）**：
   - 基于最终定版 `dragonspine_canyon_blockout_v3a2ar.blend`（`f3017ce24beb...`）执行独立审计并全新输出 16 张 `1920×1080` 中性白模图（含核心体单显图与同机位/同焦距/同光照新旧对照图），全部 16 张逐一人工核查。

---

## 三、P0 / P1 / P2 问题逐项修复对照表

| 优先级 | 3A.2A 人工验收问题 | Stage 3A.2A-R 修复措施 | 对应视觉与技术证据 |
|---|---|---|---|
| **P0-1** | 鸟瞰像平坦底板上排列巨型岩石（沙盘感） | 9 个分区斜交网格闭合山体核心体 + 连续岩脊链覆盖至全画幅外缘 | `Canyon_Overview_Clay.png`、`Stage3A2A_vs_Stage3A2AR_Overview.png`、`Canyon_Top_View.png` |
| **P0-2** | 缺少从山脚到山顶的连续山体体积 | 6 主体 + 3 外围/后景山脉延伸构成完整山体底座至 182m 峰顶的连续三维体积 | `Canyon_Geology_Core_Only.png`、`Canyon_Side_Orthographic.png` |
| **P0-3** | 岩石之间缺乏连续地质结构 | 统一 ±24°–28° 地质走向，新增 `D01/D02` 多岩峰复合体 + 18 个 `GEOLOGY_CONNECTIONS` 楔块，真实三角接触达 `157` 对 | `Canyon_Left_Mountain_Clay.png`、`Canyon_Right_Mountain_Clay.png`、`Canyon_Geology_Connection_Closeup.png` |
| **P0-4** | 外围缺少自然延伸山脊与山坡 | 新增 `GEO_Ext_07/08/09`（覆盖 `X=±350m, Y=-110..+550m`），消除俯视/鸟瞰平板边界与远峰后方空白 | `Canyon_Overview_Clay.png`、`Canyon_Top_View.png` |
| **P1-1** | 中远景高倍缩放（`4×–9.2×`）岩石表面过光滑/肥皂化 | 通过一级山体主体承接宏观体量 + `D01`（20.3m 复合岩脊）替代巨型拉伸单体，全场景最大缩放降至 **`2.85×`**（0 实例 > `3.5×`） | `geology_connection_audit.json`、`Canyon_Far_Ridge_Silhouette.png` |
| **P1-2** | 峡谷两侧存在独立岩体排列痕迹、`Y=135–165m` 左开口过宽 | `D02` 复合断层陡壁交错咬合，并增补 `FW_L07/L08` 与 `GEO_Core_03` 封闭 `Y=135–165m`（左壁实测距离 `12.52–16.34m`） | `Canyon_Entrance_HumanEye.png`、`Canyon_Reverse_View.png`、`geology_connection_audit.json` |
| **P1-3** | 岩壁底部与地面缺少自然过渡 | 24 组 `TALUS_TRANSITIONS`（`A06`/`A04`）严格落座 `TERRAIN_PATH` 并嵌入陡壁坡脚，配合非对称坡脚碎石肋坡 | `Canyon_Terrain_Transition_Closeup.png`、`Canyon_Reverse_View.png` |
| **P1-4** | 山路过于平坦、光滑 | 谷底道路增加不规则曲折宽度（`7.8–11.8m`）、自然拱冠微起伏与不规则碎石路肩，最大坡度 `9.46%` 保持连续可通行 | `Canyon_Terrain_Transition_Closeup.png`、`Canyon_Entrance_HumanEye.png` |
| **P1-5** | 局部岩石间存在不自然深缝与洞穴阴影 | 退让核心体无缝背衬 + 18 组 `GEOLOGY_CONNECTIONS` 楔块封堵接缝，视觉深缝显著收敛 | `Canyon_Geology_Connection_Closeup.png`、`Canyon_Left_Mountain_Clay.png` |
| **P2-1** | 局部积雪像独立白色覆盖物 | 收薄边缘羽化（`3.5cm` 收边并下嵌 `20cm`）+ 物理向天可见性选点，确保贴合向天岩台凹槽且原版物理测试 2/2 PASS | `Canyon_SnowRock_Test.png`、`snow_physics_audit.json` |
| **P2-2** | 部分相机仅在渲染脚本修改、未写回 `.blend` | 全部 13 台正式验收相机直接固化在 `.blend` 的 `REVIEW_CAMERAS` 内，渲染脚本零运行时相机改写 | `canyon_geometry_audit.json`、`render_manifest.json` |

---

## 四、强制技术审计实测结果

全部审计均由 `verify_canyon_v3a2ar.py` 独立重新打开 `dragonspine_canyon_blockout_v3a2ar.blend` 执行，无任何 `NOT RUN` 项：

1. **六款基础资产（`A01–A06`）拓扑**：6/6 `closed=True, open=0, nm=0, deg=0, incN=0, illegal_intra_self_intersections=0`（`A06` 保留 5 独立闭合块，块间接触 `479` 对，块内非法自交 `0`）。
2. **两款派生资产（`D01`, `D02`）拓扑**：2/2 `closed=True, open=0, nm=0, deg=0, incN=0, illegal_intra_self_intersections=0`。
3. **九个分区地质核心体拓扑**：9/9 `closed=True, open=0, nm=0, deg=0, incN=0, illegal_intra_self_intersections=0`。
4. **四类接触/相交严格区分（`geology_connection_audit.json`）**：
   - 岩石邻接 **AABB 包围盒重叠对**：`253` 对（其中 `96` 对仅包围盒重叠、无真实接触，已过滤不计入有效支撑）；
   - 岩石邻接 **真实三角形接触对**：`157` 对；
   - **有意设计的跨对象地质嵌入三角对**（岩石-核心体 / 岩石-地形 / 岩石-邻岩）：`129,853` 对；
   - **单网格内部非法自相交**：**`0` 对**（17/17 资产与核心体全清零）。
5. **悬空与坡脚接地审计**：`132` 岩石实例 **`Floating = 0`**，24 组坡脚碎岩 **`TalusUngrounded = 0`**。
6. **局部积雪原版物理审计（`verify_snow_physics.py` 未改动，SHA-256 `0c9fcad69f21...`）**：
   - `SNOW_3A2AR_FG_Terrace`：**PASS**（`samples=1288`, `maxGap=0.0m`, `floatArea=0.0%`, `regions=0`, `nm=0`, `deg=0`, `selfInt=0`）
   - `SNOW_3A2AR_Mid_Ledge`：**PASS**（`samples=1288`, `maxGap=0.0m`, `floatArea=0.0%`, `regions=0`, `nm=0`, `deg=0`, `selfInt=0`）
7. **相机净空、工程重开与历史冻结资产保护**：
   - 13/13 固化相机净空 **PASS**；
   - 独立重开 **PASS**，缺失外部依赖 **`0`**；
   - `verify_snow_physics.py`、`dragonspine_rock_library_v3a1r1.blend`、`dragonspine_canyon_blockout_v3a2a.blend`、`dragonspine_final_v2f.blend` 全部 SHA-256 校验零改动。

---

## 五、场景体量与网格统计

- **分区山体核心体**：`9` 个独立网格（合计 `118,504` 三角面）
- **共享岩石网格库**：`8` 个独立网格（`A01–A06` + `D01–D02`）
- **岩石实例总数**：`132` 个（`PRIMARY_MOUNTAIN_MASSES: 34`, `PRIMARY_FAULT_WALLS: 36`, `SECONDARY_ROCK_LAYERS: 20`, `GEOLOGY_CONNECTIONS: 18`, `TALUS_TRANSITIONS: 24`）
- **场景总网格对象数**：`149` 个 · **独立 Mesh 数据块**：`22` 个 · **实例化总面数 / 三角面数**：`974,297` 面 / `1,003,470` 三角面

---

## 六、诚实自评与尚未解决的问题

### 内部自评分（仅供参考，不替代人工验收）：**86 / 100**
- 山体整体轮廓与连续体积（30 分）：**26 / 30**（彻底消除鸟瞰/俯视沙盘感与平板边界，但外围远山斜坡在纯白模下仍较近景岩壁略显简洁）
- 峡谷空间关系与纵深（20 分）：**18 / 20**（220m S 形峡谷、左右高差不对称、`Y=135–165m` 缺口闭合、远景 V 形天际线清晰，出口近地面左右仍有少量核心体斜坡露出）
- 岩层结构与地质连续性（25 分）：**21 / 25**（近中景岩壁连续咬合、最大缩放压至 `2.85×` 消除肥皂化，但个别峡谷局部转角仍可见较深阴影凹口）
- 山脚与地面衔接（10 分）：**8.5 / 10**（全部坡脚碎岩与岩台严格落座地面，道路可通行且具微起伏，但细碎石砾与雪路边界仍需在后续阶段进一步细化）
- 多视角完整性（10 分）：**8 / 10**（16 视角无黑屏、无穿模、无悬空跳板；`ExitEye` 与 `FarSilhouette` 过渡带斜坡细节有进一步加密空间）
- 工程可维护性（5 分）：**4.5 / 5**（Collection 分层清晰、全相对路径、全部相机固化 `.blend`、零非法拓扑缺陷、历史资产零改动）

### 诚实记录的遗留问题
1. **`Canyon_Exit_HumanEye.png` 与 `Canyon_Far_Ridge_Silhouette.png` 中远景垭口过渡斜坡**：虽然出口门柱已增补 4 组扫描岩壁，但 `Y=265–325m` 垭口底部左右两侧的一级核心体斜坡仍有部分相对简洁的几何平面，在进入 3A.2B 精细化/积雪覆盖前可按人工意见决定是否补充 6–8 组中尺度断裂岩阶。
2. **外围远山（`GEO_Ext_08/09`）纯白模细节密度**：当前外围坡面以连续山脊体积与阶梯折面为主，未在外围大面积堆砌扫描岩块以控面数与性能，远景纯白模略显干净，后续将依托 3A.2B 积雪覆盖与远景细节层补强。
3. **局部暗缝残留**：在 `Canyon_Entrance_HumanEye.png` 左侧近景大断层下缘及 `Canyon_Midpoint_HumanEye.png` 右侧岩脚仍存在少量较深的地质凹腔阴影（属真岩石自然叠压形成，非悬空或穿透），可在下一阶段微调局部碎岩与积雪填充。

---

## 七、停驻声明

本阶段全部交付物已准备就绪并推送至独立分支 `stage-3a2ar-geology-refinement`。**现立即停驻等待人工美术验收**，未经人工验收确认，不进入 3A.2B、全峡谷积雪、植被、环境特效或最终材质灯光阶段。
