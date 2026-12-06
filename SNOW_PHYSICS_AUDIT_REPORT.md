# 雪层物理验收算法修复与真实审计报告（基线 `12f4827`）

> **本轮范围**：严格冻结 `dragonspine_terrain_snow_v16_d1.blend` 及全部山体、积雪、材质、灯光与相机资产；仅重构物理验收脚本、执行 5 组回归测试，并对现有冻结工程输出真实物理审计结果。**发现的实际几何悬空问题已如实记录，未直接修改模型。**

---

## 一、物理验收算法重构要点（[verify_snow_physics.py](file:///D:/Projects/SkyfrostNail/verify_snow_physics.py)）

1. **拆分整体悬空与局部悬空**：独立输出 `is_whole_floating`（悬空面积占比 `≥ 90%`）与 `has_local_floating`（任一采样点悬空间距 `> 0.08m` 或存在连续悬空区域），彻底禁止用整体嵌入率掩盖局部悬空。
2. **全底面遍历 + 大三角面密集内采样**：取消稀疏抽样，遍历全部底面（`normal.z < -0.20`）；对面积 `0.5–4.0 m²` 三角面加密至 4 点采样，对 `> 4.0 m²` 大三角面加密至 `3×3 ~ 6×6` 重心网格采样。
3. **真实几何内外判定（消除上方岩石干扰）**：
   - 封闭流形支撑体（岩体/遗迹）：双非轴向射线奇偶内外判定（`ray_parity_inside_closed_bvh`）+ 真实表面接触距离（`≤ 0.05m`），外部点仅向 `-Z` 测算真实悬空间距；
   - 开放单层地形（`GEO_Valley_Asymmetric_Basin`）：自上而下垂直射线获取该点精确地表高程 `z_ground` 判定嵌入或真实悬高。
4. **严格限定合法支撑物**：通过 `LEGAL_SUPPORT_MAP` 仅将每个雪体绑定至对应岩体/遗迹与合法地形，排除其他雪体及无关对象。
5. **无有效样本强制失败**：底面有效样本为 0 时直接返回 `FAIL`（`NO_VALID_BOTTOM_SAMPLES`），禁止默认通过。

---

## 二、五组回归测试结果（[test_verify_snow_physics.py](file:///D:/Projects/SkyfrostNail/test_verify_snow_physics.py)）

数据来源：[snow_physics_regression_tests.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/snow_physics_regression_tests.json) — **5 / 5 全部断言通过**。

| 测试用例 | 预期结论 | 实际输出 | 断言结果 |
| :--- | :--- | :--- | :---: |
| **1. 正常贴合** (`test_01_normal_contact`) | `PASS` (`whole=False, local=False, maxGap=0.0`) | `PASS` (`maxGap=0.0m, floatArea=0.0%, regions=0`) | **PASS** |
| **2. 局部翘起** (`test_02_local_lift`, 90% 嵌入 + 10% 翘起 0.45m) | `FAIL` (`LOCAL_FLOATING`, `whole=False, local=True`) | `FAIL` (`maxGap=0.45m, floatArea=15.1%, regions=1`) | **PASS** |
| **3. 完全悬空** (`test_03_whole_floating`, 悬空 1.2m) | `FAIL` (`WHOLE_FLOATING + LOCAL_FLOATING`) | `FAIL` (`maxGap=1.2m, floatArea=100.0%, regions=1`) | **PASS** |
| **4. 上方岩石干扰** (`test_04_overhead_rock_interference`, 悬空 1.0m 且上方有巨岩) | `FAIL`（不得因上方岩石误判嵌入） | `FAIL` (`maxGap=1.0m, floatArea=100.0%, regions=1`) | **PASS** |
| **5. 无有效底面** (`test_05_no_valid_bottom_faces`, 单层朝上面片) | `FAIL` (`NO_VALID_BOTTOM_SAMPLES`) | `FAIL` (`bottom_face_count=0`, `NO_VALID_BOTTOM_SAMPLES`) | **PASS** |

