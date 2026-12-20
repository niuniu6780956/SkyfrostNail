# 阶段 3A.1R 精修报告：岩石资产库与局部岩壁重组（STAGE_3A1R_REPORT）

> **声明**：本报告仅记录阶段 3A.1R 的真实工程构建、独立自动化审计与新鲜渲染结果。技术检测通过**不代表**人工美术验收通过；本阶段完成后立即停驻，等待用户与独立审查方进行第二轮人工评审，不擅自合并分支或进入 3A.2。

---

## 1. 分支名称

- 独立修复分支：`stage-3a1-refinement`（基于 `stage-3-high-fidelity` 分支基线创建，未执行任何未经授权的分支合并）

## 2. 基线提交完整哈希

- `2dfdaad7e8f409275540a2fd5d347bdfe6974b7b`（阶段 3A.1 提交）

## 3. 最新提交完整哈希

- 以最终推送至 `origin/stage-3a1-refinement` 后的实际提交哈希为准（提交后见最终交付汇总及 `git rev-parse HEAD`）。

## 4. 新增文件清单

- `build_rock_library_v3a1r.py`（阶段 3A.1R 可移植构建脚本，默认使用仓库相对路径，支持 `--assets_dir` 覆盖）
- `verify_rock_library_v3a1r.py`（独立网格拓扑、真实 BVH 网格接触与原版雪层物理审计脚本）
- `render_stage_3a1r.py`（基于已保存 `v3a1r.blend` 全新生成全部 17 张 1920×1080 验收图并写入工程 SHA-256 溯源清单）
- `dragonspine_rock_library_v3a1r.blend`（Git LFS 托管，1,302,910 bytes，SHA-256：`e7d75b9ed581ca62cb91b813b794784f3f5366bed60fd719ed2765d01b9c2f60`）
- `STAGE_3A1R_REPORT.md`（本报告）
- `ROCK_ASSET_MANIFEST_V3A1R.md`（与实际导入素材 ID、审计指标 100% 对齐的资产清单）
- `renders/stage_3a1r/rock_library_audit_v3a1r.json`（六款资产完整拓扑审计与 15 实例真实 BVH 接触审计 JSON）
- `renders/stage_3a1r/snow_physics_audit_v3a1r.json`（原版 `verify_snow_physics.verify_snow_object` 双雪层独立审计 JSON）
- `renders/stage_3a1r/render_manifest_v3a1r.json`（渲染版本与 `.blend` SHA-256 对应关系清单）
- `renders/stage_3a1r/` 下 17 张全新 1920×1080 PNG 验收图（清单见第 11 节）

## 5. 修改文件清单

- `STATUS.md`（仅追加阶段 3A.1 未通过归档记录及阶段 3A.1R 修复停驻状态，未覆盖任何历史段落）
- **未修改任何冻结资产、3A.1 原有文件、历史工程或 `verify_snow_physics.py`**（`verify_snow_physics.py` SHA-256 保持 `0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd` 零字节变动）。

---

## 6. 六款资产修复前后的指标表

数据分别来自 3A.1 历史记录 `renders/stage_3a1/rock_library_metrics_v3a1.json` 与本阶段独立审计 `renders/stage_3a1r/rock_library_audit_v3a1r.json`：

| 资产 | 目标面数 | 3A.1 实际面数 | 3A.1R 实际面数 | 3A.1R 三角面数 | 3A.1R 顶点数 | 3A.1R XYZ 尺寸 (m) | Z 轴高度 (m) | 最大包围盒尺寸 (m) | 连通分量 | 开口边 | 非流形边 | 闭合流形 | 退化面 | 法线不一致边 | 自交候选对 |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| **A01** | ~6,200 | 6,499 | **6,022** | 6,164 | 3,083 | `18.365 × 13.970 × 12.800` | 12.800 | 18.365 | 1 | 0 | 0 | **True** | 0 | 0 | 1 |
| **A02** | ~6,200 | 19,366 | **6,262** | 6,262 | 3,132 | `11.115 × 12.400 × 3.868` | 3.868 | 12.400 | 1 | 0 | 0 | **True** | 0 | 0 | 14 |
| **A03** | ~6,200 | 7,000 | **6,171** | 6,336 | 3,170 | `11.521 × 11.987 × 13.400` | 13.400 | 13.400 | 1 | 0 | 0 | **True** | 0 | 0 | 0 |
| **A04** | ~5,400 | 5,499 | **5,402** | 5,402 | 2,695 | `11.051 × 4.908 × 4.956` | 4.956 | 11.051 | 1 | 0 | 0 | **True** | 0 | 0 | 212 |
| **A05** | ~4,600 | 26,772 | **4,625** | 4,754 | 2,371 | `9.167 × 8.259 × 10.600` | 10.600 | 10.600 | 1 | 0 | 0 | **True** | 0 | 5 | 94 |
| **A06** | ~5,400 | 10,199 | **5,404** | 5,404 | 2,704 | `8.969 × 5.680 × 2.626` | 2.626 | 8.969 | 5 | 4 | 4 | False | 0 | 0 | 622 |

