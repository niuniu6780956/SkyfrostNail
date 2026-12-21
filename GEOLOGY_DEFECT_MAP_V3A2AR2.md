# Stage 3A.2A-R.2 精修前问题定位图（GEOLOGY_DEFECT_MAP_V3A2AR2）

> **阶段**：Stage 3A.2A-R.2 · 子阶段 R2.1（基线核查与缺陷逐项定位）  
> **实际施工基线**：`stage-3a2ar1-geology-fusion` @ `48a81e8d5a643ea6badd53e1fa392f4c871f3790`  
> **新开发分支**：`stage-3a2ar2-geology-refinement`（基于 `48a81e8d` 独立创建）  
> **被检工程**：`dragonspine_geology_fusion_v3a2ar1.blend`（SHA-256：`746ba8b1f8c0438925c935fb49e644a829a302d984ca2dc48b5fdc706ff15471`，完整保留零覆盖）  
> **上一阶段人工美术验收**：`80 / 100`（未达 85 分通过线），目标解决全部 8 项实测几何与融合缺陷。  
> **测试区域范围（严格限定）**：`X = [+10.0, +80.0]m`，`Y = [204.0, 262.0]m`，`Z = [12.5, 103.5]m`（区外对象与几何 100% 保持零改动）。

---

## 一、R2.1 精修前诊断依据（新增 7 张无遮挡诊断视图 + 31 对象世界坐标清册）

在 `renders/stage_3a2ar2/diag/` 下对 `dragonspine_geology_fusion_v3a2ar1.blend` 执行了只读诊断渲染与对象空间坐标导出（`r1_objects_inventory.json`），首次彻底移除了外部地形遮挡，暴露出 R1 验收图中未完全可见的深层问题：

- `renders/stage_3a2ar2/diag/Diag_R1_Region_Unobstructed_Back.png`（全区无遮挡背面诊断）
- `renders/stage_3a2ar2/diag/Diag_R1_Region_Unobstructed_Left.png`（全区无遮挡南侧诊断）
- `renders/stage_3a2ar2/diag/Diag_R1_Region_Unobstructed_Right.png`（全区无遮挡北侧诊断）
- `renders/stage_3a2ar2/diag/Diag_R1_CoreOnly_Front.png`（独立基体正面诊断）
- `renders/stage_3a2ar2/diag/Diag_R1_CoreOnly_Back.png`（独立基体背面诊断）
- `renders/stage_3a2ar2/diag/Diag_R1_CoreOnly_Left.png`（独立基体南侧诊断）
- `renders/stage_3a2ar2/diag/Diag_R1_CoreOnly_Right.png`（独立基体北侧诊断）
- 结合 R1 既有验收图：`TestRegion_Final_Overview.png`、`TestRegion_Final_Top.png`、`TestRegion_HumanEye_Clay.png`、`RockCore_Connection_Closeup_01.png`、`RockCore_Connection_Closeup_02.png`、`Ridge_Silhouette.png`、`MountainFoot_Transition.png`、`SnowRock_Local_Test.png`。

---

## 二、逐项问题定位表（覆盖全部 8 类人工验收问题）

