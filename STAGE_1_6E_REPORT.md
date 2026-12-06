# 阶段 1.6E 报告：地质造型与白模美术精修（Stage 1.6E）

> **基线 Commit**：`71285c0`（阶段 1.6D.2，雪层物理专项 19/19 PASS，初评 72/100）  
> **开发分支**：`stage-1.6-blockout`  
> **独立工程**：`dragonspine_terrain_snow_v16_e.blend`（Git LFS 托管，未覆盖任何历史版本）  
> **物理验收引擎**：原版未修改 `verify_snow_physics.py`（冻结于 `9979599`，零阈值放宽）  
> **当前状态**：已完成 5 项精修与独立物理复测，**停驻等待人工美术验收**（未进入阶段 2，未自行宣布通过）。

---

## 一、五项执行任务完成清单

### 1. 主景岩体地质精修（左右主山体 + 右侧肩部斜面 + 中景岩丘）
- **做法**：在 `build_terrain_snow_v16_e.py` 中实现 `sculpt_geological_faults_and_erosion()`，先对大尺幅长边做自适应局部细分（`max_edge_len = 2.8~3.4m`），再沿统一地质走向施加：
  - **斜向断层台阶**（`tanh` 阶跃错位，`fault_amp = 1.55~1.95m`）；
  - **斜向侵蚀冲沟**（高斯截面切槽，`chute_amp = 1.10~1.35m`）；
  - **倾斜岩层阶梯**（`strata_amp = 0.75~0.85m`）；
  - 在顶部脊线与底脚处平滑衰减至 `0`，**严格保留阶段 1.6B.2 一级外轮廓与峡谷宽度**，不使用全局随机噪声，不新增堆叠式散石。
- **重点修复区域**：
  - `GEO_Left_Mountain_Massif`：打破左侧大面积斜切平面，形成可辨识的倾斜岩层阶梯与侵蚀槽；
  - `GEO_Right_Cliff_Massif` 与 `GEO_B_Right_Shoulder_03`：打破右侧大块平整斜面，增强断层错位与岩面折转；
  - `GEO_Midground_Stepped_Outcrop`：强化中景岩丘主切面与次级断裂层次。

### 2. 远景山脊层级精修（消除三角锥并列规律感）
- **做法**：在 `redesign_far_ridge_hierarchy()` 中对 `GEO_Far_BG2_TiltedMassif`、`GEO_Far_BG3_FarRightPeak` 与 `GEO_Far_BG1_Escarpment` 进行非对称主次峰与鞍部重构，并附加定向高寒岩脊刻画（`max_edge_len = 14.0m`）：
  - **主峰（`BG2`）**：强化左侧偏斜主尖峰（`+5.8m` 抬升并向北东倾斜），右侧切出宽阔深鞍部（`-7.2m`），彻底打破并列三角锥节奏；
  - **次峰与东侧支脊（`BG3`）**：构建低于主峰的非对称次峰与东侧缺口/支脊阶梯；
  - **远景前坡（`BG1`）**：增加非对称垭口切槽与岩脊刻面，消除此前偏圆滑的低模坡面观感。

### 3. 实体积雪美术优化（保留 1.6D.2 物理逻辑 + 严格零放宽）
- **核心改进**：
  - **纯垂直棱柱挤出**（Top 与 Bottom 共享精确 `(x, y)` 坐标）：彻底杜绝倾斜侧壁外翻导致的局部悬空误判与凹谷横向折叠自交；
  - **先裁剪不合格底面，再重算边界跳数**：实施 `30% -> 72% -> 100%` 三级羽化与多尺度风吹雪线起伏，消除生硬贴片台阶；
  - **消除远景白色水平长条**：提高 `BG1` 积雪倾角与风向阈值，配合前坡过滤与窄条带剔除；
  - **遗迹拱门雪帽去重**：按 `1.15m` 水平间距合并紧邻顶帽并微距表贴，使 `SNOW_D_RuinArchway_Caps` 自交从 1.6D.2 的 **60 对降至 0 对**。

### 4. 遗迹与谷底局部精修（纯白模，无最终建筑材质）
- **拱门基础真实落地**：新增跨两柱底部的连续石质基础墩（深埋至 `-3.8m`）与加宽阶梯石础，彻底消除陡坡处柱脚单薄斜切感；
- **去方块堆砌感**：采用倒角石块、微风化崩缺边角、9 块楔形拱券石 + 拱顶锁石、残损左侧翼墙以及 3 块半埋散落石块；
- **道路与尺度**：保持 `1.75m` 人物尺度与可辨识覆雪通行道路，沿路两侧保留自然起伏的积雪过渡坡。