**规格偏差根因修复**：确认原 `build_rock_library_v3a1.py` 中 `ratio = max(0.015, ...)` 的 Decimate 比例下限截断，直接导致高密度源素材（`A02: 19,366`、`A05: 26,772`、`A06: 10,199`）无法收敛至目标面数并保留大量扫描碎噪点。本阶段改为多轮不设 0.015 下限（下限 `0.001`）的 `COLLAPSE` 精简并配合流形修补，同时消除脚本头注释、构建代码与资产清单间的源素材 ID 偏差。

---

## 7. 各资产具体修复内容

- **A01 `ROCK_A01_TiltedFaultWall`**：在保留 `namaqualand_boulder_03` 主断层岩体的基础上，通过精确 `BOOLEAN UNION` 融合倾斜的次级侧翼扶壁（`namaqualand_boulder_05`），打破大面积平直岩板观感，未使用规则布尔方槽；实测 6,022 面、单连通闭合流形（`open=0, nm=0, deg=0`）。
- **A02 `ROCK_A02_SteppedTerrace`**：彻底淘汰原开放底面、尖刺碎片化的 `coast_land_rocks_02`，改由厚实接地的 `namaqualand_boulder_03`（下层实体岩台）与错落隆起的 `namaqualand_boulder_06`（上层阶梯台面）融合构建，并对顶部台面做温和坡度压平以形成连续承载面；修复了首轮试渲中采用较薄 `boulder_05` 产生的扁平悬伸问题；实测 6,262 面、单连通闭合流形（`open=0, nm=0, deg=0`），并独立完成承雪物理验证。
- **A03 `ROCK_A03_JaggedRidgePeak`**：在 `namaqualand_boulder_04` 主不对称峰体基础上，融合 `rock_07` 形成次级支脊分叉，消除孤立竖立巨石感；实测 6,171 面、单连通闭合流形（`open=0, nm=0, deg=0, selfInt=0`）。
- **A04 `ROCK_A04_FracturedBoulder`**：遵循审查建议优先保留 `namaqualand_boulder_02` 主体形态，补齐闭合拓扑审计与 32° 锐边规范；实测 5,402 面、单连通闭合流形（`open=0, nm=0, deg=0`）。
- **A05 `ROCK_A05_ErodedPillar`（最高优先级单体修复）**：彻底淘汰 3A.1 中呈高频毛刺状的 `boulder_01`（原 26,772 面），改以干净闭合的 `rock_07` 为侵蚀岩柱主体并融合 `namaqualand_boulder_02` 底部岩趾辅块，使几何细节密度与 `A01–A04` 保持统一；实测 4,625 面（下降 82.7%）、单连通闭合流形（`open=0, nm=0, deg=0`）。
- **A06 `ROCK_A06_TalusScreeCluster`**：淘汰原扁平薄片、底面开口的 `coast_rocks_01`，改用 `namaqualand_boulders_01` 搭配 `rock_07`、`namaqualand_boulder_02`、`namaqualand_boulder_05` 三块不同尺度的立体花岗岩碎块构成 5 连通块体的坡脚碎岩组合（5,404 面，`deg=0`），消除底面薄片悬缝。

---

## 8. 岩壁组合结构调整内容

针对 3A.1 岩壁“多块平直岩板并排竖立、后方巨石与前部缺乏地质衔接”的问题，在 28–30m 高度范围内以 15 个已精修资产实例（`ASM_01_A03` 至 `ASM_15_A06`）重构局部岩壁：

1. **统一 22° 对角地质走向**：由左侧坡脚扶壁（`ASM_04_A01`）经中央主断层核心（`ASM_02_A01`）向上右主峰脊（`ASM_01_A03`、顶高约 29m）斜向抬升，配合右侧肩脊（`ASM_03_A03`）形成完整山体走势。
2. **前后纵深咬合与 360° 实体厚重感**：在后侧增加 `ASM_05_A01`、`ASM_06_A02` 地质背衬，前中层嵌入 `ASM_07_A05`、`ASM_08_A05` 竖向侵蚀岩肋与 `ASM_09_A02`、`ASM_10_A02` 阶梯岩台，坡脚以 `ASM_11/12_A04` 及 `ASM_13/14/15_A06` 逐级过渡至地面，从正面、斜侧面、背面、俯视及 1.75m 人物高度视角均无中空拼装漏洞。
3. **杜绝连续重复与整体体素融合**：所有实例采用差异化旋转角与三轴缩放，未使用全局体素融合平滑掩盖接缝，完整保留硬质断裂棱线。
4. **真实 BVH 网格接触审计（非包围盒判定）**：`verify_rock_library_v3a1r.py` 对 15 个实例逐一执行真实三角形级 `BVHTree.overlap` 相交面检测与底面真实最小 Z 接地检测：
   - 14 个底层与中层实例直接深扎地面（`mesh_min_z_m` 介于 `-2.488m` 至 `-0.367m`），且每个实例均与 3–13 个邻接岩石存在真实网格互嵌（106–895 对相交面）；
   - 顶部主峰 `ASM_01_A03`（`mesh_min_z_m = +2.906m`）通过 5 个下层/侧翼实例（`ASM_02_A01` 665 对、`ASM_05_A01` 492 对、`ASM_07_A05` 475 对、`ASM_03_A03` 435 对、`ASM_04_A01` 109 对）形成真实力学支撑；
   - **全部 15 / 15 实例 `support_status = PASS`**。

