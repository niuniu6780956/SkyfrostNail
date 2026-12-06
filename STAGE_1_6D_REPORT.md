# 阶段 1.6D：实体积雪重构与地貌融合报告（纯白模）

> **当前验收状态**：已完成 1.6C 遗留几何修复、分区实体积雪重构、两轮视觉自检与定向修正、全部 11 张 `1920×1080` 白模验收图及阶段 2 候选技术规范 [DRAGONSPINE_TERRAIN_STANDARD.md](file:///D:/Projects/SkyfrostNail/DRAGONSPINE_TERRAIN_STANDARD.md)，**尚未通过人工美术验收**，现停驻等待人工审查（未进入阶段 2）。

---

## 一、阶段 1.6C 遗留几何问题优先修复（先修几何、后生积雪）

在生成任何积雪前，先对 [dragonspine_terrain_detail_v16_c.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_detail_v16_c.blend) 执行了 4 项裸岩几何修正，并通过关闭全部积雪后的 [Stage16D_BareRock_Check.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_BareRock_Check.png) 独立验证：

1. **左侧主山体外接感修正**：将 `GEO_A_Left_MultiCliff_02` 缩尺并沿左崖内推深埋 `-8.8m`（同时内收 `FaultRib_01/03` 与 `L2_BladePeak_04`），显著缓解原外挂感。
2. **右侧悬挑岩块下部承接修复**：将 `GEO_B_Right_ConcaveBay_02` 深埋入右崖（`+2.6m`）与谷底（`-2.4m`）消除窄颈悬挑，并在悬挑根部正下方新增独立接地承托岩台 `GEO_B_Right_OverhangSupport`（`DS_Hero_04_Bare`），与下部阶梯岩台自然衔接。
3. **中景岩丘与忍冬之树岩片组织强化**：在中景岩丘中上部强化次级断裂切面，并将忍冬之树占位周围 5 片断裂岩片统一深埋 `-1.35m` 接地。
4. **远景山体与谷底黑缝彻底消除**：将 `GEO_Valley_Asymmetric_Basin` 尾部向后延伸 `+90m` 伸入远景山体下方，同时将 `BG1/BG2/BG3` 与远景岩体整体下沉 `-2.8m`；在 [Stage16D_Side_And_Overhead.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_Side_And_Overhead.png) 与 [Stage16D_BareRock_Check.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_BareRock_Check.png) 中确认黑缝断口已完全消失。

---

## 二、分区实体积雪系统设计（23 组封闭流形实体网格）

所有实体积雪独立归档于集合 `09_Stage16D_Volumetric_Snow`（可一键开关用于裸岩校验），采用**坡度承托识别 + 西北主导风向迎背风差异 + 蝴蝶结顶点清理 + 边界法向内收深埋 + 内部温和平滑**管线（[build_terrain_snow_v16_d.py](file:///D:/Projects/SkyfrostNail/build_terrain_snow_v16_d.py)），绝非奶油外壳或均匀描边：

- **A. 山峰与山脊（6 组）**：`Left/Right/FG_Ledge/BG1/BG2/BG3` 背风山肩与鞍部形成自然积雪，刃状脊线与陡峭迎风面保持裸岩；远景雪层厚度与边界内收按距离收薄羽化。
- **B. 断崖与岩台（7 组）**：陡崖保持裸岩主导，积雪仅生成于水平/阶梯岩台（`LeftBase/RightBase/OverhangSupport/BenchRetain`），悬挑底面（`normal.z < 0.36`）零悬浮积雪。
- **C. 山脚与谷底（5 组）**：构建左右山脚三维雪坡堆积带（`SNOW_C_LeftFoothill_Apron`、`SNOW_C_RightFoothill_Apron`）与盆地风塑雪堤，实现岩脚—谷底自然连接，同时保持主路、拱门通行空间与石阶清晰可辨。
- **D. 遗迹区域**：`SNOW_D_RuinArchway_Caps` 在双柱顶冠、柱身腰线与左断墙承托面生成厚实雪帽；`SNOW_D_UpperSteps_HalfBuryBank` 对上高台石阶外缘形成自然半埋过渡。
- **E. 中景岩丘与忍冬之树区域（4 组）**：强化中景阶梯岩丘的雪岩交错层次（陡切面裸岩 + 平顶岩台积雪），忍冬之树地标占位及周围岩片群保持完整清晰、无遮挡。

---

## 三、两轮视觉自检与定向修正记录

1. **视觉自检 Pass 1 发现并修正**：
   - `SNOW_A_FG_Ledge_Cap` 厚度偏高导致同机位镜头中部分遮挡 `REF_Human_175cm` 下半身 → 降低前景岩台雪厚至 `0.08–0.16m`，确保人物 100% 完整可见；
   - 远景 `BG1/BG2/BG3` 积雪边界偏厚产生“纸板阴影描边”感 → 启用 1 级细分、收薄远景雪厚并将边界沿 `-normal` 深收 `0.95–1.05m` 羽化入岩体；
   - `CAM_SnowRock_Closeup` 初始俯角偏低裁切拱门顶冠 → 抬高并后撤镜头完整呈现拱门顶冠雪帽、腰线积雪与岩雪交界；
   - 进一步缩尺并深埋左侧 `GEO_A_Left_MultiCliff_02`。
2. **视觉自检 Pass 2 复检确认**：
   - 远景纸板描边彻底消失，人物参照完全清晰，右侧悬挑承托与中景雪岩交错层次自然，黑缝为零；
   - **客观透明备注（供人工审查）**：在 [Stage16D_BareRock_Check.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_BareRock_Check.png) 左上崖面中，中后段 `GEO_A_Left_FaultRib_03` 的上肩圆拱在近中景仍略显独立，后续若需微调可针对该单个对象单独压平或替换。

---

## 四、几何拓扑质量核验

数据来源：[snow_v16_d_metrics.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/snow_v16_d_metrics.json)

- **场景总计**：`60` 个网格（含 `23` 组实体积雪网格），`96,768` 三角面 / `48,892` 顶点。
- **实体积雪拓扑**：全部 **23 组实体积雪网格 `NM = 0, Deg = 0`**（100% 封闭流形实体，零退化面、零尖刺）。
- **场景裸岩拓扑**：全部 36 组山体/岩体/地标 `NM = 0, Deg = 0`（仅单层开放谷底外框含 86 条边界边）。

---

## 五、本轮交付清单（11 张 1920×1080 渲染图 + 候选整山规范）

- **Blender 工程（Git LFS）**：[dragonspine_terrain_snow_v16_d.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_snow_v16_d.blend)
- **脚本与文档**：
  - [build_terrain_snow_v16_d.py](file:///D:/Projects/SkyfrostNail/build_terrain_snow_v16_d.py) · [render_stage_1_6d.py](file:///D:/Projects/SkyfrostNail/render_stage_1_6d.py)
  - [STAGE_1_6D_REPORT.md](file:///D:/Projects/SkyfrostNail/STAGE_1_6D_REPORT.md) · [DRAGONSPINE_TERRAIN_STANDARD.md](file:///D:/Projects/SkyfrostNail/DRAGONSPINE_TERRAIN_STANDARD.md)（阶段 2 候选技术规范）
  - [snow_v16_d_metrics.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/snow_v16_d_metrics.json)
- **11 张 1920×1080 公开白模渲染图**：
  1. [Stage16D_Panorama.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_Panorama.png)
  2. [Stage16D_RefMatch_View.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_RefMatch_View.png)
  3. [Stage16D_FirstPerson_165cm.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_FirstPerson_165cm.png)
  4. [Stage16D_ThirdPerson.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_ThirdPerson.png)
  5. [Stage16D_LeftCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_LeftCliff_Closeup.png)
  6. [Stage16D_RightCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_RightCliff_Closeup.png)
  7. [Stage16D_Midground_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_Midground_Closeup.png)
  8. [Stage16D_SnowRock_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_SnowRock_Closeup.png)
  9. [Stage16D_Side_And_Overhead.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_Side_And_Overhead.png)
  10. [Stage16D_vs_Stage16C_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_vs_Stage16C_Comparison.png)
  11. [Stage16D_BareRock_Check.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6d/Stage16D_BareRock_Check.png)（关雪裸岩校验图）
- **仅本地原作对照图（`.gitignore` 隔离，不上传）**：`renders/stage_1_6d/LocalOnly_RefVsStage16D_Match.png`

---

## 六、约束确认

- 寒天之钉本体及材质保持冻结；全部历史工程完整保留未覆盖。
- 仅使用中性灰裸岩与偏白中性灰积雪双色白模材质，未添加正式纹理、发光材质、云海、天气或雾效。
- 未提前进入阶段 2，现停驻等待人工美术验收。