| 问题编号 | 缺陷类别 | 优先级 | 涉及对象名称 | 世界坐标 / 范围 `(X, Y, Z)` (m) | 问题截图依据 | 具体成因与视觉表现 | Stage 3A.2A-R.2 定向修复方案 |
|---|---|---:|---|---|---|---|---|
| **D-01** | 岩体与基体黑色空隙与贴附感 | **P0** | `R1_PRIM_03_NorthExitWall_A01`、`R1_PRIM_02_CentralProw_D02`、`R1_CONN_03_Collar_NorthWall` | `(38.5, 250.5, 48.5)` 与 `(36.5, 234.0, 28.6)`；下缘悬挑腔 `X=[21..34], Y=[234..252], Z=[22..44]` | `MountainFoot_Transition.png`（左上）、`TestRegion_HumanEye_Clay.png`（左中） | 岩石下腹部圆润悬挑于基体冲沟斜坡上方，形成深黑色倒角阴影腔与贴附感 | 加深 `R1_PRIM_02/03` 沿法向嵌深、微调俯仰使锐利断面向外；沿 `-26°` 走向构建带锋利二面角的楔形地质托座桥紧密托承底缘（严禁光滑凸起或几何块填缝） |
| **D-02** | 中下段岩肋局部深缝与模型接缝 | **P0** | `R1_SEC_05_DihedralRib1_A05`、`R1_PRIM_01_SouthFaultWall_D02`、`R1_SEC_07_FractureBlock1_A04` | `(34.5, 224.5, 30.4)`、`(32.5, 213.5, 15.0)`、`(35.5, 241.5, 43.5)` | `RockCore_Connection_Closeup_01.png`（中左）、`RockCore_Connection_Closeup_02.png` | `R1_SEC_05` 左侧存在尖锐黑洞隙，`R1_SEC_07` 与 `R1_PRIM_02` 间夹角缺乏过渡岩脊 | 调整 `R1_SEC_05` 与 `R1_SEC_07` 嵌入与方位角对齐共轭节理面，并通过定向楔形断层连接面与局部小尺度崩裂岩块完成地质衔接，保留自然窄断层缝而非机械填死 |
| **D-03** | 独立基体两侧大面积光滑斜坡 + 浮空薄壳底面 | **P0** | `R1_GEO_Core_ExitEast_Sculpted` | 南侧 `Y=[204..218]`、北侧 `Y=[246..262]`、东背坡 `X=[66..80]` 及悬空底壳 `Z_bot=z_base-14m` | `Diag_R1_CoreOnly_Front.png`、`Diag_R1_CoreOnly_Left.png`、`Diag_R1_CoreOnly_Right.png`、`Diag_R1_CoreOnly_Back.png`、`GeologyCore_Only_Final.png` | R1 有机边界遮罩在南北两侧衰减过急导致两侧光滑坡面；且 `z_bot=z_base-14` 使独立基体背面呈现悬浮 14m 厚倾斜平板壳 | 1) 将基体底面真正锚固至谷底基岩基准面（实体接地，绝不浮空）；2) 将三级定向花岗岩断层/阶台/冲沟完整扩展至南北两翼及东侧冰川背壁，确保无任何外部岩石时五视图基体均具完整高山地质形态 |
| **D-04** | 基体中央垂直挤压条纹与东山脊网格阶梯 | **P0** | `R1_GEO_Core_ExitEast_Sculpted`、`R1_PRIM_06_RidgeCrestHorn_A03`、`R1_PRIM_07_SouthRidgeSpur_A03` | 东山脊主脊 `X=[58..76], Y=[210..258], Z=[70..119]`；基体中脊 `X=[25..62], Y=[216..248]` | `Diag_R1_CoreOnly_Front.png`、`Diag_R1_CoreOnly_Right.png`、`TestRegion_Final_Top.png`、`Ridge_Silhouette.png` | R1 采用不连续 Voronoi `min()` 平面跳变直接作用于正交 XY 网格，在斜交边界产生垂直挤出条纹及 `0.8–1.2m` 锯齿阶梯 | 废弃不连续跳变边界：改用**连续平滑-锐利二面角平面交集（`smooth_min / smooth_max`，折痕宽 `k=1.5–2.2m` 跨 2–3 网格单元）+ 山脊线局部切向边松弛**，在保持 0 曲率硬朗平面与锐利山脊转折的同时 100% 根除网格锯齿阶梯与垂直条纹 |
| **D-05** | 连接护领裙边穿透核心体底面形成细长竖片 | **P1** | `R1_CONN_01_Collar_SouthWall`、`R1_CONN_02_Collar_CentralProw`、`R1_CONN_03_Collar_NorthWall`、`R1_CONN_04_Collar_UpperRidge` | `Z_bot` 在 `(25..55, 203..265)` 处向下探出旧薄壳基体底缘 | `Diag_R1_Region_Unobstructed_Back.png`（底部左右竖片）、`Diag_R1_Region_Unobstructed_Right.png` | 护领底部深度 `z_s - 6.5m` 未钳制在基体实心体内，且 R1 基体过薄导致底部竖直边缘裸露 | 将全部 4 个楔形地质连接桥的底面严格收束嵌入加厚接地后的 `R2_GEO_Core` 内部，外缘完全收敛于山体实心内部，确保背面与两侧零露底竖片 |
| **D-06** | 岩石间地质断裂面连续性不足 & 局部岩石偏圆润 | **P1** | `R1_PRIM_02_CentralProw_D02`、`R1_PRIM_03_NorthExitWall_A01`、`R1_PRIM_05_UpperBastion_D01`、`R1_PRIM_06_RidgeCrestHorn_A03`、`R1_SEC_03_MidShelf_A02` | 主崖中上段 `X=[34..68], Y=[218..256], Z=[30..108]` | `TestRegion_Final_Front.png`、`FaultStrata_Closeup.png`、`Ridge_Silhouette.png` | 部分实例将扫描模型相对圆滑的风化背面向外暴露，且相邻岩层倾角偏差大导致断裂线中断 | **零修改共享源网格**，仅通过精选朝向旋转使每个实例最硬朗的断裂棱面向峡谷外侧与主光，统一至 `J1(-26° 走向, 56–66° 倾角)` 与 `J2(+56° 共轭节理)` 双构造组，并将圆润背面深嵌基体内部 |
| **D-07** | 山脚与谷底过渡仍有模型拼接感 | **P1** | `R1_CONN_05_TalusCone_MainCouloir`、`R1_CONN_06_TalusCone_NorthCouloir`、`R1_TAL_01..08`、`R1_SEC_01_SnowTerrace_A02`、`R1_SEC_02_SouthBench_A02` | 山脚过渡带 `X=[10..34], Y=[205..256], Z=[13..28]`（紧邻 `1.75m` 人物 `(11.5, 224.0)`） | `MountainFoot_Transition.png`、`TestRegion_HumanEye_Clay.png` | 冲沟倒石堆前缘呈较光滑的三角斜坡且底部与平直谷底道路交界略突兀；`R1_SEC_01` 与 `R1_TAL_01` 间有阶梯状硬边 | 将两处冲沟倒石堆升级为带块面崩积棱脊与自然缓坡坡趾的闭合流形碎石扇，精确贴合 `TERRAIN_PATH`；重排 `R1_TAL_01..08` 形成“冲沟口大岩块→中坡棱岩→坡脚散落碎石”自然重力扇弧，同时严格保留人物处峡谷通行道路净空 |
| **D-08** | 局部积雪呈独立白色软垫观感 | **P1** | `R1_SNOW_ExitTerrace`（支撑体 `R1_SEC_01_SnowTerrace_A02`） | `X=[17.2..20.6], Y=[220.4..224.1], Z=[19.0..20.7]` | `SnowRock_Local_Test.png` | 椭圆余弦穹顶算法使积雪外观像一块鼓起的椭圆白色坐垫，缺乏靠崖堆积厚度梯度与沿岩槽延伸的边缘自然羽化 | 保持原承雪岩台范围不扩建，将雪层重构为**背崖厚、前缘薄的非对称多叶风积雪舌**：靠上坡岩壁凹槽自然增厚紧贴岩缝，顺岩台微凹地形自然延伸，表面加入克制的风吹雪脊起伏，并确保 100% 通过未改版 `verify_snow_physics.verify_snow_object` |
| **D-09** | 背面及侧面验收视图被外部未改地形遮挡 | **P1** | 正式相机 `R1_CAM_03_Back` + 缺独立 Left / Right 无遮挡评审视角 | 东后坡 `X > 80m`、南侧 `Y < 204m`、北侧 `Y > 262m` | R1 `TestRegion_Final_Back.png` | 外部冻结 `GEO_Core_06` 遮挡了 R1 背面 70% 视野，无法证明背面几何完整 | 严守正式场景布局 100% 不动；新增固化验收相机 `R2_CAM_Left` / `R2_CAM_Right` / 优化 `R2_CAM_Back_Inspect`，在背面/侧面/独立基体验收渲染阶段临时隐藏区外遮挡物，完整展示测试区 360° 几何质量 |