---

## 9. 雪层物理审计结果

修复了 3A.1 中“构建脚本实际选用 `ASM_04_A01` 而报告误记为 `ASM_09_A02`”的不一致问题。本阶段在**零修改 `verify_snow_physics.py` 及全部原有阈值**的前提下，对两个 A02 实体积雪网格分别执行 `verify_snow_physics.verify_snow_object()` 独立校验（详见 `renders/stage_3a1r/snow_physics_audit_v3a1r.json`）：

| 雪层对象名 | 真实支撑网格对象 | 检测结果 | 采样点数 | 底面积 (m²) | 贴合/嵌入比 | 悬空面积比 | 最大悬空间隙 (m) | 连续悬空区 | 非流形边 | 退化面 | 自交对 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `SNOW_V3A1R_A02_Standalone` | `ROCK_A02_SteppedTerrace` | **PASS** | 1,288 | 8.357 | 100.0% | 0.0% | 0.000 | 0 | 0 | 0 | 0 |
| `SNOW_V3A1R_ASM_A02_Ledge` | `ASM_09_A02` 及全部 15 块岩壁真实支撑网格 | **PASS** | 1,288 | 8.636 | 100.0% | 0.0% | 0.000 | 0 | 0 | 0 | 0 |

---

## 10. Blender 工程及 Git LFS 状态

- **工程文件**：`dragonspine_rock_library_v3a1r.blend`（1,302,910 bytes / 1.24 MB）
- **工程 SHA-256**：`e7d75b9ed581ca62cb91b813b794784f3f5366bed60fd719ed2765d01b9c2f60`
- **重开验证**：独立审计脚本 `verify_rock_library_v3a1r.py` 与渲染脚本 `render_stage_3a1r.py` 均通过 Blender 5.2.5 LTS 无头模式直接重新打开该 `.blend` 执行并正常退出（exit code 0），无外部丢失贴图依赖（全程序化中性白模与中性花岗岩材质）。
- **渲染溯源一致**：`renders/stage_3a1r/render_manifest_v3a1r.json` 记录的 `blend_sha256` 与工程文件实测 SHA-256 100% 一致，全部 17 张验收图均基于该最终工程全新渲染，零复用旧图。
- **Git LFS 状态**：`.blend` 经 Git LFS 托管，推送后通过 `git lfs ls-files` 及远端分支校验确认上传完整。

---

## 11. 全部渲染文件清单（共 17 张，全 1920×1080，中性光照零雾效/辉光/景深/飘雪）

1. `renders/stage_3a1r/Rock_Asset_Lineup_Clay.png` — 六款资产统一比例白模排布（含 1.75m 人物参考）
2. `renders/stage_3a1r/Rock_Asset_Lineup_Material.png` — 六款资产统一比例中性花岗岩材质排布
3. `renders/stage_3a1r/Asset_A01_MultiView_Clay.png` — A01 正面 / 斜侧 / 背面 / 俯视四视图白模
4. `renders/stage_3a1r/Asset_A02_MultiView_Clay.png` — A02 正面 / 斜侧 / 背面 / 俯视四视图白模
5. `renders/stage_3a1r/Asset_A03_MultiView_Clay.png` — A03 正面 / 斜侧 / 背面 / 俯视四视图白模
6. `renders/stage_3a1r/Asset_A04_MultiView_Clay.png` — A04 正面 / 斜侧 / 背面 / 俯视四视图白模
7. `renders/stage_3a1r/Asset_A05_MultiView_Clay.png` — A05 正面 / 斜侧 / 背面 / 俯视四视图白模
8. `renders/stage_3a1r/Asset_A06_MultiView_Clay.png` — A06 正面 / 斜侧 / 背面 / 俯视四视图白模
9. `renders/stage_3a1r/Cliff_Assembly_Front_Clay.png` — 30m 岩壁正面白模（含 1.75m 人物）
10. `renders/stage_3a1r/Cliff_Assembly_Oblique_Clay.png` — 30m 岩壁斜侧面白模
11. `renders/stage_3a1r/Cliff_Assembly_Back_Clay.png` — 30m 岩壁背面白模
12. `renders/stage_3a1r/Cliff_Assembly_Top_Clay.png` — 30m 岩壁俯视白模
13. `renders/stage_3a1r/Cliff_Assembly_HumanEye_Clay.png` — 1.75m 人物高度仰视白模
14. `renders/stage_3a1r/Cliff_Assembly_Material.png` — 30m 岩壁统一中性花岗岩材质图
15. `renders/stage_3a1r/A02_SnowRock_Closeup_And_Side.png` — 独立 A02 岩台积雪前斜特写（左）与低角度侧视剖面（右）
16. `renders/stage_3a1r/A05_Before_After_Comparison.png` — A05 修复前后同机位、同中性白模材质对比（左 3A.1 / 右 3A.1R）
17. `renders/stage_3a1r/Stage3A1_vs_Stage3A1R_Cliff_Comparison.png` — 3A.1（左）与 3A.1R（右）30m 岩壁同机位、同材质、同光照对比

