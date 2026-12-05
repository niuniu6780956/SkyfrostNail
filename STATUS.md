# 项目开发状态（STATUS）

> **最后更新**：2026-12-05  
> **当前分支**：`main`

---

## 1. 当前开发阶段

- **当前阶段**：**龙脊雪山白模重置 — 阶段 1.5（8 种主景岩体精修、积雪体积重构与局部峡谷地形验证）**
- **当前状态**：阶段 1.5 全部建模、1920×1080 白模渲染、美术自检（含积雪尖刺修复）与报告均已完成并推送至 GitHub，**停驻于此等待下一轮人工美术验收通过后再启动完整龙脊雪山搭建**。

---

## 2. 已完成内容

- **核心主角资产（已冻结）**：
  - 寒天之钉高精度本体与材质版（`skyfrost_nail_detailed.blend` / `skyfrost_nail_final.blend`，40,778 三角面）。
- **第一阶段次级岩石库（保留复用）**：
  - 16 种次级模块化岩石（`dragonspine_rock_asset_library.blend`，裸岩 + 积雪版）。
- **阶段 1.5：8 种高质量主景岩体库（最新成果）**：
  - 工程：`dragonspine_hero_rock_library.blend`（脚本：`build_hero_rock_library.py`）。
  - 涵盖巨型多层断崖、倾斜断层岩壁、狭长刃状山脊、多层阶梯式岩壁、内凹悬挑岩壁、巨型不规则楔形山峰、峡谷侧壁、洞穴入口岩体共 8 大类，每块约 `3,590~3,600` 三角面、零退化面、正有向体积。
- **阶段 1.5：实体体积积雪算法重构**：
  - 积雪底部嵌入岩体 40%、向上隆起 60%，关闭 `use_even_offset` 消除锐角尖刺，消除黑色间隙与薄布感，保留 65%+ 清晰裸岩切面。
- **阶段 1.5：局部峡谷断崖测试场景**：
  - 工程：`dragonspine_terrain_prototype.blend`（脚本：`build_terrain_prototype.py`），以《原神》「覆雪之路」峡谷断崖为参考，验证 8 主景岩 + 次级岩 + 峡谷雪坡 + 可通行石阶道路 + 萨尔·芬德尼尔残拱 + 1.75m 比例人偶的整体地貌融合效果。

---

## 3. 当前存在的问题与待验收项

1. **阶段 1.5 美术验收**：8 种主景岩体切面节奏、重构后的厚积雪体积以及局部峡谷测试场景的整体观感等待人工终审。
2. **极少数布尔雕凿边缘非流形清理**：`DS_Hero_01/05/07` 在布尔掏空局部凹槽时产生极少量（3~16 条）边缘，不影响体积与渲染表现，后续正式并入整山前可做一次轻量清理。
3. **显卡视图注意事项**：Blender 5.2 本机切换 EEVEE 易闪退，所有工程均锁定 `SOLID + Cavity` 实体视图并以 `Cycles CPU + Denoise` 渲染。

---

## 4. 最新渲染结果（全部 `1920×1080`）

- **8 主景岩裸岩展示图**：[`renders/stage_1_5/Hero_8Rocks_Bare_1080p.png`](renders/stage_1_5/Hero_8Rocks_Bare_1080p.png)
- **8 主景岩积雪展示图**：[`renders/stage_1_5/Hero_8Rocks_Snow_1080p.png`](renders/stage_1_5/Hero_8Rocks_Snow_1080p.png)
- **8 主景岩独立三视角图**：`renders/stage_1_5/DS_Hero_01_MultiTierCliff_3View.png` ~ `DS_Hero_08_CavernPortalRock_3View.png`
- **局部峡谷全景图**：[`renders/stage_1_5/Prototype_Panorama_1080p.png`](renders/stage_1_5/Prototype_Panorama_1080p.png)
- **1.65m 第一人称视角图**：[`renders/stage_1_5/Prototype_FirstPerson_1080p.png`](renders/stage_1_5/Prototype_FirstPerson_1080p.png)
- **岩石与积雪近景图**：[`renders/stage_1_5/Prototype_Closeup_SnowRock_1080p.png`](renders/stage_1_5/Prototype_Closeup_SnowRock_1080p.png)

---

## 5. 下一步开发计划

1. **阶段 1.5 验收定稿**：根据人工反馈微调主景岩体、积雪或局部地形过渡细节。
2. **阶段 2 参考图驱动的完整龙脊雪山地形与岩体拼装**：以验收通过的主景岩体 + 次级岩石库为核心骨架，对照官方地图与四向远景重构完整龙脊雪山大地形。
3. **阶段 3 全区地标与杜林骸骨精修**：精准还原芬德尼尔之顶、真实中空星荧洞窟、眠龙谷杜林骸骨、雪葬之都、忍冬之树并归位已冻结的寒天之钉。
4. **阶段 4 风格化材质与高空云海最终渲染**。
