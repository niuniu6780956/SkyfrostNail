# 高山花岗岩地质参考分析（Stage 3A.2A-R.1）

> **用途**：为 Stage 3A.2A-R.1 局部山体地质融合样板（`R1_TEST_REGION`：峡谷出口东侧山体 `X=+10..+80m, Y=204..262m`）建立具有真实地质力学依据的结构参考，杜绝“光滑沙丘/融化曲面”与“山坡贴纸岩石”观感。  
> **合规声明**：全部参考来源均为公开教育/知识共享/美国联邦公有领域地质资料（Wikimedia Commons / NPS / USGS），仅用于结构形态分析，不引入任何第三方受版权保护模型或游戏提取资产。

---

## 一、六组真实高山地质参考清单

| 编号 | 地质地貌对象 | 合法公开参考来源（类别/档案链接） | 核心地质结构观察 | 本阶段样板应用策略 |
|---|---|---|---|---|
| **REF-01** | **勃朗峰霞慕尼花岗岩针峰（Aiguille du Midi / Les Drus, Mont Blanc Massif）** | Wikimedia Commons — [Category:Aiguille du Midi](https://commons.wikimedia.org/wiki/Category:Aiguille_du_Midi) · [Category:Les Drus](https://commons.wikimedia.org/wiki/Category:Les_Drus) | 3.1 亿年花岗岩体受板块挤压抬升与冻融风化（gelifraction）切割，形成**三组正交/斜交平面节理**：近直立主断崖面、斜切二面角凹槽（dihedrals / "open-book" corners）及沿节理剥落的尖锐柱脊。表面绝无柔和圆丘，全由大中小尺度的**平面解理折面**构成。 | 作为样板核心体 `R1_GEO_Core_ExitEast_Sculpted` 的表面几何语言基准：用三组斜交平面节理（J1 倾斜主岩层、J2 斜向二面角冲沟、J3 块状解理切面）取代平滑曲面。 |
| **REF-02** | **艾格峰北壁倾斜岩层断崖（Eiger Nordwand, Bernese Alps）** | Wikimedia Commons — [Category:Eigerwand](https://commons.wikimedia.org/wiki/Category:Eigerwand) | 巨型高海拔岩壁呈现清晰、贯穿全壁的**倾斜岩层走向（约 22°–32° 倾向）**；厚薄不等的硬岩层形成突出的斜向陡坎与岩台（非等距规则阶梯），软弱夹层处侵蚀为斜向凹槽与窄长岩棚。 | 确立样板区域统一主走向（`-26°` 倾向山体内部），在 `Z=19, 27, 38, 46, 59, 71, 84m` 布置**非等距、变厚度**断层岩台，使核心体与 `A01/D02` 扫描岩石共享同一倾角。 |
| **REF-03** | **马特洪峰刃脊与东壁（Matterhorn East Face & Hörnli Arête, Pennine Alps）** | Wikimedia Commons — [Category:East side of Matterhorn](https://commons.wikimedia.org/wiki/Category:East_side_of_Matterhorn) · [Category:Matterhorn](https://commons.wikimedia.org/wiki/Category:Matterhorn) | 多条冰斗向源侵蚀交汇形成清晰而不规则的**刃脊（arête）**：主脊线由高耸主峰、次级突脊、天然鞍部（col）与向下分叉的支撑山肋（buttress ribs）构成，脊线锐利但绝非高频像素锯齿。 | 控制样板顶部山脊剪影（`X=60..76m, Z=82..98m`）：构建三座错落主次岩峰 + 天然鞍部 + 5 条斜向向下延伸的岩石支肋。 |
| **REF-04** | **多洛米蒂三尖峰崩塌碎岩裙坡（Tre Cime di Lavaredo Talus Aprons, Dolomites）** | Wikimedia Commons — [Category:Tre Cime di Lavaredo](https://commons.wikimedia.org/wiki/Category:Tre_Cime_di_Lavaredo) · [Category:Talus](https://commons.wikimedia.org/wiki/Category:Talus) | 陡立岩壁下方的碎石不是均匀铺设的薄层，而是从上方**垂直冲沟（couloirs）口部扇形倾泻而出**的锥状碎岩堆（talus cones），休止角约 `28°–34°`，且具有**重力分选特征**：近崖脚堆积大型棱角崩裂岩块，向下渐变为细碎岩屑并自然切入谷底。 | 指导 `R1_CONNECTION_GEOMETRY` 锥状碎岩扇与 `R1_TALUS_TRANSITION`（`A04` 崖脚大块 + `A06` 下坡碎岩）的定向扇形排布，彻底打破直线接触边界。 |
| **REF-05** | **优胜美地花岗岩卸荷节理与二面角崖壁（Yosemite Granite Exfoliation & Dihedrals, NPS/USGS）** | U.S. National Park Service — [Yosemite Geology](https://www.nps.gov/yose/learn/nature/geology.htm) · Wikimedia Commons — [Category:Yosemite National Park](https://commons.wikimedia.org/wiki/Category:Yosemite_National_Park) | 冰川退缩后花岗岩体产生卸荷裂隙（pressure-release jointing），大块岩板沿节理剥落形成**锐利开放书页状二面角（dihedral corners）**与层叠的斜向岩肋，块体与母岩基座之间存在连续过渡的岩根斜肩，不会出现“独立石块贴在光滑斜坡上”的脱节边界。 | 指导 `R1_CONNECTION_GEOMETRY` 岩根连接领口（rock-core collar buttresses）设计：在每个主断层岩壁侧翼与底部构建与母岩解理连续咬合的楔形过渡面。 |
| **REF-06** | **劳特布龙嫩冰川 U 形峡谷崖壁（Lauterbrunnental Glacial Valley, Switzerland）** | Wikimedia Commons — [Category:Lauterbrunnental](https://commons.wikimedia.org/wiki/Category:Lauterbrunnental) · NPS — [Glacial Landforms](https://www.nps.gov/subjects/geology/glacial-landforms.htm) | 冰川刨蚀塑造陡峭峡谷下壁与平缓可通行谷底，崖脚与谷底之间通过连续起伏的冰碛/崩积缓坡衔接，形成强烈的人物尺度压迫感与自然蜿蜒的谷底通道边界。 | 保持峡谷出口道路连续可通行及 1.75m 人物尺度参照，同时用起伏的崩积坡脚自然消解岩壁与平地之间的硬折线。 |

---

## 二、从真实地质到本阶段样板的三级几何转译

为彻底解决 Stage 3A.2A-R 人工评审指出的三大 P0 问题，本阶段将上述 6 组真实地质特征直接转译为样板区域（**峡谷出口东侧山体：`X = +10..+80m, Y = 204..262m, Z = 14..103m`**）的可控三维结构：

1. **一级宏观结构（`R1_GEOLOGY_CORE` — 局部高精度折面地质核心体）**：
   - 将核心体局部采样精度由 3A.2A-R 的 `~5.5m` 提升至 **`~0.68m`**（`106 × 84` 斜交网格），与 `A01–A06` 扫描岩石表面的折面尺度直接对齐；
   - 植入 **7 层非等距倾斜花岗岩断层台地**（倾角 `-26°`）、**5 条斜向突伸支肋与 3 条 V 形二面角冲沟**，以及**块状平面解理折面**（杜绝圆润沙丘、杜绝均匀噪声、杜绝等距楼梯）。
2. **二级岩层结构（`R1_PRIMARY_STRATA` + `R1_SECONDARY_FRACTURES`）**：
   - 将 `FW_R09`、`FW_R10`、`FW_R15`、`CONN_R07`、`SEC_R07`、`SEC_R08`、`SEC_R10` 等扫描岩石从“孤立贴坡”转为**沿同一 `-26°` 断层走向深度嵌入核心体突伸支肋**的主岩壁与断裂岩台，使其平面断裂纹路顺延核心体岩层向外劈裂。
3. **三级连接与坡脚过渡（`R1_CONNECTION_GEOMETRY` + `R1_TALUS_TRANSITION`）**：
   - 新建闭合流形**定向岩根连接结构与锥状崩塌碎岩扇**（`R1_CONN_*`），精确填充主岩体与核心体之间的视觉割裂带与非自然洞穴深缝，同时保留真实的狭窄地质裂隙；
   - 将 `A04` 大块崩裂岩与 `A06` 碎岩堆按真实重力分选规则排布在冲沟口部碎岩扇上，使山脚自然汇入峡谷道路边缘。
