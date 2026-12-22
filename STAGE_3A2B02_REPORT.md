# SkyfrostNail — Stage 3A.2B.0.2 相邻峡谷地质扩建与连续性验证报告

> **阶段定位**：Stage 3A.2B.0.2 — 相邻峡谷分区 `Z-01`（东翼中段 `80m × 84m`）扩建施工与新旧区域地质连续性验证  
> **开发分支**：`stage-3a2b0-canyon-expansion`（沿用现有开发分支，基于 B0.1 验收基线 `d2f2b2f01c34a2a40d958b5e86bf5a998ae9c1b7`，未合并、未强推）  
> **交付工程**：`dragonspine_canyon_expansion_v3a2b02.blend`（Git LFS 托管，SHA-256：`560761946091b2cdf5fbc328308a614211cb5fea9175d8946c3dfac6d590763c`，体积 `8.481 MB`）  
> **上游保护基线**：`dragonspine_geology_finalized_v3a2b01.blend`（SHA-256：`d096f402953da1a5b996fad56cab977f1ce4570cbae52f197753de1b10caf9d5`，B0.1 全部 `R1_*` 对象 100% 冻结未改动）  
> **停驻状态**：**Stage 3A.2B.0.2 开发完成，等待人工美术验收（绝不擅自启动完整峡谷扩建）。**

---

## 一、B0.1 验收背景与本阶段核心目标

Stage 3A.2B.0.1 获人工美术视觉验收 **86/100（有条件通过）**，具备将局部地质融合方案推广至相邻山体分区的视觉基础。本阶段严格按 `CANYON_REGION_PLAN_V3A2B.md` 锁定相邻分区 **`Z-01（X=[+12..+92], Y=[124..208]）`**，重点验证：
1. **新旧区域连续性（25 分最高权重）**：在不修改冻结 B0.1 任何顶点的前提下，实现 `Z-01` 与 `Z-00` 间山脊、主崖壁、断层走向（`-34° → -26°` 平滑偏转）与谷底坡脚的自然衔接，彻底消除矩形边界与模块复制感；
2. **硬质花岗岩基体升级**：针对 B0.1 残留的“局部岩面偏柔软/雕塑感”，采用 48 平面连续半空间仅内削（scrape-only）解理打造更硬朗平整的 360° 实心花岗岩基体；
3. **可控预算与可维护性**：全场景三角面控制在 `150 万` 以内（实测 **`1,316,660`**），100% 只读复用 8 款共享岩石源网格。

---

## 二、施工迭代与主动缺陷修复记录（B0.2.1 – B0.2.6）

本阶段严格禁止提交首版自动生成结果，实际经历了 **4 轮视觉巡检与针对性几何精修**：
1. **基体第 1 轮巡检修复（B0.2.2）**：首版将东/南边界强行对齐旧核心高程，在独立基体背视图出现约 `65–88m` 平直切蛋糕立面；立即改为 360° 自然 `44°–52°` 冰川后壁/南肩自然收坡，同时北缘延伸至 `Y=214m` 潜入 B0.1 南腹内部，彻底消除切蛋糕感；
2. **基体第 2 轮巡检修复（B0.2.2）**：首版 `v.normal.dot(n)` 门限在刀刃峰脊两侧形成不连续切削，产生纸片状锯齿鳍；移除法向不连续门限改为真正连续半空间平面切削并微调峰顶 V 型刃脊，获得干脆硬朗的 `104.34m` 主峰与无锯齿 360° 基体（见 `Expansion_CoreOnly.png`）；
3. **全场景第 3 轮美术缺陷修复（B0.2.5）**：首版竖直环状护领伸出岩面呈“混凝土方柱”观感，且浅埋正倾岩块露出底面暗缝与坡脚碎石翘边；全部替换为**贴坡花岗岩角面护领桥**（`Z01_CONN_01..06`）与**多级块面崩塌倒石堆扇**（`Z01_CONN_07..08`），岩层改为 `-22°..-26°` 倾坡深嵌并移除护领网格坐标截断（消除 `Z01_CONN_01/05/06` 挤压自交至 `0`）；同时修正 `Z01_CAM_13_Transition_01` 与 `Z01_CAM_05_Right_North` 净空；
4. **积雪第 4 轮视觉核查修复（B0.2.6）**：首版在 `Z01_SEC_01..03` 下缘生成的积雪被基体前沿部分遮蔽；立即升级为全场景天空向下射线校验（确保 100% 天空敞露），在 `Z01_PRIM_06`、`Z01_PRIM_07`、`Z01_PRIM_02` 三处高海拔敞露岩台重塑非对称风积雪层，未改版物理检测 **`6/6 PASS`** 且特写清晰可见（见 `Expansion_SnowRock_Test.png`）。

---

## 三、前后几何统计与性能预算对照（B0.1 → B0.2）

数据直接源自 `renders/stage_3a2b02/performance_audit.json` 与 `render_manifest.json`：

