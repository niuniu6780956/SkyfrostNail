# 阶段 1.6C：主景岩体融合与地质结构精修报告（纯白模）

> **当前验收状态**：已完成母体二级地质精修、主景岩体深度嵌入融合、遗迹与忍冬之树地标占位、两轮视觉自检与定向修正以及全部 9 张 1080p 渲染图输出，**尚未通过人工美术验收**，现停驻等待人工审查（未进入 1.6D / 阶段 2）。

---

## 一、工程基础与架构策略

- **继承基线**：直接打开阶段 1.6B.2 已通过验收（76/100）的 [dragonspine_terrain_blockout_v16_b2.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_blockout_v16_b2.blend)，100% 保留一级山体轮廓、峡谷布局、`1.75m` 人物尺度、道路高差与 5 个既有相机/基础光照条件，另存为独立工程 [dragonspine_terrain_detail_v16_c.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_detail_v16_c.blend)。
- **三步融合管线**（[build_terrain_detail_v16_c.py](file:///D:/Projects/SkyfrostNail/build_terrain_detail_v16_c.py)）：
  1. **母体二级地质切面精修（Pass 1）**：对母体山体做轮廓保护型线性细分与定向岩层/交叉节理断层雕刻（按远近分级控制细节密度：近中景细致，远景大面硬朗），消除单一巨型大平面。
  2. **主景岩体选择性深度嵌入（Pass 2）**：从 `dragonspine_hero_rock_library_v1_5_1.blend` 仅导入裸岩版本（`*_Bare`，零积雪终稿），结合 `dragonspine_rock_asset_library.blend` 少量岩台与刃状岩片；所有主景岩体均施加差异化非均匀缩放与斜切矩阵（杜绝克隆重复感），通过 `closest_point_on_mesh` 沿法向反推深埋 `4.5m–12.0m` 并以脚印最低地面锚定（`-1.2m ~ -2.2m`），与母体共享中性灰泥白模材质以保持地质连续性。
  3. **局部遗迹与地标白模细化（Pass 3）**：升级双柱遗迹拱门、上高台石阶，并新增忍冬之树中景岩片环占位。

---

## 二、分区域精修与原作参考依据

> **维度声明**：所有三维世界坐标、岩体缩放尺寸与海拔高度均继续为基于 `1.75m` 人物锚点的**【推测 / 模型设定值】**，非原作官方实测数据。

| 区域 | 主要原作参考依据（本地参考库） | 选用资产（未强行使用全部 8 种） | 精修重点 |
| :--- | :--- | :--- | :--- |
| **A. 左侧主山体** | `Snow-Covered_Path.png`（L1/L2）+ `Dragonspine.png` | `DS_Hero_01/02/03/04/07_Bare` | 强化 52° 斜向断层岩肋、在 `L2` 缺口山肩峰融合刃状岩脊（`DS_Hero_03`），底部以阶梯岩壁衔接左上高台 |
| **B. 右侧断崖** | `Snow-Covered_Path.png`（R1/R2）+ `Dragonspine_Preview.png` + `Wyrmrest_Valley.png` | `DS_Hero_01/04/05/07_Bare` + `DS_Rock_06/12_Bare` | 保留 4 块大尺度非对称断崖结构，在中段退让岩湾嵌入 `DS_Hero_05` 内凹悬挑岩壁，底部以多层平顶岩台自然过渡至谷底 |
| **C. 中景岩丘与谷盆** | `Snow-Covered_Path.png` + `Frostbearing_Tree.png` + `Wyrmrest_Valley.png` | `DS_Hero_04/06_Bare` + `DS_Rock_07/12/13_Bare` | 将中景岩丘改造为切面峰 + 宽阔平顶岩台 + 前置岩架；新增忍冬之树地标占位（八边形低台 + 5 片环状断裂岩片）；保持主路宽度 `> 6m` 连续可通行 |
| **D. 中远景山脉** | `Dragonspine.png` + `Dragonspine_Preview.png` | `DS_Hero_02/06_Bare`（仅 2 处深埋宏观断层） | 严格保留 1.6B.2 主峰、次峰与 V 形缺口，仅做宏观大尺度地质切面强化，控制远景细节密度 |
| **E. 局部遗迹** | `Snow-Covered_Path.png` | 独立白模几何构造 | 升级 `PH_Ruin_Archway`（深埋基座、阶梯柱础、柱身腰线、7 段真实石拱券、厚重顶冠及左侧断墙残块）与 7 级地形嵌入石阶，保留 `1.750m` 人物参照 |

*(注：本峡谷段无洞穴入口地貌需求，故未强行使用 `DS_Hero_08_CavernPortalRock_Bare`。)*

---

## 三、视觉自检与定向修正记录（两轮迭代）

1. **首轮视觉自检发现并修正**：
   - 首轮渲染发现部分半空放置的主景岩体因局部原点位于底部导致底部悬空与过度外凸，破坏了 1.6B.2 外轮廓；且第三人称镜头人物偏画面最下缘。
   - **修正措施**：新增 `embed_into_cliff_surface()`（母体表面法向吸附深埋）与 `min_ground_z_footprint()`（全脚印最低点地面下沉 `-1.6m ~ -2.2m`），彻底消除所有岩体悬空并锁定 1.6B.2 轮廓；调整 `CAM_ThirdPerson` 构图完整呈现人物全身与峡谷压迫感。
2. **第二轮视觉自检发现并修正**：
   - 复检特写图发现 `CAM_RightCliff_Closeup` 被遗迹拱门柱遮挡右半画面，`GEO_A_Left_MultiCliff_02` 顶帽略微外凸，中景岩丘阶梯岩台略偏深埋。
   - **修正措施**：将 `CAM_RightCliff_Closeup` 移至开阔谷盆内实现 100% 无遮挡特写，拉远 `CAM_LeftCliff_Closeup` 展示完整左崖岩层与融合关系；加深 `GEO_A_Left_MultiCliff_02` 嵌入深度并略微抬升中景岩丘阶梯岩台。

---

## 四、几何拓扑质量核验

数据来源：[detail_v16_c_metrics.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/detail_v16_c_metrics.json)

- **网格总数**：`36` 个（总计 `64,490` 三角面 / `32,442` 顶点）
- **退化面（`Deg`）**：**0**（全部 36 个网格均无退化面）
- **非流形边（`NM`）**：全部 35 个山体、主景岩体、岩台与地标网格均为 **`NM = 0`** 封闭流形；仅单层开放谷底地形 `GEO_Valley_Asymmetric_Basin` 含 `84` 条地形外框边界边。

---

## 五、1920×1080 交付渲染图与对照图清单

1. [Stage16C_Panorama.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_Panorama.png)
2. [Stage16C_RefMatch_View.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_RefMatch_View.png)
3. [Stage16C_FirstPerson_165cm.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_FirstPerson_165cm.png)
4. [Stage16C_ThirdPerson.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_ThirdPerson.png)
5. [Stage16C_LeftCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_LeftCliff_Closeup.png)
6. [Stage16C_RightCliff_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_RightCliff_Closeup.png)
7. [Stage16C_Midground_Closeup.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_Midground_Closeup.png)
8. [Stage16C_Side_And_Overhead.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_Side_And_Overhead.png)
9. [Stage16C_vs_Stage16B2_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6c/Stage16C_vs_Stage16B2_Comparison.png)（与 1.6B.2 完全一致的相机、焦距与基础光照）
- **仅本地原作对照图（`.gitignore` 隔离，不上传）**：`renders/stage_1_6c/LocalOnly_RefVsStage16C_Match.png`

---

## 六、客观自检与约束确认

- **客观局限（供人工审查参考）**：近距离特写下，部分深度嵌入的体素重构主景岩体与低面母体斜坡在交界线处仍存在可见几何穿插棱线（未做全局合并重拓扑以保留可调性）；右侧近景局部悬挑岩块顶部切面相对粗犷，适合在后续阶段 1.6D 配合实体积雪覆盖进一步柔化衔接。
- **禁止事项核验**：寒天之钉保持冻结；全部历史工程完整保留未覆盖；未添加积雪终稿、正式材质、植被、云海或雾效；未进入阶段 1.6D 或阶段 2，停驻等待人工美术验收。
