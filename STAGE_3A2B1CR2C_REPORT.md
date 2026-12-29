# SkyfrostNail · Stage 3A.2B.1C-R2c 西岸局部复核

**提交人工验收。西岸未冻结，未扩建其他分区。** [同机位滑动对照](renders/stage_3a2b1cr2c/review.html)　[本轮原图索引](renders/stage_3a2b1cr2c/native_index.jpg)　[验收顺序](renders/stage_3a2b1cr2c/index.json)　[工程](dragonspine_canyon_expansion_v3a2b1cr2c.blend)

沿用分支 `stage-3a2b1c-r2-final-west-fusion`。接管时原工作区干净，远端与本地均指向 `ad298f8d44cf646600d5cc40bacb611ffb010ed2`。原工作盘空间不足，另建 D 盘独立工作副本。以 R2b 文件实测 SHA-256 为基线，保留原工程、相机、历史文件和渲染目录。本次工程和审计提交为 `e06314aa23ab26a47de7d2bdf9f046fd248967af`。包含证据和本报告的末端提交由交付包 delivery.json 记录。

## 先看三个局部

- [04 台壁](renders/stage_3a2b1cr2c/crop_04.png)　北段 NorthTransCliff 与中段 MidEscarpProw 原有长三角形贯穿台缘到岩根。沿两件外露岩壁各选六条边，局部分段并按不同倾向收放截面，每件增加 18 个顶点、36 面。北段八处台顶采样点的世界坐标和 04 号投影保持一致。首轮试渲出现尖刺，已撤掉短边细分与过强凹凸。最后北段大面被一条转折断面分开，左端仍有短尖棱，中段变化较轻。请同时看 [rim](renders/stage_3a2b1cr2c/compare_rim.jpg) 下半部。
- [rim 雪缘](renders/stage_3a2b1cr2c/crop_rim.png)　原相机在 x=1194、y=724–726 附近命中 NorthLinkBench 雪体窄侧面，随后落入岩台。收低外圈四点 1.4–6.1 厘米，内圈两点降低 1.9 和 2.4 厘米。外圈平面位置不动，原雪体拓扑不变。固定框 [1160,1580) × [590,780) 内，RGB 均值比正上、下各 5 像素都暗超过 10 级的像素由 23 降到 0，涉及列从 15 降至 0。该数字只评价近侧转角，不能外推到整幅雪缘。
- [08 岩根](renders/stage_3a2b1cr2c/crop_08.png) 与 [斜上方](renders/stage_3a2b1cr2c/crop_high.png)　调整 Shear08 的八个原顶点，向岩床收回下端，并将中部断面错开。斜上方指向雪面的尖角缩短。与 Bed_03、Splay_04 分别有 68、52 对三角面相交。右侧下端仍有短阴影，右上历史岩床遮蔽保留。原相机历史框 [725,1620) × [330,775) 内 RGB 均值小于 48 的像素从 163 减到 157，含岩根的 [1300,1550) × [445,825) 框从 523 减到 480。改善幅度有限。该局部每 2 像素采样，共 23,750 条射线，横、纵邻点深度差超过 25 厘米的对数前后都是 0。历史 336 条稀疏采样有 113 条首命中或深度发生变化。侧视及 1.65 米道路视高复核未见原有长槽重新开口。

[逐件改动](renders/stage_3a2b1cr2c/edit.json)　[射线与投影](renders/stage_3a2b1cr2c/surface_checks.json)　[局部同框测量](renders/stage_3a2b1cr2c/focus.json)　[道路机位](renders/stage_3a2b1cr2c/eye.json)

## 性能与保护范围

三个文件分别在 Blender 中重开计数。[统计原文](renders/stage_3a2b1cr2c/counts.json) 的 R1、LOD、R2 分别对应以下三行。

| 文件 | 活跃逐对象 | 唯一网格 | 默认可见展开 | 全雪展开 | 含归档逐对象 | 文件字节 |
|---|---:|---:|---:|---:|---:|---:|
| R2b | 1,273,068 | 525,134 | 1,264,620 | 1,273,068 | 1,615,844 | 11,127,260 |
| [仅简化内部](renders/stage_3a2b1cr2c/optimized.blend) | 1,272,908 | 524,974 | 1,264,460 | 1,272,908 | 1,615,684 | 11,147,062 |
| R2c | 1,272,980 | 525,046 | 1,264,532 | 1,272,980 | 1,615,756 | 11,149,084 |

三个版本均为 399 件活跃对象。纯减面从北段和中段分别去除 44、36 个完全埋入岩床的内部顶点。以最长邻边为半径，包围局部三角面的球到封闭岩床表面最小余量分别约 1.64 和 0.35 米，并检查三个方向射线的出射面。初稿批量溶解出现非流形边和自交，已弃用，最终逐个试算，只采用拓扑干净的结果。省下 160 面，外露造型投入 72 面，净减 88 面，文件压缩后增加 21,824 字节。距 150 万硬预算还有 227,020 面，约 15.13%。[内部筛选记录](renders/stage_3a2b1cr2c/reduction.json)　[资产清单](renders/stage_3a2b1cr2c/inventory.json)

