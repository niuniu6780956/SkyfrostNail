# SkyfrostNail · Stage 3A.2B.1C-R2 西岸补修

**R2a 为本次独立补修文件的后缀。只处理西岸，未冻结或进入其他分区。**

[同机位滑动复核](renders/stage_3a2b1cr2a/review.html)　[全部原图索引](renders/stage_3a2b1cr2a/native_index.jpg)　[验收顺序](renders/stage_3a2b1cr2a/index.json)　[工程文件](dragonspine_canyon_expansion_v3a2b1cr2a.blend)　[资产清单](renders/stage_3a2b1cr2a/inventory.json)

基线为 `stage-3a2b1c-r2-final-west-fusion` 的 `6b9dda7ae773a256ab6a3e56e756367c2cbf99e9`。接管和续作时核对了本地、远端及工程摘要。沿用该分支，保留 R2 文件和渲染目录。R2a 工程提交为 `a7bcb50d2e9f79e752a42b8aa047e13d23ab19f7`，工程 SHA-256 为 `4b417fad76d888ecb27955e5ddbd400bbad08a64b6c7209d920ff80cbef3674d`。包含全部图像和报告的末端提交记录在交付包 delivery.json 中。

## 修改与回退记录

1. **断层与大块轮廓。** 03、04 号回射定位到原先共用一个低模网格的 MidEscarpProw 与 NorthTransCliff。分别在副本上修改倾向和断口，保留上部台地积雪的承托区。首轮在长边细分后产生了 06 号左上尖锐暗线，未采用。最终仅调整四段已有岩层的局部截面，并在北段折返处和岩冠下方做两段斜向连接。Crown 有 196 面，与主岩壁 05 接触 194 对、南侧岩床接触 47 对。Bend 有 156 面，与 Strike_North 接触 134 对、南侧岩床接触 64 对。两段分别接入五件已有岩体。
2. **山脚。** 局部重塑 Wash_North 冲沟和六件现有落石。中途发现 Z02C_Flake_02_1 失去支撑，沿重力方向下移约 0.295 米，复测与 Wash_North 实接触 10 对。10 号中心 Chip_12 原来只有斜向薄棱入地，改为沿地形高差塑造底圈并收窄上缘，与路面接触由 15 对增至 21 对，顶点相对地面高度范围为 −0.240 至 +0.314 米。未改道路结构。见 [10 号接地测量](renders/stage_3a2b1cr2a/toe_contact.json) 和 [接触图](renders/stage_3a2b1cr2a/support.json)。
3. **积雪。** 13 件雪体只在第一步重连内部底面。上次出现过悬空间隙的 CentralBendDrift 全部保留。第二步针对 Z02C_SNOW_09、Z02C_SNOW_01 重新采样支承高度，收顺下缘和次外圈。首次统一处理 NorthLinkBench 未通过构建期检查，最终单独保留它的接触边，只改变内侧厚度曲线。未修改检测器、照明、相机或材质来处理接缝。

## 实测资源

三份文件在 Blender 中重开后统一统计。沿用历史审计字段，以下 [counts.json](renders/stage_3a2b1cr2a/counts.json) 的 R1 指旧 R2，LOD 指本轮纯减面，R2 指新 R2a。原审计中的 B1A 历史差额不计入本次优化。

| 工程 | 活跃件数 | 活跃逐对象 | 唯一网格 | 默认可见展开 | 全雪展开 | 含归档逐对象 | 字节 |
|---|---:|---:|---:|---:|---:|---:|---:|
| R2 | 397 | 1,274,980 | 525,432 | 1,266,532 | 1,274,980 | 1,617,756 | 11,344,652 |
| [纯减面](renders/stage_3a2b1cr2a/optimized.blend) | 397 | 1,272,388 | 522,840 | 1,263,940 | 1,272,388 | 1,615,164 | 11,157,729 |
| R2a | 399 | 1,273,068 | 525,134 | 1,264,620 | 1,273,068 | 1,615,844 | 11,127,263 |

雪底节省 2,592 面。断层连接、坡脚冲沟、碎岩分别投入 352、192、136 面，净减 1,912 面。距 127.5 万目标 1,932 面，距 150 万硬上限 226,932 面，约 15.13% 预留。含归档口径仍单独保留 342,776 面，默认与全雪相差的 8,448 面全计入预算。**120 万建议目标未完成**。沿用保护范围，仅活跃冻结网格 1,196,626 面与两块保留核心 26,904 面就达到 1,223,530 面。

## 复核

