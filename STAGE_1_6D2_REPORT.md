# 阶段 1.6D.2：物理悬空问题定向修复与独立验证报告

> **当前验收状态**：已针对提交 `9979599` 真实物理审计检出的全部 5 组悬空雪体完成定向修复，并通过**未经修改**的 [verify_snow_physics.py](file:///D:/Projects/SkyfrostNail/verify_snow_physics.py) 独立复测（**19 / 19 全部 PASS，`max_hover_gap_scene_m = 0.0m`，`total_floating_regions = 0`**），现停驻等待人工美术验收（未自行宣布通过，未进入阶段 2）。

---

## 一、五组悬空问题的定向修复说明

1. **`SNOW_A_Far_BG1_Slopes` / `SNOW_A_Far_BG2_Leeward` / `SNOW_A_Far_BG3_Leeward`（原整体悬空 1.96–2.05m）**：
   - **修复**：在 `fix_all_bare_rock_geometry()` 下沉远景山体 `-2.8m` 后立即调用 `bpy.context.view_layer.update()` 刷新全部 `matrix_world` 变换矩阵，确保远景雪层严格生成于下沉后的真实山体表面。
   - **结果**：3 组远景雪体全部由 `FAIL` 转为 **`PASS`**（`maxGap = 0.0m, floatArea = 0.0%, regions = 0, selfInt = 0`），[Stage16D2_vs_Stage16D1_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/Stage16D2_vs_Stage16D1_Comparison.png) 中远景悬空暗缝完全消失。
2. **`SNOW_A_LeftMassif_Shoulders`（原局部悬空 3.164m，3 处区域）**：
   - **修复**：将雪顶内部平滑限定为仅 Z 轴方向（防止横向拉离陡峭崖棱），对底面超出母体锐棱的顶点沿 `-normal` 内收，并在挤出前对所有大三角面全子采样点执行 `ray_parity_inside_closed_bvh` 剔除悬挑边缘碎面。
   - **结果**：由 `FAIL` 转为 **`PASS`**（`maxGap = 0.0m, floatArea = 0.0%, regions = 0`，自交由 98 降至 56）。
3. **`SNOW_D_RuinArchway_Caps`（原局部悬空 2.418m，24 处区域）**：
   - **修复**：独立实现 `build_ruin_archway_snow_caps()`，仅选取顶部无遮挡水平面（`wn.z >= 0.96`），将雪枕轮廓按 86%–55% 自适应内缩至柱顶承托面内部并锚定于顶冠表层（`-0.025m`），杜绝探出柱缘悬空。
   - **结果**：由 `FAIL` 转为 **`PASS`**（`maxGap = 0.0m, floatArea = 0.0%, regions = 0`）。

---

## 二、未经修改的独立物理验收复测对比（1.6D.1 vs 1.6D.2）

数据来源：[snow_physics_audit_v16_d2.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/snow_physics_audit_v16_d2.json)（共遍历 19 组雪体、43,423 个底面密集重心采样点）

| 验收指标 | 阶段 1.6D.1（`9979599` 审计） | 阶段 1.6D.2（本轮修复后） |
| :--- | ---: | ---: |
| 雪体总数 | 19 | 19 |
| **通过数量（`PASS`）** | 14 | **19** |
| **失败数量（`FAIL`）** | 5 | **0** |
| **整体悬空数量（`whole_floating`）** | 3 | **0** |
| **局部悬空数量（`local_floating`）** | 5 | **0** |
| **无有效样本数量（`no_sample`）** | 0 | **0** |
| **全场景最大悬空间距（`max_hover_gap_scene_m`）** | `3.164 m` | **`0.0 m`** |
| **连续悬空区域总数（`total_floating_regions`）** | 33 | **0** |
| **非邻接自交三角对总数（`total_self_intersections`）** | 251 | **213**（12 组为 0；剩余分布于局部内凹岩褶，如实记录） |

---

## 三、本轮交付文件清单（1920×1080，纯白模）

- **独立 Blender 工程（Git LFS）**：[dragonspine_terrain_snow_v16_d2.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_snow_v16_d2.blend)
- **生成与渲染脚本**：[build_terrain_snow_v16_d2.py](file:///D:/Projects/SkyfrostNail/build_terrain_snow_v16_d2.py) · [render_stage_1_6d2.py](file:///D:/Projects/SkyfrostNail/render_stage_1_6d2.py)
- **报告与物理审计 JSON**：[STAGE_1_6D2_REPORT.md](file:///D:/Projects/SkyfrostNail/STAGE_1_6D2_REPORT.md) · [snow_physics_audit_v16_d2.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/snow_physics_audit_v16_d2.json) · [STATUS.md](file:///D:/Projects/SkyfrostNail/STATUS.md)
- **5 张 1920×1080 公开渲染图与对比图**：
  1. [Stage16D2_RefMatch_View.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/Stage16D2_RefMatch_View.png)
  2. [Stage16D2_Panorama.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/Stage16D2_Panorama.png)
  3. [Stage16D2_LeftCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/Stage16D2_LeftCliff_Closeup.png)
  4. [Stage16D2_SnowRock_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/Stage16D2_SnowRock_Closeup.png)
  5. [Stage16D2_vs_Stage16D1_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d2/Stage16D2_vs_Stage16D1_Comparison.png)
- **仅本地对照图（`.gitignore` 隔离，不上传）**：`renders/stage_1_6d2/LocalOnly_RefVsStage16D2_Match.png`

---

## 四、约束确认

- 未修改 `verify_snow_physics.py` 或任何历史 `.blend` 工程（1.6D、1.6D.1 完整保留）；寒天之钉保持冻结。
- 未进入阶段 2，现停驻等待人工验收。
