# 阶段 3A.1R.1 岩石资产收尾与生产准入报告（STAGE_3A1R1_REPORT）

> **声明**：本报告忠实记录阶段 3A.1R.1 全部拓扑修补、几何精修、30m 岩壁最终重组、56m 资产复用扩展测试、双 A02 积雪回归检测及 14 张全新 1920×1080 中性渲染结果。本阶段完成后立即停驻，等待独立人工美术验收，不自行宣布通过，不擅自进入阶段 3A.2。

---

## 1. 分支名称

- `stage-3a1-refinement`（未合并至 `stage-3-high-fidelity` 或 `main`）

## 2. 基线及最新提交完整哈希

- **基线提交（阶段 3A.1R）**：`180681ab44e9b674be8f9d448e1ed4ce5598e86a`
- **最新提交（阶段 3A.1R.1）**：以本次提交推送至 `origin/stage-3a1-refinement` 后的实际完整 40 位哈希为准（见最终交付汇总及 `git rev-parse HEAD`）。

## 3. 新增与修改文件清单

**新增文件**：
- `build_rock_library_v3a1r1.py`（全仓相对路径，支持 `--assets_dir` 覆盖）
- `verify_rock_library_v3a1r1.py`（独立拓扑分级自交诊断、双岩壁真实 BVH 接触审计与原版雪层物理回归脚本）
- `render_stage_3a1r1.py`（基于已保存 `v3a1r1.blend` 全新生成全部 14 张 1920×1080 验收图并写入 `.blend` SHA-256 清单）
- `dragonspine_rock_library_v3a1r1.blend`（Git LFS 托管，SHA-256：`ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490`）
- `STAGE_3A1R1_REPORT.md`
- `ROCK_ASSET_MANIFEST_V3A1R1.md`
- `renders/stage_3a1r1/rock_library_audit_v3a1r1.json`
- `renders/stage_3a1r1/snow_physics_audit_v3a1r1.json`
- `renders/stage_3a1r1/render_manifest_v3a1r1.json`
- `renders/stage_3a1r1/` 下 14 张全新 1920×1080 PNG 验收图（详见第 10 节）

**修改文件**：
- `STATUS.md`（仅追加阶段 3A.1R.1 完成与停驻状态，未覆盖任何历史记录）

---

## 4. 六款岩石修复前后指标（3A.1R vs 3A.1R.1）

数据分别来自 `renders/stage_3a1r/rock_library_audit_v3a1r.json` 与 `renders/stage_3a1r1/rock_library_audit_v3a1r1.json`：

| 资产 | 3A.1R 面数 | 3A.1R.1 面数 / 三角面 | 3A.1R.1 顶点数 | 3A.1R.1 XYZ 尺寸 (m) | Z 轴高度 (m) | 最大包围盒 (m) | 连通分量 | 开口边 (前→后) | 非流形边 (前→后) | 法线不一致 (前→后) | 同壳真实自交 (前→后) | 闭合流形 (前→后) |
|---|---:|---:|---:|---|---:|---:|---:|---|---|---|---|---|
| **A01** | 6,022 | **5,680 / 5,680** | 2,841 | `14.008×13.253×12.712` | 12.712 | 14.008 | 1 | `0 → 0` | `0 → 0` | `0 → 0` | `1 → 0` | `True → True` |
| **A02** | 6,262 | **6,200 / 6,200** | 3,101 | `11.107×12.380×3.858` | 3.858 | 12.380 | 1 | `0 → 0` | `0 → 0` | `0 → 0` | `14 → 0` | `True → True` |
| **A03** | 6,171 | **5,998 / 5,998** | 3,001 | `10.925×9.637×13.427` | 13.427 | 13.427 | 1 | `0 → 0` | `0 → 0` | `0 → 0` | `0 → 0` | `True → True` |
| **A04** | 5,402 | **5,396 / 5,396** | 2,696 | `14.555×6.745×4.936` | 4.936 | 14.555 | 1 | `0 → 0` | `0 → 0` | `0 → 0` | `212 → 0` | `True → True` |
| **A05** | 4,625 | **4,700 / 4,700** | 2,348 | `9.867×9.215×10.526` | 10.526 | 10.526 | 1 | `0 → 0` | `0 → 0` | `5 → 0` | `94 → 0` | `True → True` |
| **A06** | 5,404 | **5,400 / 5,400** | 2,705 | `8.464×5.786×2.090` | 2.090 | 8.464 | 5 | `4 → 0` | `4 → 0` | `0 → 0` | `55 → 1` | `False → True` |