| 项目 | 结果 |
|---|---|
| [冻结资产](renders/stage_3a2b1cr2a/frozen_asset_integrity_audit.json) | 包含寒天之钉的 225 件冻结对象、8 个母网格、11 个文件全部一致，缺失依赖为 0。历史脚本覆盖 65 台相机，另核对全部 98 台继承相机，含 R2 新增的三台。 |
| [扩展快照](renders/stage_3a2b1cr2a/surface_checks.json) | 549 个继承对象的集合归属和可见标记保持一致。相机参数、矩阵、灯光和色彩设置核对一致。仅 1 件非冻结碎片的变换发生变化。详见 [前后清单](renders/stage_3a2b1cr2a/compare.json)。 |
| [积雪](renders/stage_3a2b1cr2a/snow_physics_audit.json) | 纯减面和修正版均 25/25 PASS。修正版未测到悬空间隙，14 件专项雪缘尖角计数均为 0。检测器 SHA-256 为 `0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd`。 |
| [道路](renders/stage_3a2b1cr2a/road_clearance_audit.json) | 41 站全部通过，最小 8.89 米。独立计算的 Z02C 顶点至西路缘最小横向距离约 8.09 米，和 R2 相同，两者范围不同。 |
| [地质连接](renders/stage_3a2b1cr2a/geology_connection_audit.json) | 悬空 0，未落地崩塌块 0，149 件 Z02C 非雪网格均可由真实三角面接触追溯至已有几何。南北核心直接接触 2,137 对，[区域过渡](renders/stage_3a2b1cr2a/region_transition_audit.json) 通过。 |
| [拓扑](renders/stage_3a2b1cr2a/all_meshes.json) | 149 个活跃网格数据块全扫。仅保留 R1_CONN_01、03 的 100、62 对历史自交和道路网格 644 条开放边。新增及修改件未引入这些异常。[复核汇总](renders/stage_3a2b1cr2a/recheck.json) |

### 减面与造型分别比较

[七机位减面回归](renders/stage_3a2b1cr2a/lod_regression.json) 将上版原生 PNG 与纯减面工程实拍逐张比较。上表面及侧壁共 5,918 个三角面在该步保持相同的三个顶点坐标。01、03、13 的谷道、岩壁外沿及人物相对位置保持。08、11、12、rim 未见雪缘轮廓因底面简化发生明显改变。七帧非重叠 8×8 亮度块 SSIM 最低 0.99999，RGB 平均绝对差最高 0.0007。下列造型复核另用最终工程与 R2 相比，沿用相同采样、镜头和光照。

| 历史机位 | 观察与剩余问题 |
|---|---|
| [03](renders/stage_3a2b1cr2a/compare_03.jpg)、[04](renders/stage_3a2b1cr2a/compare_04.jpg)、fusion | 侧面大直壁被斜向断口分开，下部折向岩根。04 左上仍露出较直的一小段台缘，03 右上冻结岩块的方形边界依旧清楚。 |
| [06](renders/stage_3a2b1cr2a/compare_06.jpg)、07 | 06 左侧增加斜向岩层，右侧接缝没有重新开口。历史小框内暗像素 0 → 0。07 既有断层和台地相对关系基本保持。 |
| [08](renders/stage_3a2b1cr2a/compare_08.jpg) | 历史框 x=[725,1620)、y=[330,775) 内 RGB 均值小于 48 的像素从 869 增至 892，增加 23。B1C-R 为 12,023。对右槽区域做 80×45 网格内 336 条射线复测，首个命中对象和四位小数深度均相同。左上因新增岩根出现短阴影，右侧原连续斜槽没有恢复。射线抽样无法覆盖所有像素。 |
| [09](renders/stage_3a2b1cr2a/compare_09.jpg)、[10](renders/stage_3a2b1cr2a/compare_10.jpg)、13 | 10 中央岩片贴合坡脚，长黑影缩短。09 的小裸岩点保留。13 人物前方路面仍较平，受冻结区域限制。 |
| [11](renders/stage_3a2b1cr2a/compare_11.jpg)、[12](renders/stage_3a2b1cr2a/compare_12.jpg) | 11 雪带下边原尖缺口变浅，12 仍向右覆盖平台，右端转折偏硬。物理通过不能保证所有接触边视觉自然。 |
| [rim](renders/stage_3a2b1cr2a/compare_rim.jpg)、[toe](renders/stage_3a2b1cr2a/compare_toe.jpg) | rim 平台外侧轮廓有变化，雪体仍沿凹陷延伸，近侧雪缘有细暗线，台地外侧仍显平直。toe 碎岩沿沟底接入旧坡，较远的岩脚面仍较光滑。 |
| [侧面](renders/stage_3a2b1cr2a/compare_side.jpg)、[斜上](renders/stage_3a2b1cr2a/compare_high.jpg)、[道路视高](renders/stage_3a2b1cr2a/compare_eye.jpg) | 侧面凹口保留，斜上方接合位置可辨。道路中心 Y=188 米、距地 1.65 米的临时相机与上版位置一致，正中击中 Shear08。未把临时相机写回工程。 |
| 01、02、05、14、15、current | 全景和俯视保留谷道收束，14 号入口轮廓接近上版。15 左侧近壁断层走向有变化，顶部远峰保持。current 北侧直壁下方出现斜向错台。 |

### 原作地貌参照