| 指标项 | Stage 3A.2B.0.1（扩建前） | Stage 3A.2B.0.2（扩建后） | 变化量（Delta） |
|---|---:|---:|---:|
| 地质核心体总数 | `10` | `11` | `+1`（`Z01_GEO_Core_EastMid_Sculpted`，`69,748` 面） |
| Z-01 新增岩石实例 / 归档旧岩 | — | `26` 新增 / `15` 归档 | 净增 `+11`（共享 8 源 100% 未改） |
| Z-01 新增连接体 / 新雪层 | — | `8` 连接体 / `3` 新雪层 | `+8` / `+3` |
| Z-01 区域总顶点数 / 三角面数 | — | `121,893` / `243,786` | — |
| 活动场景总对象 / 唯一网格块 | `172` / `31` | `195` / `43` | `+23` / `+12` |
| 全场景实例化总顶点数 | `584,116` | `658,636` | `+74,520`（`+12.76%`） |
| **全场景总三角面数（预算 ≤ 150 万）** | `1,167,670` | **`1,316,660`** | **`+148,990`（低于 150 万上限 `18.3 万` 面，PASS）** |
| `.blend` 工程文件体积 | `6.475 MB` | `8.481 MB` | `+2.006 MB` |
| 全量 14 项审计耗时 / 峰值内存 | `17.83 s` | `14.74 s` / **`817.6 MB`** | `-3.09 s` |
| 20 视图 1080p 渲染总耗时（Cycles CPU） | — | `1,461.8 s`（+ 雪层重渲 `95.4 s`） | — |

---

## 四、全 14 项独立工程审计实测结果

全部 6 份 JSON 存放于 `renders/stage_3a2b02/`：

| 序号 | 审计项 | 实测结论 | 核心证据数据 |
|---:|---|---|---|
| 1 | 非流形边检测 | **PASS** | Z-01 基体、8 连接体、3 新雪层、8 共享岩源全部 `non_manifold_edges = 0` |
| 2 | 退化面检测 | **PASS** | 全部新增与共享网格 `degenerate_faces = 0` |
| 3 | 单网格非法自相交检测 | **PASS** | Z-01 基体、`Z01_CONN_01..08`、`Z01_SNOW_01..03` 及 8 源网格全部 `illegal_intra = 0` |
| 4 | 岩石实际几何支撑检测 | **PASS** | `26/26` 实例 `PASS`，`floating_rock_count = 0`，`talus_ungrounded_count = 0` |
| 5 | 地质连接结构接触检测 | **PASS** | `8/8` 连接体全部接地，真实嵌入与 AABB 误报已明确区分 |
| 6 | **新旧区域接触与连续性检测** | **PASS** | **核对核真实三角相交 `1,211` 对**，跨区对象真实接触 `29` 对 / 总计 **`9,718` 对三角面**；山脊 `Y=180..224m` 连续剖面最低连脊高鞍 **`80.76m`**、最大 4m 步进高差 `7.73m`；南/东邻接 `GEO_Core_04` `1,257` 对、`GEO_Core_02` `617` 对、`PM_R05` `233` 对 |
| 7 | 原版局部积雪物理检测 | **PASS** | 未改版 `verify_snow_physics.py`（SHA-256 未变）实测 **`6/6 PASS`**（3 保留 + 3 新增，全部 `max_hover=0.0m, float=0.0%, regions=0`） |
| 8 | 共享岩石源资产哈希检测 | **PASS** | `8/8` 共享源网格 SHA-256 100% 未变 |
| 9 | 冻结资产完整性检测 | **PASS** | 远景地标、`8/8` 受保护历史工程与 `verify_snow_physics.py` SHA-256 100% 未变 |
| 10 | 非施工区域几何与变换哈希对比 | **PASS** | `166/166` 严格冻结对象（含 100% B0.1 `R1_*`）缺失 `0`、位姿漂移 `0`、几何漂移 `0`；3 个局部内凹核心区外顶点漂移 `0.000m` |
| 11 | 正式摄像机参数保护检查 | **PASS** | `33/33` 既有正式相机参数零漂移；新增 `16/16` Z-01 验收相机全场景净空 PASS |
| 12 | Blender 工程重新打开测试 | **PASS** | `blend_reopen_ok = True` |
| 13 | 外部依赖完整性检测 | **PASS** | `missing_dependency_count = 0` |
| 14 | Git LFS 完整性检测 | **PASS** | `*.blend filter=lfs` 生效，远端 LFS 对象校验可下载 |

---

## 五、20 张 1920×1080 正式验收渲染图总表

全部 20 张图片位于 `renders/stage_3a2b02/`，无任何雾气、后期或材质遮掩，前后对比均直接读取真实未改动 B0.1 `.blend`（左）与最终 B0.2 `.blend`（右）：

