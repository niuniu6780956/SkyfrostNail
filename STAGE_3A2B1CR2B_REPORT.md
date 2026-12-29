# SkyfrostNail · Stage 3A.2B.1C-R2b 西岸台缘、雪缘与斜槽复核

**等待人工验收。西岸未冻结，未进入下一分区。** [打开同机位滑动复核](renders/stage_3a2b1cr2b/review.html)　[原图索引](renders/stage_3a2b1cr2b/native_index.jpg)　[工程](dragonspine_canyon_expansion_v3a2b1cr2b.blend)

沿用 `stage-3a2b1c-r2-final-west-fusion`。接管时工作树干净，本地和 GitHub 均指向 `fcf40dbc4a22d68e5ec3b7e0b07cb479954925e4`。以 R2a 独立工程为起点，SHA-256 已核对。新工程与审计提交 `85dad82c4dbec2654fd9f675b74a562ac234a79b`。包括全部证据的末端提交见交付包 delivery.json。R2a 的工程和渲染原样保留。

## 三处整改

### [04 上层台缘](renders/stage_3a2b1cr2b/crop_04.png)

从原相机反查，北段最高的尖角与 rim 的前承托面均在 NorthTransCliff。只调整该岩体的 51 个顶点和中段 MidEscarpProw 的 84 个顶点。北段南端退入岩床，中部留一处下切，朝背风侧回升。另一块的折点顺断层错开，避免两段同步起伏。北段顶点 228 和 176 的高度差由 0.014 米变为 2.030 米。04 号原图中前者从 y=151.31 移到 194.17，后者从 154.08 移到 158.25。它们是同一组控制点，不能当作全部可见轮廓的高差。原先的平直顶缘缩短，主壁正面仍有偏宽的平面。

### [rim 雪体接触](renders/stage_3a2b1cr2b/crop_rim.png)

原 NorthLinkBench 外圈局部高出岩台约 1.3 至 1.6 厘米，斜视能看见窄侧边。按每一组相同 XY 的雪面和底面顶点查询新旧岩台高度差，一起随岩面移动，近侧再收薄到与岩面相交，内部顺凹处调整厚度。初稿中间出现小暗点，第二轮局部调整内圈。保持外圈平面坐标、底部埋入关系和面连接。见[逐点记录](renders/stage_3a2b1cr2b/edit.json)，每行依次是顶点编号、修改前后相对支撑面的有符号米数。负值表示雪体边沿收进岩面。

在 1920×1080 的 [1160,1580) × [590,780) 范围内，若某像素 RGB 均值比正上、下 5 像素处均暗超过 10 级，就标为窄暗线候选。候选像素 995 → 23，涉及的列数 356 → 15。长暗边消退，转角仍有一小段阴影。这是附加图像诊断，不影响积雪检测器的判定。

### [08 岩槽和下端交界](renders/stage_3a2b1cr2b/crop_08.png)

右上角深阴影回射到历史北岸岩床，本轮保留。右侧中下段落在 Shear08、Splay_04 和 Bed_03 附近。仅重新布置 Shear08 的 13 个顶点，分段调整折面进深与倾角。第二轮向外推进过多时岩根出现短直缝，最终收回一部分位移。Shear08 与 Splay_04 实际三角面相交 52 对，与 Bed_03 相交 68 对。底端仍留有短阴影。

| 同机位检测 | R2a | R2b |
|---|---:|---:|
| 历史框 [725,1620) × [330,775)，RGB 均值小于 48 | 892 | 163 |
| 含下端的局部框 [1300,1550) × [445,825)，同一阈值 | 2,161 | 523 |
| 局部框最深首命中距离 | 21.1702 m | 20.9197 m |
| 纵向相邻射线深度差超过 0.25 米的对数 | 9 | 0 |
| 横向相邻射线同指标 | 0 | 0 |

局部框从左上角每 2 像素采样，共 23,750 条射线。历史稀疏网格中 336 条有 169 条命中对象或四位小数深度发生变化。不同框面积不同，各自只与旧版同框比较。深度跳变是补充诊断，不能据此排除每个像素的裂缝。[射线、相机、灯光与轮廓数据](renders/stage_3a2b1cr2b/surface_checks.json)　[成片测量](renders/stage_3a2b1cr2b/focus.json)

## 资产与工程检查

| 口径 | R2a | R2b |
|---|---:|---:|
| 活跃对象 | 399 | 399 |
| 活跃逐对象三角面 | 1,273,068 | 1,273,068 |
| 唯一网格三角面 | 525,134 | 525,134 |
| 默认可见展开 | 1,264,620 | 1,264,620 |
| 活跃全雪展开 | 1,273,068 | 1,273,068 |
| 含归档逐对象 | 1,615,844 | 1,615,844 |
| 文件字节数 | 11,127,263 | 11,127,260 |

150 万面预算余 226,932 面，预留 15.13%。本次未减面或加面。120 万建议目标仍未达到。既有活跃冻结网格与两块保留核心合计已达 1,223,530 面。[统计](renders/stage_3a2b1cr2b/counts.json) 中 R1 为 R2a，R2 为 R2b，LOD 为 R2a 时的纯减面项目。[资产清单](renders/stage_3a2b1cr2b/inventory.json)　[差异](renders/stage_3a2b1cr2b/compare.json)

