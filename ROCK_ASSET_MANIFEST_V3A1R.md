# 阶段 3A.1R 岩石资产清单（ROCK_ASSET_MANIFEST_V3A1R）

- **所属阶段**：阶段 3A.1R（岩石资产库与局部岩壁精修）
- **开发分支**：`stage-3a1-refinement`（基于基线 `2dfdaad7e8f409275540a2fd5d347bdfe6974b7b`）
- **工程文件**：`dragonspine_rock_library_v3a1r.blend`
- **工程 SHA-256**：`e7d75b9ed581ca62cb91b813b794784f3f5366bed60fd719ed2765d01b9c2f60`
- **构建脚本**：`build_rock_library_v3a1r.py`（全仓相对路径，可选 `--assets_dir` 参数，零固定 Windows 绝对路径强依赖）
- **独立审计脚本**：`verify_rock_library_v3a1r.py`
- **数据来源**：`renders/stage_3a1r/rock_library_audit_v3a1r.json`（全部指标均为从已保存 `.blend` 独立实测结果，与脚本源码及头部说明 100% 一致）

---

## 一、CC0 合法源素材溯源登记

本阶段继续采用 **Poly Haven CC0 1.0 Public Domain** 开源 360° 扫描花岗岩网格作为几何基底，并经 Blender 布尔融合、不限下限多轮 Collapse 精简、硬棱锐化（32°）与闭合流形修复形成原创风格化高寒山地岩石资产库。零未经授权第三方资产，零游戏提取模型。

| 源素材 ID（glTF） | 平台 | 原作者（Poly Haven 官方署名） | 许可证 | 许可链接 | 3A.1R 使用资产 |
|---|---|---|---|---|---|
| `namaqualand_boulder_02` | Poly Haven | Greg Zaal, Dario Barresi, Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_02 | `A04`, `A05`（底部辅块）, `A06`（碎岩块） |
| `namaqualand_boulder_03` | Poly Haven | Jenelle van Heerden, Dario Barresi | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_03 | `A01`（主岩体）, `A02`（下层实体岩台） |
| `namaqualand_boulder_04` | Poly Haven | Jenelle van Heerden, Dario Barresi | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_04 | `A03`（主山脊峰体） |
| `namaqualand_boulder_05` | Poly Haven | Jenelle van Heerden, Dario Barresi | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_05 | `A01`（次级侧翼扶壁）, `A06`（碎岩块） |
| `namaqualand_boulder_06` | Poly Haven | Greg Zaal, Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulder_06 | `A02`（上层阶梯岩台） |
| `namaqualand_boulders_01` | Poly Haven | Greg Zaal, Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/namaqualand_boulders_01 | `A06`（主碎岩块群） |
| `rock_07` | Poly Haven | Jenelle van Heerden | CC0 1.0 | https://polyhaven.com/a/rock_07 | `A03`（不对称支脊分叉）, `A05`（主侵蚀岩柱）, `A06`（碎岩块） |

> **素材替换与淘汰记录（相较 3A.1）**：
> - **淘汰 `boulder_01`（原 `A05`）**：原 3A.1 中因高频尖刺扫描噪点与 `0.015` 比例下限截断导致 `A05` 残留 `26,772` 面呈毛刺状；替换为干净闭合的 `rock_07` 主体加 `namaqualand_boulder_02` 底部辅块。
> - **淘汰 `coast_land_rocks_02`（原 `A02`）**：原 3A.1 中呈开放底面且尖刺碎片感强、无法形成稳定承雪台面；替换为 `namaqualand_boulder_03`（实体下台）与 `namaqualand_boulder_06`（错落上台）布尔融合的双层闭合阶梯岩台。
> - **淘汰 `coast_rocks_01`（原 `A06`）**：原 3A.1 中呈扁平薄片与底部开口暗缝；替换为 `namaqualand_boulders_01` 与三块闭合花岗岩块组成的立体坡脚碎岩群。

---

## 二、六款独立岩石资产实测拓扑与尺寸清单（3A.1R）