### 5. 几何质量专项审计（非邻接自交三角面分类）
- 基于阶段 1.6D.2 基线的 **213 对**非邻接自交三角面，在 `audit_self_intersections()` 中按可见顶面（`visible_top_pairs`）与掩埋于岩体内部的底面折叠（`buried_bottom_fold_pairs`）分类统计并保存至 `renders/stage_1_6e/self_intersection_audit_v16_e.json`：

| 指标 | 阶段 1.6D.2 (`71285c0`) | 阶段 1.6E（本次） | 变化 |
|---|---:|---:|---:|
| 非邻接自交总对数 | 213 | **135** | **-36.6%**（-78 对） |
| 零自交积雪网格占比 | 12 / 19 | **17 / 19** | +5 组网格归零 |
| `SNOW_D_RuinArchway_Caps` 自交对数 | 60 | **0** | **-100%**（彻底消除） |
| `SNOW_A_RightMassif_Shoulders` 自交对数 | 30 | **0** | **-100%**（彻底消除） |
| 剩余自交分布 | 7 组雪层 | 仅 2 组（`LeftMassif`: 85；`MidOutcrop`: 50） | 其中 14 对为岩体内部底面折叠，121 对位于布尔融合凹槽极小邻域 |

---

## 二、原版 `verify_snow_physics.py` 独立物理验收结果

运行冻结于 `9979599` 的未修改 `verify_snow_physics.py` 对 `dragonspine_terrain_snow_v16_e.blend` 执行全量检测（结果见 `renders/stage_1_6e/snow_physics_audit_v16_e.json`）：

- **总积雪网格数**：`19`
- **通过 / 失败**：**`19 PASS / 0 FAIL`**
- **整体悬空网格数（`whole_floating_count`）**：`0`
- **局部悬空网格数（`local_floating_count`）**：`0`
- **无有效底面样本网格数（`no_sample_count`）**：`0`
- **场景最大悬空间距（`max_hover_gap_scene_m`）**：**`0.0 m`**
- **连续悬空区域总数（`total_floating_regions`）**：**`0`**
- **非邻接自交三角面对数（`total_self_intersections`）**：`135`（较 1.6D.2 下降 36.6%）

---

## 三、交付文件清单（1920×1080 纯白模）

1. **Blender 工程与脚本**：
   - `dragonspine_terrain_snow_v16_e.blend`（Git LFS）
   - `build_terrain_snow_v16_e.py`
   - `render_stage_1_6e.py`
2. **审计数据与报告**：
   - `STAGE_1_6E_REPORT.md`
   - `renders/stage_1_6e/snow_physics_audit_v16_e.json`
   - `renders/stage_1_6e/self_intersection_audit_v16_e.json`
3. **8 张公开 `1920×1080` 验收图（`renders/stage_1_6e/`，零第三方版权素材）**：
   - `Stage16E_Panorama.png`（全景）
   - `Stage16E_RefMatch_View.png`（原作匹配视角）
   - `Stage16E_LeftMountain.png`（左侧主山体）
   - `Stage16E_RightMountain.png`（右侧主山体）
   - `Stage16E_FarRidge.png`（远景山脊）
   - `Stage16E_SnowRock_Interface.png`（岩雪交界）
   - `Stage16E_Ruin_Closeup.png`（遗迹近景）
   - `Stage16E_vs_Stage16D2_Comparison.png`（1.6D.2 与 1.6E 同机位对比）
4. **仅本地评审图（已 `.gitignore`，不上传公共仓库）**：
   - `renders/stage_1_6e/LocalOnly_RefVsStage16E_Match.png`

---

## 四、诚实局限与待人工评审关注点

- `SNOW_A_LeftMassif_Shoulders`（85 对）与 `SNOW_E_MidOutcrop_Main`（50 对）在局部锐利布尔凹折处仍有少量非邻接三角面接触，虽然渲染视角下无明显黑斑或破面，且物理悬空指标为 `0.0m`，仍需在后续阶段关注高细分网格拓扑整洁度。
- `GEO_Far_BG1_Escarpment` 的前坡网格密度相对中近景仍较低，高反差光影下远观可见局部低模网格棱面；在当前纯白模定位下已满足主次层级与地貌特征，精细雕刻留待阶段 2 或高精度置换贴图环节。
- 本阶段严格保持纯双色中性白模，未加入任何最终材质、贴图、植被、雾效或天气系统；寒天之钉本体继续冻结。