- [冻结资产](renders/stage_3a2b1cr2b/frozen_asset_integrity_audit.json)　寒天之钉和 225 个冻结对象、8 个岩石母网格、11 份文件保持不变。另比对了 551 个继承对象的变换、集合与可见性，98 台现有相机、灯光、世界色和色彩管理相同。四件改动网格的面顶点编号逐面相同。
- [积雪物理](renders/stage_3a2b1cr2b/snow_physics_audit.json)　原检测脚本 SHA-256 不变，25/25 通过。NorthLinkBench 锯齿角计数为 0。
- [道路](renders/stage_3a2b1cr2b/road_clearance_audit.json)　41/41，最小西侧净空 8.89 米。[地质连接](renders/stage_3a2b1cr2b/geology_connection_audit.json)与[支撑检查](renders/stage_3a2b1cr2b/support.json)无悬空或无支撑岩块。
- [拓扑全扫](renders/stage_3a2b1cr2b/all_meshes.json)　149 个活跃网格数据块。沿用南北两处冻结连接件原有 100、62 对自交和道路 644 条开放边，没有新增上述异常。[独立复核](renders/stage_3a2b1cr2b/recheck.json)
- [Git LFS](renders/stage_3a2b1cr2b/lfs.json)　独立存储回读与指针和本地工程一致，SHA-256 为 `35172a3900529fdde2817dc0cd86c3442000927eddf20e3d646aa9f7e3edfa7f`。

## 多机位回归和原作对照

[22 项索引及补充角度](renders/stage_3a2b1cr2b/index.json)　[逐帧采样、耗时和图像差异](renders/stage_3a2b1cr2b/regression.json)　[道路视高记录](renders/stage_3a2b1cr2b/eye.json)

| 镜头 | 复核意见 |
|---|---|
| 01、02、05、14 | 原有峡谷收束和入口远峰关系保留。02 沿用临时分区材质，01 为全雪白模。 |
| 03、04、15、fusion、current | 局部高差在侧视最清楚，正视大面和远脊仍显简化。current 按历史机位保留三件旧雪的默认隐藏状态，预算仍计入三件。 |
| 06、07 | 接缝没有明显重新开口，06 历史小框暗像素 0 → 0。 |
| 08、side、high、eye | 侧面能看到收进雪面的折角，斜上方仍有短阴影和偏硬的三角形岩根。道路 Y=188 米、距地 1.65 米的临时相机与旧版重合，中心命中 Shear08，未存入工程。原连续斜槽未重新出现。 |
| 09、10、13、toe | 碎岩落点、人物与谷道相对位置保留，冻结路面依旧偏平。 |
| 11、12、rim | 前两处雪台轮廓基本保持，12 右侧仍有硬折角。rim 近侧大段暗线消退，背侧仍显切面。 |

项目已有雪葬之都郊外参考中，雪地向远处开阔，裸岩集中在高坡，远脊逐层减弱。02 的两侧高度和收束更集中，13 的脚下较平，15 的远峰轮廓仍较散。04 的高低错台和 rim 连片雪缘改善局部关系，未改变更大范围的裸岩占比。对照视点不同，不据此估算真实谷宽。LocalOnly_reference.jpg 和带原作的 LocalOnly_index.jpg 在本地交付包中，延续项目惯例不推送含原作的板图。没有导入解包模型。

本轮在 Blender 5.2.5 LTS 用 Cycles CPU 重新渲染 22 张 1920×1080 原图，生成 22 组同机位对照与 12 张原像素裁切。沿用 AgX、曝光 −0.05、OIDN 与原机位采样数。06–12、side 和 rim 为 12 spp，eye 为 8 spp，其余 6 spp。主批次 21 帧合计 1,247.6 秒，进程峰值 RSS 2,042.1 MB。eye 64.3 秒，峰值 2,190.1 MB。合计 1,311.9 秒。上轮合计 1,747.7 秒、峰值 2,189.8 MB，运行条件有差异，不能据此宣称加速。回归文件中的 LOD 项以及索引第 19、20 项明确沿用 R2a 的 7 帧减面证据，本轮没有单独减面步骤。

## 复现

1. 在仓库副本运行，保留 R2a 基线、纯减面文件和历史审计。环境变量 SKY_ARCHIVE 指向含 11 份保护文件及 refs 的历史工程库，默认 D:/Projects/SkyfrostNail。交付包未重复打包完整历史库。用新输出目录复跑，以免将旧 timing.jsonl 与新记录混合。
2. 使用 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -t 6 -P west_cr2b.py --` 加上各步骤名依次运行 build、inspect、verify、contact。初步检查可以在 build 后执行 preview rim 04 08。旧检测入口保留 3A.2B.1C-R2 阶段字段，使用 blend_file 与 blend_sha256 识别交付版本。
3. 用同一 Blender 前缀执行 `-P surface_cr2b.py`，用 Python 运行 `recheck_cr2b.py`。核验通过后执行 west_cr2b.py 的 final、eye 步骤。重建文件可能有不同哈希，影像与审计必须用同一份工程。
4. Python 安装 Pillow 和 NumPy 后执行 focus_cr2b.py 与 plates_cr2b.py。交互页依赖同级 R2a 目录。上传后用 `git -c lfs.storage=lfs-verify-r2b lfs fetch --include=dragonspine_canyon_expansion_v3a2b1cr2b.blend origin HEAD` 取得独立副本，运行 `python package_cr2b.py --lfs`。从同步且干净的工作树运行 `python package_cr2b.py`，逐项核验交付包 CRC 与文件摘要。

## 阶段结论

- **完成**　两处台缘重塑、北段雪缘贴合、08 号连接面修整，同预算审计与同机位成片复核。
- **部分完成**　04 大面仍偏平、rim 转角有短阴影、08 斜上方岩根仍有硬折角。建议先看 rim、04、08，再切换 side、high 和 eye。
- **未完成**　120 万建议目标、人工评分与西岸冻结。未进入后续分区。

内部自评 **90/100**。地貌 19/25，地质 18/20，连续性 14/15，积雪 14/15，性能 15/15，历史及交付 10/10。与上版相比加 1 分来自雪体接触连续性的改善。其余分项暂不提高，等待人工判断。