> 明确区分 **Z 轴高度（`height_z_m`）** 与 **最大包围盒尺寸（`max_bbox_dim_m`）**；独立单体资产 `A01–A05` 要求单连通闭合流形，`A06` 碎岩组合允许由多个独立块体组成。

| 编号 | Blender 对象名 | 实际导入源素材 | 顶点数 | 面数 | 三角面数 | XYZ 包围盒尺寸 (m) | Z 轴高度 (m) | 最大包围盒尺寸 (m) | 连通分量 | 开口边 | 非流形边 | 闭合流形 | 退化面 | 法线不一致边 | 自交候选对 |
|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| **A01** | `ROCK_A01_TiltedFaultWall` | `namaqualand_boulder_03` + `namaqualand_boulder_05` | 3,083 | 6,022 | 6,164 | `18.365 × 13.970 × 12.800` | 12.800 | 18.365 | 1 | 0 | 0 | **True** | 0 | 0 | 1 |
| **A02** | `ROCK_A02_SteppedTerrace` | `namaqualand_boulder_03` + `namaqualand_boulder_06` | 3,132 | 6,262 | 6,262 | `11.115 × 12.400 × 3.868` | 3.868 | 12.400 | 1 | 0 | 0 | **True** | 0 | 0 | 14 |
| **A03** | `ROCK_A03_JaggedRidgePeak` | `namaqualand_boulder_04` + `rock_07` | 3,170 | 6,171 | 6,336 | `11.521 × 11.987 × 13.400` | 13.400 | 13.400 | 1 | 0 | 0 | **True** | 0 | 0 | 0 |
| **A04** | `ROCK_A04_FracturedBoulder` | `namaqualand_boulder_02` | 2,695 | 5,402 | 5,402 | `11.051 × 4.908 × 4.956` | 4.956 | 11.051 | 1 | 0 | 0 | **True** | 0 | 0 | 212 |
| **A05** | `ROCK_A05_ErodedPillar` | `rock_07` + `namaqualand_boulder_02` | 2,371 | 4,625 | 4,754 | `9.167 × 8.259 × 10.600` | 10.600 | 10.600 | 1 | 0 | 0 | **True** | 0 | 5 | 94 |
| **A06** | `ROCK_A06_TalusScreeCluster` | `namaqualand_boulders_01` + `rock_07` + `namaqualand_boulder_02` + `namaqualand_boulder_05` | 2,704 | 5,404 | 5,404 | `8.969 × 5.680 × 2.626` | 2.626 | 8.969 | 5 | 4 | 4 | False（多块体，详见已知问题） | 0 | 0 | 622 |

---

## 三、资产风格化与拓扑加工流程说明

1. **移除 0.015 Decimate 下限截断**：改用最多 3 轮不设 0.015 下限（下限 `0.001`）的 `COLLAPSE` 精简，使高密度扫描源均稳定收敛至目标面数（`4,625–6,262` 面）。
2. **局部结构融合而非全局体素平滑**：对 `A01`、`A02`、`A03`、`A05` 使用精确 `BOOLEAN UNION` 拼接自然次级地质体量，彻底禁止 `Voxel Remesh + 全局 Smooth` 的圆角积木路线，也未使用规则立方体布尔切槽。
3. **硬棱法线与流形修复**：执行顶点焊接、孤立碎片裁剪（单体 `A01–A05` 仅保留最大连通体）、超过 2 面共享边的碎裂小面清理、孔洞闭合、退化面消融与 32° 锐边平滑着色。
4. **遗留局限如实记录**：
   - `A04`（212 对）、`A05`（94 对）与 `A06`（622 对）在原始 CC0 扫描微折皱或分块内部交叠处仍存在自交候选面，未见肉眼可见破面，但已在 JSON 与报告中完整保留供审查。
   - `A05` 残留 5 条法线不一致边；`A06` 5 个碎岩块中一处扫描块底缘残留 4 条开口边/非流形边（已如实标注 `is_closed_manifold: false`）。
