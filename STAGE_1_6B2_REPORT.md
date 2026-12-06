# 阶段 1.6B.2：一级地貌造型微调报告（纯白模）

> **当前验收状态**：已在保留阶段 1.6B.1 整体结构的前提下完成 4 项定向造型微调与 1080p 渲染，**尚未通过人工美术验收**，现停驻等待人工审查（未进入 1.6C）。

---

## 一、四项定向修正说明（逐条对应）

### 1. 中远景主山体去“馒头化”
- **问题**：阶段 1.6B.1 中 `BG1/BG2/BG3` 及左侧 `L2` 山肩峰顶部转折偏圆钝，呈现一排“馒头”状鼓包。
- **修正**：
  - 将 `build_irregular_massif()` 的山脊与后坡剖面收锐（`sharp_crest=True`，上崖坡比由 `0.32` 收紧至 `0.12–0.16`），强化刃状山脊与倾斜断层切面；
  - 在 `GEO_Far_BG2_TiltedMassif` 与 `GEO_Far_BG3_FarRightPeak` 上显式雕刻**尖锐主峰、深 V 鞍部缺口、次峰与斜倾山肩**；在 `GEO_Far_BG1_Escarpment` 中段切出清晰谷口缺口与东侧折角岩峰；
  - 同时保持全部远景山体真实三维纵深（前后厚度 `121–193m`，`[推测/模型设定值]`），绝不退回平面挡板。

### 2. 右侧近景断崖去“肋条规律感”
- **问题**：阶段 1.6B.1 的 `GEO_Right_Cliff_Massif` 采用 5 条等距支脉，在全景与俯视中呈现较明显的纵向程序条带感。
- **修正**：
  - 取消自动交替肋条，改以 **4 组大尺度非对称断崖块体** 显式构型：
    1. 近景右侧宽幅切角巨型崖壁（`t=0.00–0.31`，保持宽面体量与压迫感）；
    2. 中段大尺度内凹退让岩湾（`t=0.46`，外伸深度由 `30m` 骤退至 `15.5m`，形成深阴影转折）；
    3. 中后段斜向旋转的山肩岩垛（`t=0.68`，法向大幅偏转打破平行感）；
    4. 远侧宽缓退让坡麓（`t=0.96`），自然汇入开放盆地。

### 3. 中景谷盆与谷底地形增强
- **问题**：阶段 1.6B.1 的谷底过渡偏平顺空白，左高台高差与中景岩丘存在感偏弱。
- **修正**：
  - 将左上高台步道抬升至高出下谷 `+5.4m`（`[推测/模型设定值]`），强化高台—石阶—拱门—下谷之间的高差落差与空间叙事；
  - 在谷底加入自然蜿蜒的下凹路径沟槽（`swale`）、右下侧自然岩台隆起（`+3.2m`）、中景岩丘后方的盆地二级跌落，以及多尺度非周期地形起伏；
  - 抬升并锐化 `GEO_Midground_Stepped_Outcrop`（左切面主峰 `Z≈17.6m` + 右平顶岩台 `Z≈12.6m` + 前侧低矮岩架，`[推测/模型设定值]`），并微调前景左下近景岩台入画，增强纵深层次。

### 4. 俯视结构去规则化
- **问题**：阶段 1.6B.1 从正上方俯视时，左右山体支脉排布呈较规则的梳齿/风琴状。
- **修正**：
  - 废弃自动交替“支脉-冲沟”循环，改为对每条控制肋显式指定类型（`slab / peak / bay / notch`）、大幅拉大外伸长度差异（`14.5m–33.5m`）、自由偏转方位角并引入非直线弯曲主脊与低频地质域扭曲（`domain_warp_scale=0.14–0.19`）；
  - 在 [Stage16B2_Side_And_Overhead.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b2/Stage16B2_Side_And_Overhead.png) 右侧俯视图中可见梳齿规律感已彻底打散。

---

## 二、几何与拓扑质量核验

数据来源：[blockout_v16_b2_metrics.json](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b2/blockout_v16_b2_metrics.json)（所有 3D 尺寸均为基于 `1.75m` 人物锚点的`[推测/模型设定值]`）

- **总面数**：`3,786` 三角面（`1,994` 顶点）
- **拓扑质量**：全部 7 座山体/岩丘与 3 个地标参照均为封闭流形网格（`NM = 0, Deg = 0`）；开放谷底网格 `GEO_Valley_Asymmetric_Basin` 仅外框边界边（`84` 条），`Deg = 0`。

---

## 三、本轮交付清单（1920×1080，纯白模）

- **独立 Blender 工程（Git LFS）**：[dragonspine_terrain_blockout_v16_b2.blend](file:///D:/Projects/SkyfrostNail/dragonspine_terrain_blockout_v16_b2.blend)
- **生成与渲染脚本**：[build_terrain_blockout_v16_b2.py](file:///D:/Projects/SkyfrostNail/build_terrain_blockout_v16_b2.py) · [render_stage_1_6b2.py](file:///D:/Projects/SkyfrostNail/render_stage_1_6b2.py)
- **公开渲染图与对比图**：
  - [Stage16B2_RefMatch_View.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b2/Stage16B2_RefMatch_View.png)
  - [Stage16B2_Panorama.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b2/Stage16B2_Panorama.png)
  - [Stage16B2_Side_And_Overhead.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b2/Stage16B2_Side_And_Overhead.png)
  - [Stage16B2_vs_Stage16B1_Comparison.png](file:///D:/Projects/SkyfrostNail/renders/stage_1_6b2/Stage16B2_vs_Stage16B1_Comparison.png)
- **本地专属原作对照图（`.gitignore` 隔离，不上传）**：`renders/stage_1_6b2/LocalOnly_RefVsStage16B2_Match.png`

---

## 四、约束确认

- 阶段 1.6B.1 及全部历史工程完整保留未覆盖；寒天之钉保持冻结。
- 未添加积雪、材质、植被与特效；未进入阶段 1.6C，停驻等待人工美术验收。
