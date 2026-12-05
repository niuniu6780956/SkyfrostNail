# SkyfrostNail — 龙脊雪山与寒天之钉 Blender 3D 程序化重建项目

基于 **Blender 5.2+ & Python (`bpy` / `bmesh`)** 的同人 3D 场景程序化建模项目，目标是以游戏完成「山中之物」任务、**寒天之钉升空后**的状态为视觉参考，从基础风格化岩石资产库出发，逐步高质量复刻《原神》龙脊雪山的地质结构、地标布局与高空悬浮寒天之钉。

> **版权与合规声明**：本仓库内所有 `.blend` 模型、Python 脚本、白模渲染图与技术文档均为 **100% 原创程序化制作**。项目不包含任何解包游戏资产或第三方受版权保护的官方图片/地图素材（本地参考图已通过 `.gitignore` 排除）。

---

## 当前版本与开发路线

- **寒天之钉本体（已冻结）**：40,778 三角面高精度白模与 Cycles 材质版（`skyfrost_nail_detailed.blend` / `skyfrost_nail_final.blend`）。
- **阶段 1.5：主景岩体精修与局部地形验证（当前最新，待人工美术验收）**：
  - **8 种高质量主景岩体库** `dragonspine_hero_rock_library.blend`（每块约 3,600 三角面，重构实体体积积雪层，零黑缝/零尖刺）。
  - **局部峡谷断崖测试场景** `dragonspine_terrain_prototype.blend`（对照「覆雪之路」实景，含 1.75m 比例参照人偶、可通行雪道石阶与自然地形过渡）。
  - 全套 13 张 `1920×1080` 白模渲染图保存在 `renders/stage_1_5/`，详见 `STAGE_1_5_REPORT.md`。
- **第一阶段：16 种次级岩石资产库（保留复用）**：`dragonspine_rock_asset_library.blend`。
- **历史整山方案归档（V5 / V6）**：保留 `dragonspine_whitemodel_scene.blend`、`dragonspine_whitemodel_scene_v6.blend` 作为复盘参考。

---

## 目录结构

```text
SkyfrostNail/
├── README.md                              # 项目说明（本文件）
├── STATUS.md                              # 开发进度、现存问题与下一步计划
├── reference_comparison.md                # 第一阶段 16 种岩石原作参考对比与完整几何质检报告
├── V6_REBUILD_REPORT.md                   # V6 整山重构与验收复盘报告
├── references/
│   └── v6/
│       └── REFERENCE_INDEX.md             # 原创空间坐标表、山峰高度表与山脊走向分析
├── build_rock_asset_library.py            # [当前主线] 16 种独立岩石资产库生成脚本（裸岩 + 积雪）
├── render_rock_library.py                 # [当前主线] 岩石库 16 展板与三视角自动验收渲染脚本
├── build_skyfrost_detailed.py             # [已冻结] 寒天之钉 40.7k 面高精度建模脚本
├── apply_skyfrost_detailed_materials.py   # [已冻结] 寒天之钉 Cycles 材质与打光脚本
├── build_dragonspine_whitemodel_v6.py     # [归档] V6 整山与地标构建脚本
├── render_v6_audit.py                     # [归档] V6 七机位与 V5/V6 对比渲染脚本
├── build_dragonspine_whitemodel_v5.py     # [归档] V5 整山构建脚本
├── dragonspine_rock_asset_library.blend   # [Git LFS] 16 种独立岩石资产库工程
├── skyfrost_nail_detailed.blend           # [Git LFS] 寒天之钉高精度白模工程（已冻结）
├── skyfrost_nail_final.blend              # [Git LFS] 寒天之钉成品材质渲染工程（已冻结）
├── dragonspine_whitemodel_scene_v6.blend  # [Git LFS] V6 整山归档工程
├── dragonspine_whitemodel_scene.blend     # [Git LFS] V5 整山归档工程
├── final_hd_full.png / final_hd_closeup.png # 寒天之钉成品高清渲染图
└── renders/
    ├── rock_library/                      # 16 种岩石统一展示图（裸岩/积雪）+ 16 张三视角白模图 + QA JSON
    └── v6/                                # V6 七机位白模图与 V5 vs V6 对比拼图
```

---

## 运行环境与使用方式

### 环境要求
- **Blender 5.2 LTS**（或兼容的 5.x 版本）
- **Git LFS**（用于拉取 `.blend` 二进制工程文件）

### 克隆仓库
```bash
git lfs install
git clone https://github.com/niuniu6780956/SkyfrostNail.git
cd SkyfrostNail
```

### 重新生成与渲染（以当前第一阶段岩石资产库为例）
```powershell
# 1. 生成 16 种独立岩石资产库并执行自动几何质检
blender --background --python build_rock_asset_library.py

# 2. 渲染 16 岩石统一展示图（裸岩/积雪）与全部 16 张三视角白模验收图
blender --background --python render_rock_library.py

# 3. 单独重新生成已冻结的寒天之钉本体与材质
blender --background --python build_skyfrost_detailed.py
blender --background --python apply_skyfrost_detailed_materials.py
```

> **渲染与视图说明**：本项目所有自动化渲染均采用 **Cycles CPU + 降噪（Denoise）** 保证跨显卡稳定性；保存的 `.blend` 工程默认使用 **实体着色（Solid + Studio + Cavity）** 模式以便在任意配置下流畅旋转预览。
