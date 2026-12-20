# Stage 3A.2A 高山峡谷空间白模验证报告（STAGE_3A2A_REPORT）

> **声明**：本报告基于实际保存的 `dragonspine_canyon_blockout_v3a2a.blend`、12 张全新 1920×1080 中性白模渲染图与可复现 JSON 审计生成。自评分仅供工程参考，不能代替最终人工美术验收；本阶段完成后立即停驻，等待人工验收后再决定是否进入 3A.2B。

---

## 1. 当前分支名称
- `stage-3a2a-canyon-blockout`（从 3A.1R.1 基线独立创建，未合并至 `main` 或 `stage-3a1-refinement`）

## 2. 基线完整提交哈希
- `8ce3eb81fc2dfb3dedbf226c7ec8381c91b0d22c`（分支 `stage-3a1-refinement`，阶段 3A.1R.1）

## 3. 最新完整提交哈希
- 以本次推送至 `origin/stage-3a2a-canyon-blockout` 后的实际完整 40 位哈希为准（见最终中文交付汇总与 `git rev-parse HEAD`）。

## 4. 新增及修改文件清单
- **新增文件**：
  - `build_canyon_v3a2a.py`（全仓相对路径，含 `A06` 唯一微自交局部修复、S 型山路、86 岩石共享实例化、双 A02 积雪测试与 12 机位 BVH 净空自检）
  - `verify_canyon_v3a2a.py`（独立拓扑复测、86 实例真实 BVH 接地/嵌入审计、走廊宽度采样、原版雪层物理检测及冻结基线完整性核验）
  - `render_stage_3a2a.py`（基于已保存 `.blend` 全新渲染全部 12 张 1920×1080 中性白模验收图并记录 SHA-256 溯源清单）
  - `dragonspine_canyon_blockout_v3a2a.blend`（Git LFS 托管，SHA-256：`95567855c3ca90bf94336a2af883c24c48273e11d3b92d43433a2c12c78bd58e`）
  - `STAGE_3A2A_REPORT.md`
  - `CANYON_LAYOUT_MANIFEST.md`
  - `renders/stage_3a2a/canyon_geometry_audit.json`
  - `renders/stage_3a2a/snow_physics_audit.json`
  - `renders/stage_3a2a/render_manifest.json`
  - `renders/stage_3a2a/` 下 12 张 1920×1080 PNG 验收图（见第 6 节）
- **修改文件**：
  - `STATUS.md`（追加 Stage 3A.2A 完成与停驻状态，历史记录零覆盖）

## 5. Blender 工程信息
- 文件：`dragonspine_canyon_blockout_v3a2a.blend`
- SHA-256：`95567855c3ca90bf94336a2af883c24c48273e11d3b92d43433a2c12c78bd58e`
- 重开校验：Blender 5.2.5 LTS 无头模式重开通过，缺失外部依赖 `0`，经 Git LFS 上传至远端仓库。

## 6. 全部渲染图片清单（12 张，全 1920×1080，中性白模零雾/景深/辉光）
1. `renders/stage_3a2a/Canyon_Overview_Clay.png` — 峡谷整体鸟瞰（裸岩白模 + 地标占位）
2. `renders/stage_3a2a/Canyon_Top_View.png` — 正交俯视空间布局
3. `renders/stage_3a2a/Canyon_Entrance_HumanEye.png` — 入口 1.75m 人物视角
4. `renders/stage_3a2a/Canyon_Midpoint_HumanEye.png` — 峡谷中段 1.75m 人物视角
5. `renders/stage_3a2a/Canyon_Exit_HumanEye.png` — 出口 1.75m 人物视角
6. `renders/stage_3a2a/Canyon_Reverse_View.png` — 出口回望入口反向检查
7. `renders/stage_3a2a/Canyon_Left_Cliff_Clay.png` — 左侧主岩壁与中景堡垒
8. `renders/stage_3a2a/Canyon_Right_Cliff_Clay.png` — 右侧阶梯岩壁与突进山咀
9. `renders/stage_3a2a/Canyon_Far_Ridge_Silhouette.png` — 远景山脊剪影与高空地标通道
10. `renders/stage_3a2a/Canyon_Rock_Connection_Closeup.png` — 岩体断层连接与接地近景
11. `renders/stage_3a2a/Canyon_SnowRock_Test.png` — 局部 A02 岩雪接触测试
12. `renders/stage_3a2a/Canyon_Scale_Reference.png` — 1.75m 人物与山体尺度参照