---

## 三、冻结工程 `dragonspine_terrain_snow_v16_d1.blend` 真实物理审计结果

数据来源：[snow_physics_audit_v16_d1.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d1/snow_physics_audit_v16_d1.json)

### 1. 总体汇总
- **检测雪体总数**：`19` 组
- **通过（`PASS`）**：`14` 组（全部 `max_hover_gap = 0.0m, floating_area = 0.0%, regions = 0`）
- **失败（`FAIL`）**：**`5` 组**（其中整体悬空 `3` 组、局部悬空 `5` 组、无有效样本 `0` 组）
- **场景最大悬空间距**：**`3.164 m`**
- **连续悬空区域总数**：**`33`** 处
- **非邻接网格自交总数**：**`251`** 对

### 2. 检出的 5 组实际悬空问题网格明细（按要求仅记录、未修改）

| 问题网格名称 | 状态与失败原因 | 最大悬空间距 | 悬空面积占比 | 连续悬空区域数 | 最严重悬空点世界坐标 `[X, Y, Z]` | 初步根因诊断（供下轮修复参考） |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| **`SNOW_A_Far_BG1_Slopes`** | `FAIL` (`WHOLE + LOCAL`) | **2.051 m** | **100.0%** | 1 | `[-19.095, 181.128, 21.181]` | `fix_all_bare_rock_geometry()` 下沉远景山体 `-2.8m` 后未调用 `view_layer.update()`，生成雪层时读取了过期 `matrix_world` |
| **`SNOW_A_Far_BG2_Leeward`** | `FAIL` (`WHOLE + LOCAL`) | **1.963 m** | **96.5%** | 3 | `[22.178, 247.230, 15.629]` | 同上（远景山体下沉 `-2.8m` 后 `matrix_world` 未刷新） |
| **`SNOW_A_Far_BG3_Leeward`** | `FAIL` (`WHOLE + LOCAL`) | **1.961 m** | **100.0%** | 2 | `[210.634, 317.315, 11.483]` | 同上（远景山体下沉 `-2.8m` 后 `matrix_world` 未刷新） |
| **`SNOW_A_LeftMassif_Shoulders`** | `FAIL` (`LOCAL_FLOATING`) | **3.164 m** | **0.8%** | 3 | `[-15.149, 113.946, 25.890]` | 左山体陡折角/布尔融合交界处存在 3 处局部翘起（占 0.8% 面积，此前被旧脚本整体嵌入率掩盖） |
| **`SNOW_D_RuinArchway_Caps`** | `FAIL` (`LOCAL_FLOATING`) | **2.418 m** | **41.0%** | 24 | `[-4.955, 26.719, 21.221]` | 拱门顶冠/石拱券局部边缘平滑后探出柱顶承托面外侧 |

### 3. 通过物理悬空检测的 14 组雪体
- `SNOW_A_FG_Ledge_Cap`、`SNOW_A_RightMassif_Shoulders`、`SNOW_B_BenchRetain_04`、`SNOW_B_LeftBase_Ledge`、`SNOW_B_RightBase_Ledge04`、`SNOW_B_RightBase_Ledge05`、`SNOW_B_RightOverhang_Plinth`、`SNOW_C_Basin_ArchwaySlopeDrift`、`SNOW_C_Basin_RightDriftBank`、`SNOW_C_LeftFoothill_Apron`、`SNOW_C_RightFoothill_Apron`、`SNOW_D_UpperSteps_HalfBuryBank`、`SNOW_E_MidOutcrop_Main`、`SNOW_E_MidOutcrop_TerraceCap`（全部 `max_hover_gap = 0.0m, floatArea = 0.0%, regions = 0`）。

---

## 四、资产冻结确认

- 本轮未修改 `dragonspine_terrain_snow_v16_d1.blend` 或任何历史 `.blend` 工程，未改动山体、积雪、材质、灯光与相机。
- 寒天之钉保持冻结，未进入阶段 2，停驻等待验收。