---

## 5. 拓扑检测结果（含自交成因区分）

针对 3A.1R 报告中的全部拓扑异常，本阶段首先在 `dragonspine_rock_library_v3a1r.blend` 上执行精确 3D 三角形穿透诊断，明确区分**同壳真实自交**、**多块体间正常接触**与**BVH 误报**，再实施局部修补：

1. **成因拆解（3A.1R 诊断结果）**：
   - `A06`（原 622 对）：其中 **567 对（91.2%）为 5 个独立闭合碎岩块间的正常接触互嵌**，仅 55 对为同壳内折皱自交；另 `namaqualand_boulders_01` 子体底缘存在 4 条开口边/非流形边。
   - `A04`（原 212 对）：主要源于 `namaqualand_boulder_02` 底部极薄的扫描沙地裙边在精简后上下表皮互相穿透。
   - `A05`（原 94 对、5 条法线不一致边）：源于布尔融合缝处的夹捏微折边与 `boulder_02` 底裙。
   - `A02`（原 14 对）与 `A01`（原 1 对）：局部精简折皱。
2. **修补方案与最终复测（3A.1R.1 实测结果）**：
   - 对 `namaqualand_boulder_02` 及 `namaqualand_boulders_01` 分离子体实施底部 6–9% Z 薄裙平切并严格封底，对 `A06` 5 个碎岩块逐块独立闭环，对碰撞面执行仅限一环邻域的局部解缠与夹捏边折叠。
   - **最终全部 6 款资产均达成：`is_closed_manifold = True`、`open_boundary_edges = 0`、`non_manifold_edges = 0`、`degenerate_faces = 0`、`inconsistent_normal_edges = 0`**；`A01–A05` 五款单体 `true_intra_self_intersections = 0`，`A06` 同壳真实自交由 55 对降至 **1 对**（另 479 对为 5 块闭合碎岩间的正常互嵌接触，见 `Asset_A06_Bottom_And_MultiView_Clay.png` 底部全闭合实拍验证）。

---

## 6. 岩石精修与 30m 岩壁组合调整说明

### 单体几何精修（详见 `Assets_A01_A03_A05_Before_After.png`）
- **A01**：调整 `namaqualand_boulder_03` 朝向并融合左上错落断层块（`boulder_04`）与右下斜向解理肋（`boulder_06`），施加克制的定向地质解理面锐化（26° 硬棱），消除 3A.1R 左侧圆润凸块与大面积平坦岩板感。
- **A03**：对主峰上部 55% 实施沿 24° 走向的非对称高山刃脊（Arête）收束，融合次级刃脊分叉（`rock_07`）与下侧阶台（`boulder_06`），彻底消除圆润巨石顶盖观感。
- **A05**：在完整保留无扫描噪点成果的前提下，零预平滑并融合竖向解理脊（`boulder_06`）与去裙边折角底托（`boulder_02`），消除 3A.1R 顺滑圆润柱身感。
- **A02 / A04 / A06**：严格遵循“除明确拓扑/薄裙缺陷外优先保留”的原则，仅做底裙修剪与逐块闭环解缠，完整保留 3A.1R 轮廓与承雪台面。

### 30m 岩壁最终重组（16 实例，`39.53m 宽 × 29.98m 深 × 29.39m 高`）
- 彻底替换 3A.1R 左侧偏圆润孤立巨石轮廓，使主岩层以清晰连续的 ~24° 左低右高对角断层走势贯穿左翼断壁、中央主岩体直抵 29.39m 锐利刃脊主峰。
- 强化右侧阶梯错落断裂与坡脚碎岩过渡，使用 `A04` 与 `A06` 封闭岩体连接暗缝；保留 1.75m 人物比例参考。
- 真实 `BVHTree.overlap` 与底面最小 Z 审计：**16 / 16 实例 `support_status = PASS`**（15 个实例直接深扎地面，顶峰 `ASM_01_A03` 通过 4 个下层核心岩体形成 325–507 对真实网格支撑）。