- [冻结检查](renders/stage_3a2b1cr2c/frozen_asset_integrity_audit.json)　寒天之钉及 225 个冻结对象、8 个岩石母网格和 11 份保护文件保持不变。551 个继承对象无变换、集合或可见性变更，98 台相机及灯光、色彩管理参数一致。仅四个网格有几何变更。
- [积雪审计](renders/stage_3a2b1cr2c/snow_physics_audit.json)　25/25 通过。新副本首次检出时 Git 自动转换 CRLF，引起检测脚本文件字节哈希不符。已从原工作区恢复 LF 原件，与 HEAD 的原始 blob 和历史 SHA-256 一致后重新审计两份工程，未调整任何阈值。最终 NorthLinkBench 最大悬空间隙 0 米，锯齿角计数 0。
- [道路](renders/stage_3a2b1cr2c/road_clearance_audit.json)　41/41，最小西侧净空 8.89 米。[地质连接](renders/stage_3a2b1cr2c/geology_connection_audit.json)与[支撑图](renders/stage_3a2b1cr2c/support.json)均无悬空岩体。[拓扑全扫](renders/stage_3a2b1cr2c/all_meshes.json)覆盖 149 个活跃网格数据块。冻结连接件 100、62 对历史自交及道路 644 条开放边原样保留，没有新增上述异常。[二次检查](renders/stage_3a2b1cr2c/recheck.json)
- [LFS 独立回读](renders/stage_3a2b1cr2c/lfs.json)　正式版与中间版的文件长度和 SHA-256 均匹配。正式版 SHA-256 为 `03534e19ba031963c7659f12b23a3ee6bbd6322d24d3a976b1898f066fca8ca7`。

## 渲染回归

Blender 5.2.5 LTS，Cycles CPU，1920×1080，沿用 AgX、曝光 −0.05 和 OIDN。与 R2b 一一匹配采样，06–12、side、rim 为 12 spp，eye 8 spp，其余 6 spp。重新生成 22 张正式图、7 张纯减面回归图、29 组对照和 13 张原像素局部裁切。滑动页已检查 93 条动态图片路径。

| 批次 | 帧数 | 渲染秒数合计 | 进程峰值 RSS（MB） |
|---|---:|---:|---:|
| R2b 正式含 eye | 22 | 1,311.9 | 2,190.1 |
| R2c 纯减面 | 7 | 495.1 | 1,981.9 |
| R2c 正式主批次 | 21 | 1,175.4 | 2,188.7 |
| R2c 道路视高 | 1 | 53.1 | 2,189.1 |

[纯减面回归](renders/stage_3a2b1cr2c/lod_regression.json)中 11、12、13 逐像素相同。01、03、08、rim 分别有 162、146、50、144 个像素不同，最大单通道差 2/255。平均误差四舍五入显示为 0，精确值见 focus.json。未见轮廓丢失。正式 22 帧合计 1,228.5 秒，运行负载不同，不据此宣称渲染提速。

[正式回归](renders/stage_3a2b1cr2c/regression.json)中 01、02、05、14 保持峡谷和入口收束，02 沿用临时材质分区。03、15、fusion、current 仍可见部分宽大岩壁，current 沿用三件旧雪的默认隐藏状态，预算仍全部计入。06 历史框暗像素 0 → 0，07 未见新增开口。09、10、13、toe 保留坡脚与道路关系。11、12 的雪台轮廓基本保持。eye 未写入工程，中心仍命中 Shear08。

与项目雪葬之都郊外参考相比，当前 02 夹壁更集中，13 冻结道路较平，15 远脊较散。局部结构调整未解决全景裸岩比例与远峰方向差异。参考与当前机位不同，仅作地貌定性对照。LocalOnly_reference.jpg 和含原作的 LocalOnly_index.jpg 仅随本地包交付。未引入游戏解包模型。

## 复现与结论

1. 在独立副本中保留 R2b 与审计基线，用 LF 原始检测文件。SKY_ARCHIVE 指向含 11 份保护文件及 refs 的历史库，默认 D:/Projects/SkyfrostNail。压缩包包含本次脚本、基线和渲染，未复制整套历史库。
2. 以 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -t 6 -P west_cr2c.py --` 为命令前缀，依次执行 optimize、verify lod、lod、build、inspect、verify、contact。用相同 Blender 环境单独执行 `-P surface_cr2c.py`，Python 执行 recheck_cr2c.py，随后用前述命令前缀运行 final 和 eye。新输出应使用干净目录，避免重复 timing.jsonl。历史审计入口保留阶段 R2 字段，具体版本以 blend_file 和 blend_sha256 为准。
3. 在装有 NumPy 和 Pillow 的 Python 环境中执行 focus_cr2c.py 和 plates_cr2c.py。推送后用 `git -c lfs.storage=lfs-verify-r2c lfs fetch --include=dragonspine_canyon_expansion_v3a2b1cr2c.blend,renders/stage_3a2b1cr2c/optimized.blend origin HEAD` 独立下载，再执行 `python package_cr2c.py --lfs`。在干净、已同步且有本地参考板的副本运行 `python package_cr2c.py` 核验并打包。

**已完成**　台壁局部断面、转角雪缘、岩根修整，内部几何优化、全套审计和实拍回归。

**部分完成**　04 的短尖棱、中段宽平面和 08 下端短阴影仍需人工判断。建议顺序为 04、rim、high、08、side、eye。

**未完成**　120 万建议目标未达到。既有活跃冻结网格与保留核心已占 1,223,530 面。尚未获得人工评分，西岸未冻结，也未启动下一分区。

内部维持 **90/100**。地貌 19/25、地质 18/20、连续性 14/15、积雪 14/15、性能 15/15、保护及交付 10/10。局部指标改善尚不足以提高整区评分，最终由人工验收。
