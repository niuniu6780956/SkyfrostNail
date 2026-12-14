# 阶段 3A.1 报告：高质量岩石资产库与建模技术路线重构

- **仓库**：`niuniu6780956/SkyfrostNail`
- **分支**：`stage-3-high-fidelity`（基线 `390b523`）
- **输出工程**：`dragonspine_rock_library_v3a1.blend`（Git LFS）
- **构建与渲染脚本**：`build_rock_library_v3a1.py`、`render_stage_3a1.py`
- **资产清单**：`ROCK_ASSET_MANIFEST.md`
- **雪层物理验收（原版 `verify_snow_physics.verify_snow_object` 核心，零修改阈值）**：**PASS**（`max_hover_gap_m = 0.0m`、`floating_area_ratio = 0.0%`、`contiguous_floating_region_count = 0`，报告见 `renders/stage_3a1/snow_physics_audit_v3a1.json`）

---

## 一、技术路线重构说明（为何淘汰 3A 方案）

阶段 3A 人工验收（65/100 未通过）精准指出：大量规则立方体堆叠后做整体体素融合平滑（Voxel Remesh + Smooth）必然产生“圆角积木/肥皂块”观感，且按粗三角面提取积雪会导致锯齿边。

本阶段严格按照游戏环境美术资产化管线重构：
1. **第一轮尝试（纯程序化平面削切 + 布尔切削）**：验证了无锯齿极坐标平滑雪层算法可行，但通过内部白模视觉自检发现纯 `icosphere` 削切仍残留球面蛋形与方槽切口感，果断否决不提交。
2. **最终采用路线（任务 3 合法 CC0 高质量基底 + 风格化重制）**：从 **Poly Haven（100% CC0 公共领域许可）** 筛选 6 款 360° 闭合真实花岗岩与峭壁扫描资产，剥离写实照片贴图，经统一尺度归一化、游戏级坍缩精简（4.5k–7k 干净面数）与 `32°` 硬棱法线硬化处理，建立 6 款剪影独立、地质结构真实、视觉语言统一的高质量岩石资产库（详见 `ROCK_ASSET_MANIFEST.md`）。

---

## 二、核心交付与验收检查

### 1. 6 款独立岩石资产（A01–A06）
- 在统一影棚尺度下并排陈列，附 `1.75m` 人物尺度参考（`Rock_Asset_Lineup_Clay.png`、`Rock_Asset_Lineup_Material.png`）；
- 关键岩体 `A01`（大型倾斜断层岩壁）与 `A03`（不规则尖锐山脊岩体）输出正面、侧面、斜侧面 2×3 独立三视图（`Hero_Rock_MultiView.png`），确认 360° 闭合、无露底、无圆角积木或土豆感。

### 2. 30m 局部岩壁组合样板
- 严格由库内 `A01–A06` 共 14 个实例组合搭建约 28–30m 高局部岩壁（`Cliff_Assembly_Clay.png`、`Cliff_Assembly_Material.png`）；
- 建立左低右高的清晰山地倾斜走向与前后交错断层脊线，所有中前景与侧翼岩体底部均扎实嵌入 `Z = -0.8 .. -0.3m` 接地，无底部悬空或中部镂空；
- 通过 `Stage3A_vs_Stage3A1_Comparison.png` 在纯白模下直面对比 3A 圆角体素块与 3A.1 真实断裂花岗岩组合的代际差异。

### 3. 局部岩台实体积雪无锯齿测试
- 仅针对前景 `ASM_09_A02` 宽大岩台生成平滑极坐标有机轮廓实体积雪（`SNOW_V3A1_LedgeTest`，56 环向 × 12 径向，外缘光滑连续、中心厚约 `0.52m`、底面全部下探 `-0.18m` 嵌入岩体）；
- 彻底消除 3A 出现的三角形锯齿边缘（见 `SnowRock_Closeup.png`），并通过原版 `verify_snow_physics.py` 核心引擎校验达成 **PASS（`0.0m` 最大悬空、`0.0%` 悬空面积、`0` 处悬空区域）**。

### 4. 中性渲染纪律
- 全程使用中性灰白模与低饱和干净冷灰花岗岩材质（彻底消除 3A 遗留流纹感），中性影棚天空与统一方向主光，**完全关闭浓雾、飘雪、辉光、景深与高饱和天空**。

---

## 三、7 张公开验收图清单（`renders/stage_3a1/`）

1. `Rock_Asset_Lineup_Clay.png` — A01–A06 统一比例白模排布 + 1.75m 人物参考
2. `Rock_Asset_Lineup_Material.png` — A01–A06 统一比例干净岩石材质排布 + 1.75m 人物参考
3. `Hero_Rock_MultiView.png` — A01 与 A03 正面 / 侧面 / 斜侧面 2×3 白模三视图
4. `Cliff_Assembly_Clay.png` — 30m 岩壁组合样板纯白模 + 1.75m 人物参考
5. `Cliff_Assembly_Material.png` — 30m 岩壁组合样板干净材质 + 局部积雪岩台
6. `SnowRock_Closeup.png` — 局部岩台无锯齿实体积雪特写
7. `Stage3A_vs_Stage3A1_Comparison.png` — 阶段 3A vs 3A.1 纯白模同台对比

---

## 四、工程保护与停驻声明

- 3A、2F 及全部历史工程、冻结寒天之钉主体与原版 `verify_snow_physics.py` 源码均完整保留。
- 本阶段未重建完整峡谷，未替换全场景岩体，未进入阶段 3B，**未自行宣称美术达标，现停驻等待人工岩石资产专项验收**。