---

## 三、23 个岩石实例与 6 个连接网格逐一复核处置表

| 对象名称 | R1 问题状态 | R2 处置策略 |
|---|---|---|
| `R1_PRIM_01_SouthFaultWall_D02` | 底部与南侧坡脚过渡略硬 | 保持主位，微调偏航对齐 `-26°` 主断层，南翼基体加厚解理岩阶咬合其侧翼 |
| `R1_PRIM_02_CentralProw_D02` | 偏圆润侧叶外露 + 下缘阴影腔 (D-01/D-06) | 旋转亮出锋利主断棱，嵌深加大，配楔形断层托座桥 `R1_CONN_02` 消除暗腔 |
| `R1_PRIM_03_NorthExitWall_A01` | 左下角明显悬挑黑腔 + 背面圆润 (D-01/D-06) | 下沉加深嵌入 + 旋转对准共轭解理面，与 `R1_CONN_03` 楔形护领紧密咬合 |
| `R1_PRIM_04_MidStrataTurn_A01` | 与上部断层衔接稍弱 (D-06) | 微调倾角对齐 `J1` 主断裂面，与 `R1_PRIM_02`、`R1_PRIM_05` 构成连续斜向岩层 |
| `R1_PRIM_05_UpperBastion_D01` | 顶部圆润面略多 (D-06) | 旋转亮出顶部锋利棱脊，略降高度避免在山脊剪影中呈圆包状 |
| `R1_PRIM_06_RidgeCrestHorn_A03` | 与东脊阶梯核心交界处略显独立孤峰 (D-04/D-06) | 深嵌进重修后的无阶梯东脊刃线，微调倾角形成非对称阿尔卑斯主峰角 |
| `R1_PRIM_07_SouthRidgeSpur_A03` | 南脊处孤立感稍强 (D-04) | 深嵌南翼新雕岩脊，构成主副高差错落的次级支脊 |
| `R1_SEC_01_SnowTerrace_A02` | 承雪核心岩台（稳定，与坡脚衔接略硬） | 保留露天承雪平台位置，由 `R1_CONN_05` 坡脚碎石扇自然托承前缘 |
| `R1_SEC_02_SouthBench_A02` | 与南翼平滑基体脱节 (D-03) | 与新雕南翼基体岩阶无缝咬合，微调嵌深接地 |
| `R1_SEC_03_MidShelf_A02` | 表现良好，微调以增强横向阶梯连贯性 | 微调偏航对齐 `-26°` 主岩层，强化岩阶转折 |
| `R1_SEC_04_NorthGateLedge_A02` | 北翼基体偏平导致略显突兀 (D-03) | 融入新雕北翼断层阶梯基体，强化北出口门廊结构 |
| `R1_SEC_05_DihedralRib1_A05` | 左侧深缝黑洞 (D-02) | 调整方位角与嵌深贴合中央二面角岩槽，消除异常深洞 |
| `R1_SEC_06_DihedralRib2_A05` | 略显孤立岩柱 | 向东深嵌进上坡二面角，充当连续断层岩肋 |
| `R1_SEC_07_FractureBlock1_A04` | 中坡接缝过渡生硬 (D-02) | 旋转亮出硬质折面，深嵌填补 `R1_PRIM_02` 与 `R1_PRIM_03` 间的自然过渡 |
| `R1_SEC_08_FractureBlock2_A04` | 表现良好，微调贴合上脊 | 微调嵌入上坡岩阶，增强中上段断层连续性 |
| `R1_TAL_01..03` (`A04`×3) | 冲沟口落座略显规整，与上部断崖关联不够直接 (D-07) | 调整姿态与坡脚嵌入深度，形成直接承接上方冲沟落石的崩塌巨块组 |
| `R1_TAL_04..08` (`A06`×5) | 与倒石堆前缘存在局部拼装感 (D-07) | 沿新块面倒石堆坡面按重力弧线自然分布并顺坡深嵌，严禁侵占道路 |
| `R1_CONN_01..04`（4 护领） | 底部穿透旧薄壳核心露底 (D-05)，局部分面不够锐利 | 重构为底面完全收敛于实体核心内部、顶面带 `-26°/+56°` 锐利楔形花岗岩解理面的地质过渡桥 |
| `R1_CONN_05..06`（2 倒石堆） | 坡面略光滑、与地面交界偏硬 (D-07) | 重构为多级块面崩积棱脊 + 缓坡羽化坡趾的闭合倒石堆扇，无缝嵌入 `TERRAIN_PATH` |

---

## 四、严格施工红线复核

- **零改源资产**：`A01–A06`、`D01–D02` 共享网格保持 100% 原始哈希不变。
- **零越界施工**：测试区外 139 个场景对象与外部核心顶点 100% 零改动（由 `frozen_asset_integrity_audit.json` 与外部几何哈希校验实证）。
- **零篡改基线与物理验收器**：不覆盖任何历史 `.blend`，不改动 `verify_snow_physics.py` 及任何阈值，不提前推广至全峡谷。