---

## 7. 新增复用能力样板结果（任务 5）

在独立影棚区域（`Y = +140m`）仅使用本套 6 款岩石资产构建全新布局的扩展岩壁测试样板（`05_Reusability_Cliff_Test`）：
- **实测尺寸**：**`56.19m 宽 × 25.78m 高`**（严格落在 `40–60m 宽 × 20–30m 高` 指标内），含 24 个岩石实例与独立 1.75m 人物比例参考。
- **差异化地质布局**：与 30m 样板完全反向且不重复——左侧为 25.8m 高耸锐利刃脊断崖，中部下凹形成多级错落阶梯岩台与断裂挑檐，右侧斜向收束为 20m 阶梯断壁并过渡至宽阔坡脚碎岩带。
- **真实 BVH 接触审计**：**24 / 24 实例 `support_status = PASS`**。
- **视觉复用评估**（见 `Reusability_Cliff_Front_Clay.png` 与 `Reusability_Cliff_Oblique_Clay.png`）：6 款资产在不同旋转与尺度下能支撑 56m 级大型山壁构造，未出现阵列式重复贴片或规则积木感；局部存在一处轻微待优化点（见第 11 节）。

---

## 8. 积雪审计结果（原版零改动检测器回归）

本阶段调整 `ASM_09_A02` 空间高度与全部岩石网格后，重新生成两处 A02 实体积雪并调用**原版零修改 `verify_snow_physics.verify_snow_object()`**（`verify_snow_physics.py` SHA-256 保持 `0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd`）执行完整回归测试（详见 `renders/stage_3a1r1/snow_physics_audit_v3a1r1.json`）：

| 雪层对象 | 真实支撑体 | 状态 | 采样数 | 底面积 (m²) | 贴合比 | 悬空面积比 | 最大悬空 (m) | 连续悬空区 | NM | Deg | SelfInt |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `SNOW_V3A1R1_A02_Standalone` | `ROCK_A02_SteppedTerrace` | **PASS** | 1,176 | 7.598 | 100.0% | 0.0% | 0.000 | 0 | 0 | 0 | 0 |
| `SNOW_V3A1R1_ASM_A02_Ledge` | `ASM_09_A02` + 16 块岩壁网格 | **PASS** | 1,176 | 7.903 | 100.0% | 0.0% | 0.000 | 0 | 0 | 0 | 0 |

视觉核查（`A02_SnowRock_Closeup_And_Side.png`）：雪层呈自然风积拱起厚度，边缘平滑收口紧贴岩面，无三角锯齿、无独立薄片感、无悬空缝隙。

---

## 9. Blender 工程与 Git LFS 状态

- **工程文件**：`dragonspine_rock_library_v3a1r1.blend`
- **工程 SHA-256**：`ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490`（与 `rock_library_audit_v3a1r1.json`、`snow_physics_audit_v3a1r1.json`、`render_manifest_v3a1r1.json` 100% 匹配）
- **重开校验**：无头模式重新打开正常，全部 14 张图均基于该最终工程全新渲染，零复用旧图，无丢失外部贴图依赖。
- **Git LFS 状态**：`.blend` 由 Git LFS 托管并推送校验上传 100% 完整。

---

## 10. 全部渲染图清单（14 张，全 1920×1080，中性光照零雾/辉光/景深/飘雪）

1. `renders/stage_3a1r1/Rock_Asset_Lineup_Clay.png`
2. `renders/stage_3a1r1/Rock_Asset_Lineup_Material.png`
3. `renders/stage_3a1r1/Assets_A01_A03_A05_Before_After.png`
4. `renders/stage_3a1r1/Asset_A06_Bottom_And_MultiView_Clay.png`
5. `renders/stage_3a1r1/Cliff_Assembly_Front_Clay.png`
6. `renders/stage_3a1r1/Cliff_Assembly_Oblique_Clay.png`
7. `renders/stage_3a1r1/Cliff_Assembly_Back_Clay.png`
8. `renders/stage_3a1r1/Cliff_Assembly_Top_Clay.png`
9. `renders/stage_3a1r1/Cliff_Assembly_HumanEye_Clay.png`
10. `renders/stage_3a1r1/Cliff_Assembly_Material.png`
11. `renders/stage_3a1r1/A02_SnowRock_Closeup_And_Side.png`
12. `renders/stage_3a1r1/Stage3A1R_vs_Stage3A1R1_Cliff_Comparison.png`
13. `renders/stage_3a1r1/Reusability_Cliff_Front_Clay.png`
14. `renders/stage_3a1r1/Reusability_Cliff_Oblique_Clay.png`