> **渲染后视觉迭代记录**：首轮试渲（Draft 1）目检发现鸟瞰/俯视呈双侧平行“多米诺岩墙”、`Canyon_Right_Cliff_Clay` 机位落入岩体黑屏、出口远山呈孤立方块及局部 `A02` 底缘阴影缝；遂中止 Draft 1 并完成 Rev 2 架构重排（34m 横向 S 弯、拓宽外翼山群至 `-138..+140m`、无缝衔接远山、12/12 机位 BVH 净空 `>= 5.17m`），随后针对 `CAM_10` 与 `CAM_12` 做最终构图重渲并逐张复检通过。

## 7. 峡谷尺度、岩石数量及布局参数
- **峡谷纵深**：`220.0 m`（入口 `Y=0m` 至出口 `Y=220m`，远景山脊延展至 `Y=412m`），山路连续爬升 `13.12 m`。
- **通道宽度**：最窄处 `17.70 m`（入口/中段主峡谷 `17.7–33.5 m`），中后段侧凹山坳开阔至 `44–74 m`，全程无阻挡通行。
- **三级高度（相对局部地表）**：近景 `33.15 m`（左高右低非对称）、中景 `67.60 m`、远景 `109.32 m`（绝对顶高 `~134 m`）。
- **岩石实例与复用**：总计 **86 个岩石实例**（近景 `30` / 中景 `40` / 远景 `16`），全部共享 **6 个** 岩石网格数据块（`A01:23, A02:13, A03:26, A04:9, A05:6, A06:9`），实例化总三角面 `527,152`，场景仅 `12` 个独立网格数据块。

## 8. 测试和审计结果（真实 JSON 实测，零篡改阈值）

### 8.1 最小范围 `A06` 修复与 6 款岩石拓扑复测
- 从 `dragonspine_rock_library_v3a1r1.blend` 直接追加 6 款原始岩石网格（未重做资产库、未修改 `v3a1r1.blend`），仅对 `A06` 剩余的 1 处同壳微自交的 6 个顶点沿面法线微推 `1.2 cm`：
  - **`A01–A06` 全部 6 / 6 达成：`closed = True, open = 0, nm = 0, deg = 0, incN = 0, true_intra_self_intersections = 0`**；
  - `A06` 完整保留 `5,400` 面、`5` 连通块体与原始包围盒尺寸 `8.464 × 5.786 × 2.090 m`（`479` 对为 5 块闭合碎岩间的正常接触，已与同壳非法自交明确区分）。

### 8.2 岩体接地、悬空与空间关系检查
- 经三角形级真实 `BVHTree.overlap` 审计（区分合理的岩石间正常嵌入与单网格非法自交）：
  - **86 / 86 实例 `support_status = PASS`，悬空数 `Floating = 0`**。
  - 全部 12 个验收相机 BVH 净空检查 `12 / 12 OK`（最近岩体距离 `5.17 m – 328.63 m`）。

### 8.3 局部积雪物理检测（原版零改动 `verify_snow_physics.verify_snow_object`）
- `verify_snow_physics.py` SHA-256 保持 `0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd` 零改动：
  - `SNOW_3A2A_FG_Terrace`（近景左壁 `FG_L08_HeroTerrace_A02`）：**PASS**，`samples = 1176`，底面积 `10.975 m²`，`maxGap = 0.0 m`，`floatArea = 0.0%`，`regions = 0`，`nm = 0`，`deg = 0`，`selfInt = 0`。
  - `SNOW_3A2A_Mid_Ledge`（中景左壁 `MG_L07_MidTerrace_A02`）：**PASS**，`samples = 1176`，底面积 `11.824 m²`，`maxGap = 0.0 m`，`floatArea = 0.0%`，`regions = 0`，`nm = 0`，`deg = 0`，`selfInt = 0`。

### 8.4 冻结资产、重开与 LFS 完整性
- `dragonspine_rock_library_v3a1r1.blend` SHA-256 保持 `ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490` 零变动；2F、3A、3A.1、3A.1R、V5–V8 历史工程与冻结寒天之钉均零修改。
- Blender 独立重开通过、缺失外部依赖 `0`、Git LFS 远端上传校验通过。

## 9. 内部自评得分及评分依据（87 / 100，仅供参考，以人工验收为准）

