# 项目开发状态（STATUS）

> **最后更新**：2026-12-05  
> **当前分支**：`main`  
> **当前基线**：基于阶段 1.5 (`9bebee7`) 完成 **阶段 1.5.1 补充验证与定向精修**（**等待人工美术验收，未自行宣布通过，未进入阶段 2**）

---

## 1. 当前开发阶段

- **当前阶段**：**阶段 1.5.1（主景岩体拓扑清理、坡度差异化积雪精修与「覆雪之路」局部峡谷样板对照验证）**
- **保护状态**：寒天之钉本体及材质、历史 V5/V6 工程、阶段 1（16 种次级岩石库）与阶段 1.5 原工程均**完整保留未覆盖**。

---

## 2. 原作参考来源（本地研究目录 `references/stage_1_5_1/`，已通过 `.gitignore` 排除不上传）

1. `Snow-Covered_Path.png`（《原神》官方 Wiki — 「覆雪之路」峡谷道路、双柱残拱门、两侧陡崖与积雪石阶）
2. `Dragonspine.png`（《原神》官方远景 — 马特洪峰式巨型楔峰、刃状山脊与多层断崖倾斜方向）
3. `Wyrmrest_Valley.png`（《原神》官方实景 — 峡谷侧壁与内凹悬挑岩体）
4. `Frostbearing_Tree.png`（《原神》官方实景 — 忍冬之树直立岩齿与雪岩交界）
5. `Dragonspine_Adventurer_Camp.png`（《原神》官方实景 — 人物与遗迹石墙/松树尺度参照）
6. `Entombed_City_-_Outskirts.png`（《原神》官方实景 — 萨尔·芬德尼尔厚重残墙与雪坡衔接）

---

## 3. 原作对照与实际渲染自检发现的问题（基于 `9bebee7` 实渲染）

1. **机械直槽与方盒洞口问题（`Hero_8Rocks_Bare_1080p.png`）**：`DS_Hero_01/02/07` 布尔差集产生了过于笔直的机械矩形凹槽，`DS_Hero_05/08` 的悬挑底面与洞口呈方盒门框状，缺乏自然地质断裂感。
2. **非流形拓扑残留**：`DS_Hero_01`（3 条）、`DS_Hero_05`（16 条）、`DS_Hero_07`（6 条）在布尔掏空后残留少量非流形边。
3. **积雪同质化与次级岩悬空薄雪（`Prototype_Closeup_SnowRock_1080p.png`）**：8 块主景岩积雪参数过于接近；样板中引用的次级岩石仍沿用阶段 1 薄壳积雪，近景可见明显黑色缝隙与悬浮感。
4. **样板阶梯规律化与视角缺口**：石阶过于整齐平行；缺少用于直接对照原作的第三人称游戏视角与俯视布局图；近景相机取景被左侧大面积空白雪坡占据。

---

## 4. 阶段 1.5.1 定向修改内容与理由

1. **拓扑彻底清零 + 自然地质切割（`build_hero_rock_library_v1_5_1.py`）**：
   - 将 `DS_Hero_01/02/05/07/08` 的矩形切割体替换为**带倾角的锥形楔状裂隙/拱顶切割体**，并在布尔差集后增加一次水密体素封口重网格（`PostCutManifoldSeal`）再执行地质解理与风格化减面，一举消除全部 25 条非流形边并使裂隙与洞口呈现自然花岗岩切面。
2. **按岩体类型差异化精修积雪**：
   - 刃状山脊（`DS_Hero_03`, `th=0.54 / 0.34m`）与巨型楔峰（`DS_Hero_06`, `th=0.55 / 0.36m`）采用风蚀少雪策略，保留 75%+ 裸岩切面；
   - 阶梯岩壁（`DS_Hero_04`, `0.52m`）与洞口/悬挑顶部（`DS_Hero_05/08`, `0.50~0.52m`）形成厚实雪枕并保持悬挑底面 100% 裸岩；
   - 样板中所有次级岩石在场景内原位重构为嵌入式体积积雪，消除旧版薄雪黑缝。
