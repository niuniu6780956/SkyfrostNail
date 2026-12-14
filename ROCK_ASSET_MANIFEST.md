# 龙脊雪山高质量岩石资产清单（ROCK_ASSET_MANIFEST）

- **所属阶段**：阶段 3A.1（高质量岩石资产库与建模技术路线重构）
- **分支**：`stage-3-high-fidelity`
- **工程文件**：`dragonspine_rock_library_v3a1.blend`（Git LFS）
- **统一许可与版权合规声明**：
  - 全部 6 款基础岩石扫描网格均来自 **Poly Haven**，采用 **CC0 1.0 Universal（公共领域）** 许可（https://polyhaven.com/license），可合法用于商业与非商业 3D 场景创作与二次修改，**零第三方版权游戏模型提取**。
  - 所有原始照片写实贴图均已剥离，统一经风格化坍缩精简（Collapse Decimation）、`32°` 硬棱法线硬化与龙脊雪山冷灰花岗岩程序化着色器处理，确保 6 款资产视觉语言高度统一。

---

## 一、6 款独立岩石资产明细（A01 – A06）

| 编号 | 资产对象名 | 场景用途 | Poly Haven 源资产 ID | 原作者 | 许可证 | 风格化修改方式 |
|---|---|---|---|---|---|---|
| **A01** | `ROCK_A01_TiltedFaultWall` | 大型倾斜断层岩壁 | `namaqualand_boulder_03` | Jenelle van Heerden, Dario Barresi | CC0 1.0 | 沿地质倾角旋转 `(14°, 24°, 20°)` 并拉升为 `~12.8m` 断层岩体；剥离照片贴图；坍缩精简至 ~6,500 面；`32°` 硬棱折角着色；底部归零接地 |
| **A02** | `ROCK_A02_SteppedTerrace` | 多层错落岩台（承雪主力） | `coast_land_rocks_02` | Rob Tuytel, Rico Cilliers | CC0 1.0 | 调整纵横比 `(1.0, 0.95, 3.6)` 强化阶梯落差与宽大承雪平台；剥离照片贴图；精简至 ~7,000 面；`32°` 硬棱着色 |
| **A03** | `ROCK_A03_JaggedRidgePeak` | 不规则尖锐山脊岩体 | `namaqualand_boulder_04` | Jenelle van Heerden, Dario Barresi | CC0 1.0 | 竖向拉伸 `(0.85, 0.75, 1.65)` 并偏转 `(-12°, 16°, 35°)` 形成不对称尖峻山脊剪影（`~13.2m`）；精简至 ~7,000 面；`32°` 硬棱着色 |
| **A04** | `ROCK_A04_FracturedBoulder` | 大型崩裂岩块 | `namaqualand_boulder_02` | Greg Zaal, Rico Cilliers | CC0 1.0 | 归一化至 `~7.8m` 并拉高至厚重裂块比例；剥离照片贴图；精简至 ~5,500 面；`32°` 硬棱着色 |
| **A05** | `ROCK_A05_ErodedPillar` | 自然侵蚀岩柱 | `boulder_01` | Rico Cilliers | CC0 1.0 | 收窄横截面并竖向拉伸 `(0.58, 0.56, 1.85)` 塑造 `~10.6m` 风化侵蚀岩柱；精简至 ~4,500 面消除扫描细碎噪点；`32°` 硬棱着色 |
| **A06** | `ROCK_A06_TalusScreeCluster` | 坡脚碎岩组合 | `coast_rocks_01` | Rob Tuytel, Rico Cilliers | CC0 1.0 | 抬升碎岩块体厚度 `(1.05, 1.0, 5.2)` 形成坡脚崩落碎岩群；剥离照片贴图；精简至 ~5,500 面；`32°` 硬棱着色 |

---

## 二、统一材质与尺度规范

- **尺度参考**：资产排布影棚与 30m 组合岩壁脚下均放置 `1.75m` 人物尺度参考模型（`REF_Human_175cm_Lineup`、`REF_Human_175cm_Assembly`）。
- **中性检验材质**：
  - `MAT_V3A1_NeutralClay`：纯中性灰漫反射 + 低采样 AO（`samples = 2`），用于纯白模几何质量核验；
  - `MAT_V3A1_CleanGranite`：低饱和冷灰花岗岩底色 + 凸棱微磨损提亮（`Pointiness`）+ 凹槽 AO 压暗，彻底消除 3A 遗留的流纹与大理石纹；
  - `MAT_V3A1_CleanSnow`：纯净高寒积雪白，用于局部无锯齿雪台测试。