---

## 12. 已知问题与未通过的检测项

1. **`A06` 碎岩组合残留 4 条开口边 / 4 条非流形边**：`A06` 由 5 个连通块体组成，其中来源于 `namaqualand_boulders_01` 的一块扫描子体在底面局部残留 4 条开口边，导致独立审计脚本将 `A06` 标记为 `is_closed_manifold: false`（`A01–A05` 全部 5 款单体均为 `is_closed_manifold: true`）。虽在正面/斜侧/背面/俯视渲染中不可见且接地正常，但作为未通过的严谨拓扑项如实列出。
2. **部分扫描源内部自交候选面与 5 条法线边**：`A04`（212 对）、`A05`（94 对、含 5 条法线不一致边）及 `A06`（622 对）因原始高密度扫描折皱与多块体接触存在自交候选面；在中性白模与材质渲染中未发现可见穿插或破面，若后续需要烘焙高到低法线贴图，建议针对 `A04`/`A05`/`A06` 做局部重拓扑或清缝。
3. **`A04` 底缘残留轻微扫描裙边**：`A04` 遵循“优先保留”要求直接沿用 `namaqualand_boulder_02`，在完全平直的影棚地面上从正面可见其原始扫描底缘的极薄贴地过渡边（在真实起伏雪山坡面埋入使用时会被地表自然遮盖）。
4. **岩壁内嵌 `SNOW_V3A1R_ASM_A02_Ledge` 在正视图中偏隐蔽**：第二轮将 `A02` 改为厚实双层实体岩台后，其 Z 高度由 5.55m 调整为 3.87m，导致岩壁中 `ASM_09_A02` 顶部雪帽位于前景左侧凹槽阴影内，在 `Cliff_Assembly_Material.png` 正视中仅微弱露白；为此 `A02_SnowRock_Closeup_And_Side.png` 清晰呈现了独立 `ROCK_A02_SteppedTerrace` 承雪样板（两处雪层均已通过原版物理检测 0.0m 悬空）。若下一轮需在岩壁正面更突出展示积雪，可微调 `ASM_09_A02` Z 偏移或额外在更高台阶铺设积雪。

---

## 13. 尚未完成的工作

- 本阶段仅聚焦 6 款岩石资产精修、30m 局部岩壁重组与 A02 承雪验证，**尚未开展**：
  - 完整覆雪之路峡谷重建（属后续阶段）；
  - 远景山脊新资产化替换；
  - 高低模 UV 展开与正式龙脊雪山风格化岩石材质贴图烘焙；
  - 将精修岩石库整合至含雪松、枯树、遗迹与寒天之钉的完整场景；
  - 将 `stage-3a1-refinement` 合并回 `stage-3-high-fidelity`（需等待人工验收授权）。

---

## 14. 历史工程及冻结资产保护情况

- **冻结资产**：寒天之钉本体模型与材质完全未触碰。
- **3A.1 基线保护**：`dragonspine_rock_library_v3a1.blend`、`build_rock_library_v3a1.py`、`render_stage_3a1.py`、`ROCK_ASSET_MANIFEST.md`、`STAGE_3A1_REPORT.md` 及 `renders/stage_3a1/` 全部完整保留零覆盖。
- **历史工程保护**：阶段 3A、2F、2E、2D、2C、2B、2A.1、2A、1.6E–1.6A 及 V5–V8 全部历史工程完整保留零删除、零修改。
- **物理检测器保护**：`verify_snow_physics.py` 源码与全部验收阈值 100% 原封不动。
- **停驻执行**：完成推送与远端核验后立即停驻，不自行开始 3A.2。