| 评分项 | 满分 | 自评 | 具体依据 |
|---|---:|---:|---|
| **山体整体轮廓** | 25 | **21** | 三级高度递进（33m→68m→109m+）与左右非对称刃脊剪影鲜明，鸟瞰无平行城墙感；扣分点在于鸟瞰视角外围超 140m 处仍可见平坦山谷底板边缘，远景最外翼可进一步延展。 |
| **峡谷空间关系与纵深** | 25 | **22** | 220m 纵深搭配 34m 横向 S 型弯曲，入口→中段突进山咀遮挡→出口开阔 V 型天际线纵深感极强，高空地标通道通畅；扣分点在中后段 `Y=140–160m` 左侧侧凹略宽。 |
| **岩石组合与地质连续性** | 20 | **17** | 86 实例交替使用 A01–A06 消除多米诺重复，近景断层连接扎实且 0 悬空；扣分点在极少数中景高倍缩放 `A03`（3.5–4.5×）背侧存在局部偏平滑斜面，以及近景局部岩体底脚阴影偶显硬折。 |
| **人物尺度与山路合理性** | 10 | **9** | 1.75m 人物在入口、中段、出口与尺度专图中均清晰建立宏伟比例感，全程 `>=17.7m` 可通行缓坡连贯自然；道路表面目前为低模白模平坡。 |
| **多视角几何完整性** | 10 | **8** | 12 机位（含正交俯视、鸟瞰、反向视角、左/右壁、连接近景）全部实体闭合无单面舞台穿帮；`CAM_10`/`CAM_12` 微调是在渲染脚本中覆写而非写回 `.blend` 相机（已记录为 P2）。 |
| **工程完整性与可维护性** | 10 | **10** | 严格遵循 10 个 Collection 分层，6 款共享网格 100% 零阻断拓扑（含 `A06` 清零），86/86 零悬空，2/2 原版积雪 PASS，零缺失依赖，全相对路径可复现。 |
| **总分** | **100** | **87** | 无任何一票否决项，达到 85 分建议目标，停驻等待人工最终评判。 |

## 10. 已知问题（按 P0 / P1 / P2 分类）
- **P0（阻断级）**：**无**（0 悬空、0 非法自交、0 开放/非流形边、0 冻结资产改动、0 黑屏机位）。
- **P1（重要待优化，建议 3A.2B 处理）**：
  1. **鸟瞰极外围平板边缘可见**：`Canyon_Overview_Clay.png` 中在 `X < -140m` 和 `X > +145m` 的试验区外缘仍可见平缓的谷底基准面边界；下一阶段扩展外围远山群裙边即可自然闭合视野。
  2. **中后段 `Y = 135–165m` 左侧侧凹偏宽**：走廊采样在该段出现 60m+ 侧向开口（虽然主视角因前景山体遮挡仍连贯，但在俯视与鸟瞰中略显凹口偏大），可在 3A.2B 补入 2–3 组中低矮阶梯岩台收束峡谷边界。
  3. **部分远景/中景高倍缩放岩石局部面片偏简**：受限于 6 款基础网格在 5–6× 远山缩放下的单块体量，个别远山侧腹在近距略显平滑；3A.2B 可通过叠置次级断层脊增强中远景剪影细碎度。
- **P2（轻微工程/构图细节）**：
  1. `CAM_10_RockConnection` 与 `CAM_12_ScaleReference` 的最终焦距/朝向优化写在 `render_stage_3a2a.py` 运行时，直接打开 `.blend` 视口查看该两机位时视角会略偏紧（不影响任何几何与审计，下一轮重建时同步写回 `.blend` 相机即可）。
  2. `TERRAIN_Canyon_Road_And_Basin` 当前为纯白模平滑路面，尚未雕刻车辙、冻土起伏与自然路缘碎石过渡（属后续 3A.2B/材质阶段工作）。

## 11. 下一阶段建议（需人工验收后方可执行）
1. **待人工对 3A.2A 12 张白模图评审通过后**，再进入 **3A.2B（峡谷空间细化与局部地形/雪坡衔接）**：
   - 补齐 `Y = 135–165m` 左侧侧凹与外围山群裙边，消除鸟瞰外缘底板；
   - 细化可通行山路边缘的冻土起伏与岩石埋入过渡；
   - 将 `A02` 岩台与斜坡的局部实体积雪扩展为分区块自然雪坡系统，并继续全程使用原版 `verify_snow_physics.py` 强制验收。
2. 未经人工明确批复，严禁自行进入 3A.2B、全峡谷积雪、植被、最终材质与灯光阶段。