1. `Canyon_Region_Map.png` · 2. `Expansion_Baseline_Clay.png` · 3. `Expansion_CoreOnly.png` · 4. `Expansion_Final_Overview.png` · 5. `Expansion_Final_Front.png` · 6. `Expansion_Final_Back.png` · 7. `Expansion_Final_Left.png` · 8. `Expansion_Final_Right.png` · 9. `Expansion_Final_Top.png` · 10. `Expansion_HumanEye_01.png` · 11. `Expansion_HumanEye_02.png` · 12. `Expansion_Ridge_Silhouette.png` · 13. `Expansion_FaultStrata_Closeup.png` · 14. `Expansion_RockCore_Connection.png` · 15. `Expansion_MountainFoot.png` · 16. `Old_New_Region_Transition_01.png` · 17. `Old_New_Region_Transition_02.png` · 18. `Canyon_Before_After_Overview.png` · 19. `Canyon_Before_After_HumanEye.png` · 20. `Expansion_SnowRock_Test.png`。

---

## 六、如实披露的当前已知缺陷

1. **无遮挡隔离背视图后脚接缝折痕**：在隐藏外围东山坡的 `Expansion_Final_Back.png` 最远东侧背坡底部，可见 Z-01 独立背坡与冻结 B0.1 背坡交汇的一条窄竖向折痕（在完整峡谷场景中位于 `GEO_Core_04/06` 内部完全不可见，但隔离背视图如实呈现）；
2. **南缘单块岩台局部薄檐阴影**：在 `Expansion_Final_Overview.png` 与 `Expansion_Final_Front.png` 中下部右侧，`Z01_SEC_04_SouthLedge_A02` 前缘仍带有轻微水平挑檐暗影；
3. **局部特写岩面仍存少量锐角小凹影**：`Expansion_FaultStrata_Closeup.png` 右侧岩块下方与 `Expansion_RockCore_Connection.png` 左上角有局部窄缝阴影；
4. **未授权区外（Z-02 西岸对侧 / Z-03 入口南侧）仍保留旧版光滑核心体**：严格遵守单区扩建范围约束，在 `Canyon_Before_After_Overview.png` 左侧西岸与右侧南端可见与精修东岸的几何密度反差，需待人工验收后按顺序在下一阶段处理。

---

## 七、开发者自评（严格对照 7 项权重，不替代人工验收）

开发者内部参考自评：**87.5 / 100**（仅供参考，不宣称通过人工验收）：
- **整体峡谷空间结构**：`17.5 / 20`（`Canyon_Before_After_Overview.png`、`Expansion_Final_Top.png`、`Expansion_Final_Left.png` 实证东翼连续 140m 山体压迫感、S 弯道路零侵占与冻结地标通廊无遮挡）
- **新旧区域地质连续性**：`22.0 / 25`（`Old_New_Region_Transition_01/02.png`、`Expansion_Ridge_Silhouette.png` 实证零矩形施工边界、无复制感与连贯高鞍天际线；因隔离背视图后脚折痕扣 3 分）
- **岩体与基体融合质量**：`17.5 / 20`（`Expansion_RockCore_Connection.png`、`Canyon_Before_After_HumanEye.png` 实证贴坡护领与倾坡深嵌融合自然；局部薄檐与窄暗影扣 2.5 分）
- **山脊与自然断层**：`13.5 / 15`（`Expansion_CoreOnly.png`、`Expansion_Ridge_Silhouette.png`、`Expansion_FaultStrata_Closeup.png` 实证 48 平面连续内削硬朗断崖与自然走向偏转）
- **山脚自然过渡**：`8.5 / 10`（`Expansion_MountainFoot.png`、`Expansion_HumanEye_01.png` 实证双倒石堆扇与路肩自然咬合）
- **局部积雪关系**：`4.0 / 5`（`Expansion_SnowRock_Test.png` 与 `6/6 PASS` 实证天空敞露风积雪形态合理；右图视角略仰，雪面展示占比略小于左图）
- **工程性能与可维护性**：`4.5 / 5`（`1,316,660` 三角面稳居 150 万以内，`8.481 MB`，14/14 审计 PASS，8 源零修改）

---

## 八、后续分区施工建议

建议在 **Stage 3A.2B.0.2 获得人工美术验收通过后**，按以下节奏推进：
1. **首选下一分区：`Z-02`（西翼中段对岸主山体，`X=[-95..-10], Y=[115..255]`）**——当前 `Canyon_Before_After_Overview.png` 与人眼仰视中最明显的视觉反差已转移至西岸旧版光滑核心体 `GEO_Core_03_Left_MG_Bastion`；因 Z-02 跨度达 `140m`，建议拆分为 `Z-02A`（北段 `Y=[185..255]`）与 `Z-02B`（南段 `Y=[115..190]`）或采用中低频高效基体（`~55,000` 面）以保证全场景总面数持续可控；
2. **随后顺位**：`Z-03`（入口近景东西双翼）→ `Z-04`（后景东西双主峰，严格保护中央地标视锥）→ `Z-05`（远景外围延伸山坡低频折面化）。

> **最终状态**：**Stage 3A.2B.0.2 开发完成，等待人工美术验收。**