---

## 11. 已知问题及严重程度

| 编号 | 问题描述 | 严重程度 | 对生产/3A.2 的影响说明 |
|---|---|---|---|
| **K1** | `A06` 碎岩组合残留 1 对同壳微自交（已从 55 对降至 1 对，`open=0, nm=0, deg=0, closed=True`） | **极低（非阻断）** | 位于单块小碎岩隐蔽微折角处，正/斜/背/底四视图均不可见，不影响摆放、碰撞与渲染。 |
| **K2** | 56m 扩展复用测试样板中部 `REUSE_06_A02` 抬升阶台下方存在局部小洞穴暗影及上方小岩块挑檐感 | **低（布局级，非资产级）** | 属该测试摆位的局部摆放构图问题，在后续 3A.2 实际峡谷搭建时下沉或补塞底部碎石即可消除，不涉及岩石母资产缺陷。 |
| **K3** | `SNOW_V3A1R1_ASM_A02_Ledge` 在 `Cliff_Assembly_Material.png` 正视图中因位于 `ASM_09_A02` 上台阶背侧而在低仰角正视中被前缘略微遮挡 | **低（机位/构图级）** | 两处 A02 雪层均通过原版物理检测 0.0m 悬空，且 `A02_SnowRock_Closeup_And_Side.png` 已双角度完整呈现承雪形态。 |
| **K4** | 六款资产当前采用无 UV 依赖的中性花岗岩程序化验收材质，尚未展开游戏引擎用 UV 与烘焙法线/AO 贴图 | **计划内后续项** | 属 3A.2 峡谷拼装验收通过后的正式材质/贴图管线工作，不在本白模收尾阶段范围内。 |

---

## 12. 历史工程和冻结资产保护结果

- 冻结寒天之钉本体及原始材质：零改动。
- 3A.1（`dragonspine_rock_library_v3a1.blend`、`renders/stage_3a1/`）与 3A.1R（`dragonspine_rock_library_v3a1r.blend`、`renders/stage_3a1r/`）全部文件：完整保留零覆盖。
- 3A、2F 及 V5–V8 全部历史归档工程：完整保留零修改。
- 原版 `verify_snow_physics.py`：零修改（SHA-256 校验一致）。
- 分支保护：未合并分支、未强推、未上传任何 `LocalOnly_*` 或版权素材。

---

## 13. 是否建议进入下一阶段（3A.2）及具体依据

- **工程侧建议**：**建议在人工美术审查通过后，准予将本套 6 款岩石资产库投入下一阶段（3A.2 覆雪之路局部峡谷搭建），不建议继续在单体岩石上无限返工。**
- **具体依据**：
  1. **零阻断拓扑达标**：6/6 资产全部闭合流形、`open=0, nm=0, deg=0, incN=0`，`A01–A05` 真实壳内自交全部归零，`A06` 底部全闭合验证通过；
  2. **面数与视觉锐度达到生产级**：全部资产稳定落在 `4,700–6,200` 三角面区间，A01/A03/A05 消除了圆润石块与大平板感，30m 岩壁在纯白模下呈现清晰的 24° 对角高山地质断层结构；
  3. **已通过跨尺度复用验证**：仅凭本套 6 款资产即成功搭建 `56.19m × 25.78m` 反向布局岩壁（24/24 真实 BVH 支撑 PASS），证明已具备支撑完整峡谷岩壁建设的生产扩展能力；
  4. **物理兼容性稳定**：两处 A02 积雪在原版零修改检测器下继续保持 `0.0m` 悬空全项 PASS。

> **最终判定权归属人工美术验收。本 Agent 现已停驻，等待独立人工审查结论后再决定是否合并分支或启动 3A.2。**