使用项目现有 Entombed_City_-_Outskirts、Entombed_City_Ancient_Palace、Dragonspine_Preview 参考。雪葬之都郊外的道路先向远处打开，再由两侧高差收束，当前 02、14 的夹壁更集中，13 中人物脚下的过渡坡偏平。参考中的高处雪盖顺台地延展、陡侧壁露岩，当前 rim 的贴合程度优于分散的侧壁小雪台，西岸裸岩占比仍显高。原作远脊方向围绕主峰收束，当前 15 有层叠遮挡，远峰剪影仍散。未改冻结地形、寒天之钉或道路，未用雾效、景深、植被和建筑改变验收画面。参考视点不同，不能据图推断绝对高度、宽度或覆盖百分比。

本地交付包中 LocalOnly_reference.jpg 为原作郊外与 02 的异机位地貌对照，LocalOnly_index.jpg 含第 22 项原作对照。沿用 R2 的本地参考图管理方式，含原作图片的两张板不上传 Git。仓库索引保留全部 Blender 证据。

## 影像、耗时与复现

Blender 5.2.5 LTS，Cycles CPU，1920×1080，沿用 AgX、曝光 −0.05 和 OIDN。06–12、rim、side 采用 12 spp，eye 为 8 spp，其余 6 spp。01 为带雪白模，02 临时使用历史分区色预览，current 保留历史转场的三块默认隐藏旧雪。全雪预算仍计入三块旧雪。帧间比较使用同一采样数，并检查图片尺寸、工程和单帧摘要。

| 批次 | 张数 | 逐帧时间合计 | Blender 进程峰值 RSS |
|---|---:|---:|---:|
| R2 历史验收含 eye | 22 | 1,824.9 秒 | 2,189.2 MB |
| R2a 纯减面 | 7 | 553.4 秒 | 2,169.9 MB |
| R2a 主批次 | 21 | 1,671.1 秒 | 2,162.2 MB |
| R2a 临时道路相机 | 1 | 76.6 秒 | 2,189.8 MB |

R2a 正式验收共 1,747.7 秒。渲染占用与审计进程峰值 675.1 MB 分列。运行负载不同，不能把耗时差额全部归因于减面。[主批次与减面数据](renders/stage_3a2b1cr2a/regression.json) 和 [eye 数据](renders/stage_3a2b1cr2a/eye.json) 保留逐帧耗时、采样和哈希。22 组并排图、7 组减面对照和 12 张无损原像素局部裁切由实际 Cycles 帧排版。交互页的 92 个图像路径已逐一验证。

在独立副本中运行。原审计要求 SKY_ARCHIVE 指向含 11 份历史保护文件的工程库，默认 D:/Projects/SkyfrostNail。原作对照从该库 refs 读取。压缩包含 R2 基线和对照帧，未重复收录更早的全套保护文件。

1. 以 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -t 6 -P west_cr2a.py --` 为前缀，依次运行 `optimize`、`verify lod`、`lod`、`build`、`inspect`、`verify`、`contact`。脚本复用原 R2 验证和渲染入口，历史 JSON 的 stage 仍为 3A.2B.1C-R2，请按 blend_file 和 blend_sha256 核对版本。
2. 用 Blender 后台执行 `surface_cr2a.py`，再用独立 Python 运行 `recheck_cr2a.py`。前一脚本按实际相机投影视框重新测量，检查 9 个机位。后一脚本校验归档、阈值、冻结和拓扑等结果。使用第一步前缀运行 `final` 和 `eye`。
3. 安装 Pillow 和 NumPy 的 Python 环境运行 `plates_cr2a.py`。减面回归可在完成 inspect 后用 `--lod` 单独生成。重建文件的哈希可能发生变化，应在单独输出目录重跑对应审计和渲染。
4. 工程和纯减面版均通过 Git LFS 独立存储回读。[核验文件](renders/stage_3a2b1cr2a/lfs.json) 记录两个 SHA-256 与长度。使用 `package_cr2a.py` 对照指针、独立回读文件、分支和提交，再校验压缩包 CRC 及每一项的 SHA-256。

## 人工复核结论待定

- **已完成**　西岸局部断层、坡脚岩块与雪缘补修，七机位底面简化复核、完整物理与冻结检查、独立版本及渲染交付。
- **部分完成**　部分台缘和远处岩体仍有直边，rim 近缘可见细暗线，冻结道路一带坡度变化少。建议人工优先按 10、11、04、06、08、rim 的顺序检查。
- **未完成**　120 万建议目标、人工 90 分以上与西岸冻结。历史冻结自交按要求原样记录。未进入下一分区。

内部保守评分为地貌 19/25、地质 18/20、连续性 14/15、积雪 13/15、资源 15/15、保护及交付 10/10，合计 **89/100**。地质得分提高主要基于 04 的层理变化和 10 的接地效果。台缘、雪带连贯度和远景差距仍需人工判定。到此停止改动。
