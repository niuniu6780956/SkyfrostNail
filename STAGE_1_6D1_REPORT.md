# 阶段 1.6D.1：积雪算法修复与局部美术精修报告（纯白模）

> **当前验收状态**：已在保留 1.6B.2 一级结构、1.6C 有效成果与 1.6D 历史工程（`487f11c`）的前提下，完成 5 项必改问题修复、5 项物理与几何专项检测以及全部 7 张 `1920×1080` 验收图输出，**尚未通过人工美术验收**，现停驻等待人工审查（未进入阶段 2）。

---

## 一、五项必改问题修复记录

1. **修复 `build_volumetric_snow_for_object()` 的 `bot_positions` 失效缺陷**：
   - **原问题**：1.6D 中 `extrude_face_region` 从已经抬升的雪顶位置向下挤出，导致厚雪区域的底面悬于原始裸岩表面上方。
   - **修复方案**（[build_terrain_snow_v16_d1.py](file:///D:/Projects/SkyfrostNail/build_terrain_snow_v16_d1.py)）：在抬升雪顶前先记录每个顶点的原始裸岩世界坐标 `orig_co` 与法向 `orig_n`，将底面坐标 `idx_to_bot` 严格锚定于 `orig_co - Z * (0.80 * embed_depth)`，在区域挤出后直接覆写所有底面顶点坐标，确保积雪底面真正嵌入原始裸岩内部。
2. **消除远景山脊“白色管道状 / 描边状”积雪**：
   - **根因定位**：远景三维山体（`BG1/BG2/BG3`）后坡（`wn.y > 0.05`）生成的积雪顶边探出脊线，且存在 1 面宽细条带。
   - **修复方案**：对远景山脉启用 `front_facing_only=True`（过滤后坡雪面探出）、`strip_narrow_ribbons=True`（剥离 1 面宽条带）、`min_island_area=160–180 m²`（过滤零散小斑块）及边界跳数羽化（`hop=0` 内收、`hop=1` 42%、`hop>=2` 100%）。在 [Stage16D1_vs_Stage16D_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_vs_Stage16D_Comparison.png) 中可见远景白色管道状描边已消除。
3. **中景零散贴片状积雪优化**：
   - 提高中景岩丘积雪连通域面积阈值（`min_island_area=8–12 m²`）并启用条带剥离与跳数羽化，使积雪顺应岩丘主坡面、平顶岩台与凹槽分布。
4. **左侧残留外挂岩体观感修正（表面贴合 + 局部布尔融合）**：
   - 废弃单纯深埋：先通过 `conform_rock_flush_to_mother()` 将 `GEO_A_Left_MultiCliff_02`、`GEO_A_Left_FaultRib_03`、`01` 超出母体表面允许外凸度的顶部圆帽平滑贴合至 `GEO_Left_Mountain_Massif` 崖面，再使用 `BOOLEAN(UNION, EXACT)` 将两处中左凸包直接融合进左山体母体。在 [Stage16D1_BareRock_Check.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_BareRock_Check.png) 与 [Stage16D1_LeftCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_LeftCliff_Closeup.png) 中确认左侧外挂凸包观感已消除。
5. **谷底雪层起伏与岩脚过渡优化**：
   - 将左右山脚雪坡堆积带与盆地风塑雪堤提升至 `10–14 × 7` 高密控制网格，边缘统一深收 `-0.45m` 入地并叠加风塑微起伏，保持主道路、拱门通行空间与上高台石阶清晰可辨。

---

## 二、物理与几何专项验证结果（非仅拓扑封闭检查）

数据来源：[snow_v16_d1_metrics.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/snow_v16_d1_metrics.json)（`54` 个网格 / `101,346` 三角面，其中 `19` 组实体积雪）

| 检测项 | 检测方法 | 实测结果（客观列明） |
| :--- | :--- | :--- |
| **1. 拓扑质量** | `bmesh` 遍历非流形边与退化面 | 19 组积雪 `NM = 0, Deg = 0`；全场景 `Deg = 0`（开放谷底外框与布尔边共 111 条非流形边） |
| **2. 积雪底部与裸岩接触** | 全场景裸岩/地面 `BVHTree.find_nearest` 测算底面顶点嵌入率 | 全部 14 组岩体/遗迹积雪底面嵌入率 **`88.9%–100%`**（`BG1=100%`, `BG3=99.8%`, `RightMassif=99.3%`, `LeftMassif=98.9%`, `Archway=94.2%`）；5 组谷底雪堤底面全位于单层谷底网格下方 `-1.35m` |
| **3. 积雪悬空检测** | 对每组雪体底面采样点发射向上/向下射线检测下方承托间隙 | **`floating_snow_meshes = 0`**，全部 19 组积雪 `max_hover_gap_m = 0.0m` |
| **4. 网格自交检测** | `BVHTree.overlap` 排除共顶点邻接面后统计非邻接相交三角对 | 总计 **`251`** 对（已由垂直底面挤出修复前的 1,229 对下降 79.6%）：13 组积雪为 **`0`** 对；剩余集中于尖锐内凹岩褶处（`LeftMassif=98`, `MidOutcrop_Main=78`, `Archway=58`, `RightMassif=10`, `BG2=4`, `RightBase_Ledge04=3`），客观记录待后续精修 |
| **5. 积雪实际厚度** | 实测雪顶至原始裸岩表面位移 | 远景均值 `0.30–0.38m`；左右山肩均值 `0.39–0.50m`；岩台均值 `0.21–0.28m`；拱门顶冠 `0.16–0.17m`；山脚雪坡 `0.78–0.84m`（最高 `1.56m`） |

---

## 三、本轮交付文件清单（1920×1080，纯白模）

- **Blender 工程（Git LFS）**：[dragonspine_terrain_snow_v16_d1.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_snow_v16_d1.blend)
- **脚本与文档**：
  - [build_terrain_snow_v16_d1.py](file:///D:/Projects/SkyfrostNail/build_terrain_snow_v16_d1.py) · [render_stage_1_6d1.py](file:///D:/Projects/SkyfrostNail/render_stage_1_6d1.py)
  - [STAGE_1_6D1_REPORT.md](file:///D:/Projects/SkyfrostNail/STAGE_1_6D1_REPORT.md) · [snow_v16_d1_metrics.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/snow_v16_d1_metrics.json)
  - 已更新：[DRAGONSPINE_TERRAIN_STANDARD.md](file:///D:/Projects/SkyfrostNail/DRAGONSPINE_TERRAIN_STANDARD.md) · [STATUS.md](file:///D:/Projects/SkyfrostNail/STATUS.md)
- **7 张 1920×1080 公开渲染图**：
  1. [Stage16D1_Panorama.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_Panorama.png)
  2. [Stage16D1_RefMatch_View.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_RefMatch_View.png)
  3. [Stage16D1_LeftCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_LeftCliff_Closeup.png)
  4. [Stage16D1_RightCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_RightCliff_Closeup.png)
  5. [Stage16D1_SnowRock_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_SnowRock_Closeup.png)
  6. [Stage16D1_BareRock_Check.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_BareRock_Check.png)
  7. [Stage16D1_vs_Stage16D_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/Stage16D1_vs_Stage16D_Comparison.png)
- **仅本地对照图（未上传）**：`renders/stage_1_6d1/LocalOnly_RefVsStage16D1_Match.png`

---

## 四、约束确认

- 寒天之钉冻结未动；阶段 1.6D 及更早全部历史工程完整保留未覆盖。
- 未进入阶段 2，未自行宣布美术验收通过，现停驻等待人工审查。