3. **峡谷样板精修与工程参数记录（`build_terrain_prototype_v1_5_1.py`）**：
   - 将石阶改为宽度/倾角/埋深微错落的古旧石板；
   - 保留 `1.75m` 人偶（`REF_Human_175cm`）与 `1.65m` 第一人称相机，新增 **`CAM_Proto_ThirdPerson`** 与 **`CAM_Proto_Overhead`**，重对焦 `CAM_Proto_Closeup`。
   - **实测空间参数**（见 `renders/stage_1_5_1/prototype_metrics_v1_5_1.json`）：样板范围 `60m × 60m`、可通行道路宽 `4.4m`、峡谷净宽 `16.0 ~ 22.0m`、两侧岩壁高 `14.5 ~ 26.5m`、残拱门总高 `6.47m`（净跨 `3.62m`）、人偶高 `1.75m`、第一人称眼高 `1.65m`。

---

## 5. 拓扑检测前后对照结果（`hero_rock_qa_v1_5_1.json`）

| 资产 ID | 阶段 1.5 非流形边 | 阶段 1.5.1 非流形边 | 退化面 | 裸岩三角面 | 有向体积 `m³` | 积雪参数 (`thresh / thick`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `DS_Hero_01_MultiTierCliff` | `3` | **`0`** | `0` | `3,600` | `+391.65` | `0.48 / 0.42m` |
| `DS_Hero_02_TiltedFaultWall` | `0` | **`0`** | `0` | `3,600` | `+227.02` | `0.44 / 0.46m` |
| `DS_Hero_03_BladeRidge` | `0` | **`0`** | `0` | `3,600` | `+257.44` | `0.54 / 0.34m` |
| `DS_Hero_04_SteppedStrataWall` | `0` | **`0`** | `0` | `3,598` | `+180.64` | `0.46 / 0.52m` |
| `DS_Hero_05_ConcaveOverhang` | `16` | **`0`** | `0` | `3,600` | `+345.98` | `0.48 / 0.50m` |
| `DS_Hero_06_GiantWedgePeak` | `0` | **`0`** | `0` | `3,600` | `+367.70` | `0.55 / 0.36m` |
| `DS_Hero_07_CanyonSidewall` | `6` | **`0`** | `0` | `3,600` | `+452.57` | `0.46 / 0.48m` |
| `DS_Hero_08_CavernPortalRock` | `0` | **`0`** | `0` | `3,600` | `+491.86` | `0.48 / 0.52m` |
| **合计** | `25` | **`0`** | **`0`** | `28,798` | 全部向外正常 | — |

---

## 6. 仍存在的问题（如实记录，供人工美术复审）

1. **`Prototype_ThirdPerson.png` 人偶构图偏低**：第三人称相机位于人偶后上方 5.2m 处向前俯仰看拱门，导致 1.75m 人偶刚好落在画面下缘之外（可在 `Prototype_FirstPerson.png`、`Prototype_Panorama.png` 与 `Prototype_Overhead.png` 中清晰看到人偶）；如需第三人称完整带人偶入镜，可将相机略后撤 1.5m。
2. **`Prototype_Overhead.png` 走廊仍略偏平行**：左右两侧峡谷岩壁整体走向仍呈近似南北走廊，与《覆雪之路》更强的曲折折返感相比仍有提升空间。
3. **`Prototype_Closeup_SnowRock.png` 构图与局部雪贴合**：画面左侧仍有较大面积平滑雪坡，右下角次级岩顶部的积雪边缘略显扁平。
4. **`DS_Hero_04_SteppedStrataWall` 中层台面积雪**：在 `Hero_8Rocks_Snow.png` 右上角可见两处较小的裸岩漏窗。

---

## 7. 阶段 1.5.1 新增工程与渲染路径（全部 `1920×1080` PNG）

- **独立版 Blender 工程（Git LFS）**：
  - `dragonspine_hero_rock_library_v1_5_1.blend`（脚本：`build_hero_rock_library_v1_5_1.py`）
  - `dragonspine_terrain_prototype_v1_5_1.blend`（脚本：`build_terrain_prototype_v1_5_1.py`）
- **公开发布的 1920×1080 渲染图（`renders/stage_1_5_1/`）**：
  - `Hero_8Rocks_Bare.png` · `Hero_8Rocks_Snow.png`
  - `Prototype_Panorama.png` · `Prototype_FirstPerson.png` · `Prototype_Closeup_SnowRock.png` · `Prototype_ThirdPerson.png` · `Prototype_Overhead.png`
  - `Stage_1_5_vs_1_5_1_BeforeAfter.png`（修改前后 2×2 对照图）
- **仅本地评审对照图（已 `.gitignore`，不上传第三方版权截图）**：
  - `D:\Projects\SkyfrostNail\renders\stage_1_5_1\LocalOnly_RefVsRender_SnowCoveredPath.png`
