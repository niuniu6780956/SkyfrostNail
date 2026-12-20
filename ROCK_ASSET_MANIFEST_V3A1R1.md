# 阶段 3A.1R.1 岩石资产生产清单（ROCK_ASSET_MANIFEST_V3A1R1）

- **所属阶段**：阶段 3A.1R.1（岩石资产收尾与生产准入验收）
- **开发分支**：`stage-3a1-refinement`（基于基线 `180681ab44e9b674be8f9d448e1ed4ce5598e86a`）
- **工程文件**：`dragonspine_rock_library_v3a1r1.blend`
- **工程 SHA-256**：`ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490`
- **构建脚本**：`build_rock_library_v3a1r1.py`（全仓相对路径，可选 `--assets_dir` 覆盖）
- **独立审计脚本**：`verify_rock_library_v3a1r1.py`
- **审计数据来源**：`renders/stage_3a1r1/rock_library_audit_v3a1r1.json`

---

## 一、CC0 合法源素材溯源登记（100% Poly Haven CC0 1.0 Public Domain）

本阶段延续并收尾 Poly Haven CC0 360° 扫描花岗岩网格的风格化处理路线，零游戏提取模型、零未经授权第三方资产：

| 源素材 ID（glTF） | 平台 | 原作者（Poly Haven 官方署名） | 许可证 | 许可链接 | 3A.1R.1 使用资产 |
|---|---|---|---|---|---|
| `namaqualand_boulder_02` | Poly Haven | Greg Zaal, Dario Barresi, Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_02 | `A04`（底裙修剪）, `A05`（底部岩趾）, `A06`（碎岩块） |
| `namaqualand_boulder_03` | Poly Haven | Jenelle van Heerden, Dario Barresi | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_03 | `A01`（主断层壁）, `A02`（下层实体岩台） |
| `namaqualand_boulder_04` | Poly Haven | Jenelle van Heerden, Dario Barresi | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_04 | `A01`（左上错落断层块）, `A03`（主刃脊峰体） |
| `namaqualand_boulder_05` | Poly Haven | Jenelle van Heerden, Dario Barresi | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_05 | `A06`（碎岩块） |
| `namaqualand_boulder_06` | Poly Haven | Greg Zaal, Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_06 | `A01`（右下斜向节理肋）, `A02`（上层岩台）, `A03`（侧翼阶台）, `A05`（竖向解理脊） |
| `namaqualand_boulders_01` | Poly Haven | Greg Zaal, Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulders_01 | `A06`（分离逐块闭环后的主碎岩群） |
| `rock_07` | Poly Haven | Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/rock_07 | `A03`（次级刃脊分叉）, `A05`（主侵蚀岩柱）, `A06`（碎岩块） |

---

## 二、六款生产级岩石资产最终拓扑与尺寸清单（3A.1R.1）

> 严格区分：`true_intra_self_intersections`（同壳内真实破坏性三角形穿透）与 `inter_component_contacts`（`A06` 多块闭合碎岩间的正常接触互嵌）及 `bvh_false_positives_non_piercing`（无真实穿透的包围盒误报）。

| 编号 | Blender 对象名 | 顶点数 | 面数 | 三角面数 | XYZ 尺寸 (m) | Z 轴高度 (m) | 最大包围盒 (m) | 连通分量 | 开口边 | 非流形边 | 闭合流形 | 退化面 | 法线不一致边 | 同壳真实自交 | 块间正常接触 |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| **A01** | `ROCK_A01_TiltedFaultWall` | 2,841 | 5,680 | 5,680 | `14.008 × 13.253 × 12.712` | 12.712 | 14.008 | 1 | **0** | **0** | **True** | **0** | **0** | **0** | 0 |
| **A02** | `ROCK_A02_SteppedTerrace` | 3,101 | 6,200 | 6,200 | `11.107 × 12.380 × 3.858` | 3.858 | 12.380 | 1 | **0** | **0** | **True** | **0** | **0** | **0** | 0 |
| **A03** | `ROCK_A03_JaggedRidgePeak` | 3,001 | 5,998 | 5,998 | `10.925 × 9.637 × 13.427` | 13.427 | 13.427 | 1 | **0** | **0** | **True** | **0** | **0** | **0** | 0 |
| **A04** | `ROCK_A04_FracturedBoulder` | 2,696 | 5,396 | 5,396 | `14.555 × 6.745 × 4.936` | 4.936 | 14.555 | 1 | **0** | **0** | **True** | **0** | **0** | **0** | 0 |
| **A05** | `ROCK_A05_ErodedPillar` | 2,348 | 4,700 | 4,700 | `9.867 × 9.215 × 10.526` | 10.526 | 10.526 | 1 | **0** | **0** | **True** | **0** | **0** | **0** | 0 |
| **A06** | `ROCK_A06_TalusScreeCluster` | 2,705 | 5,400 | 5,400 | `8.464 × 5.786 × 2.090` | 2.090 | 8.464 | 5 | **0** | **0** | **True** | **0** | **0** | 1 | 479 |

---

## 三、3A.1R.1 收尾加工要点（零随机噪声、零体素平滑、零规则布尔方槽）

1. **底缘扫描薄裙修剪封底**：对含沙漠平地薄裙的 `namaqualand_boulder_02`（`A04`、`A05` 底托、`A06` 分块）与 `namaqualand_boulders_01` 分离子体在底部 6–9% Z 处平切封底，消除原始贴地薄裙与绝大多数折皱自交。
2. **仅作用于碰撞面的一环局部自交解缠 + 夹捏边折叠**：99% 以上网格顶点零移动，完整保留所有硬质断裂棱线，将 `A01–A05` 全部清零为 `open=0, nm=0, deg=0, incN=0, trueIntra=0`，并将 `A06` 5 个子块逐块独立闭环封底。
3. **A01 / A03 / A05 定向地质解理面锐化**：沿主断层走向与交切节理面做克制的定向平面解理锐化（`25°–26°` 硬棱），搭配 `A03` 顶部刃脊收束与 `A01`/`A05` 错落断裂辅体融合，消除 3A.1R 残余圆润感与大平板感。
