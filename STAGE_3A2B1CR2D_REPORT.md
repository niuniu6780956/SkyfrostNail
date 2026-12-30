# SkyfrostNail · Stage 3A.2B.1C-R2d 西岸断面修整

**等待人工验收。西岸未冻结，未扩大地形。** [打开滑动对照](renders/stage_3a2b1cr2d/review.html)　[工程](dragonspine_canyon_expansion_v3a2b1cr2d.blend)　[全部原图](renders/stage_3a2b1cr2d/native_index.jpg)　[验收顺序](renders/stage_3a2b1cr2d/index.json)

沿用 D 盘已有工作副本和分支 `stage-3a2b1c-r2-final-west-fusion`。接管时工作树干净，本地与远端均为 `b5c85bb06a0ccbae9bbb872683f6efebc2ef8f4f`。新工程及审计提交 `2d3148684951c62de6462aeaf591a9739c06ab28`。最终提交见交付包 delivery.json。保留 R2c 及以前工程。

## 两件岩壁的局部修改

1. **[04 北段短棱](renders/stage_3a2b1cr2d/crop_04_north.png)**　从原相机回射定位到 NorthTransCliff 台顶下方的交界。移动 9 个已有顶点，调整局部棱线的平滑标记。顶点 654–655 对应的面间转角从 29.66° 收到 18.09°，654–658 从 29.40° 收到 23.87°。保留 651–659 的硬转折，尖端不再垂直向下突出。第一版在岩台下方形成三角暗面，04 和 rim 同时可见，已回调凹面进深。未调整台顶雪体或岩壁材质。
2. **[04 中段层理](renders/stage_3a2b1cr2d/crop_04_mid.png)**　重塑 MidEscarpProw 的 14 个顶点。上层向外挑出，中间向岩床回缩，下端沿原断层折回。659–666 的面间转角由约 30° 增至 59.16°。固定框 [344,486) × [551,726) 内 RGB 均值的第 10 至第 90 百分位之差从约 7.67 增至 15.00，斜切面更容易辨认。该亮度差仅描述本镜头的局部变化。岩面上部和右侧仍有大面积平缓过渡。
3. **[rim 雪缘](renders/stage_3a2b1cr2d/compare_rim.jpg)**　近侧岩壁随北段变化，雪体保持原样。框 [1160,1580) × [590,780) 内，RGB 均值比正上、下各 5 像素均暗超过 10 级的候选像素为 0 → 0。该指标只覆盖上轮修过的局部。右端小折角仍可辨。
4. **[08 岩槽](renders/stage_3a2b1cr2d/compare_08.jpg)**　保留 Shear08 与既有雪面。历史框 [725,1620) × [330,775) 内 RGB 均值小于 48 的像素为 157 → 157，含岩根的局部框 [1300,1550) × [445,825) 为 480 → 480。336 条稀疏回归射线的首命中物体和四位小数深度全部一致。局部每 2 像素一条射线，共 23,750 条，横纵相邻采样深度突变超过 25 厘米的对数仍为 0。自然凹口与短阴影保留。

[逐点调整和棱线记录](renders/stage_3a2b1cr2d/edit.json)　[投影、面角和射线测量](renders/stage_3a2b1cr2d/surface_checks.json)　[成片固定框统计](renders/stage_3a2b1cr2d/focus.json)　[资产差异](renders/stage_3a2b1cr2d/compare.json)

## 实测性能与保护范围

| 口径 | R2c | R2d |
|---|---:|---:|
| 活跃对象 | 399 | 399 |
| 活跃逐对象三角面 | 1,272,980 | 1,272,980 |
| 唯一网格三角面 | 525,046 | 525,046 |
| 默认可见展开 | 1,264,532 | 1,264,532 |
| 活跃全雪展开 | 1,272,980 | 1,272,980 |
| 含归档逐对象 | 1,615,756 | 1,615,756 |
| 工程字节数 | 11,149,084 | 11,149,744 |

[统计](renders/stage_3a2b1cr2d/counts.json)中 R1 为 R2c，R2 为 R2d，LOD 为上轮纯减面中间工程。活跃全雪预算 150 万面，余 227,020 面，约 15.13%。本轮没有减面，也未新增面。120 万建议目标仍未达到，仅活跃冻结网格与保留核心已达 1,223,530 面。[更新资产清单](renders/stage_3a2b1cr2d/inventory.json)

- [冻结资产](renders/stage_3a2b1cr2d/frozen_asset_integrity_audit.json)　寒天之钉、225 个冻结对象、8 个岩石母网格和 11 份历史文件均未改动。551 个继承对象的变换、可见性、集合以及 98 台相机均通过复核。灯光、世界色和视图参数一致。只有两件岩壁网格改变，逐面顶点编号和连接关系相同。
- [积雪物理](renders/stage_3a2b1cr2d/snow_physics_audit.json)　原检测脚本 SHA-256 与历史基线一致，25/25 通过。未修改阈值。[道路](renders/stage_3a2b1cr2d/road_clearance_audit.json) 41/41，最小西侧净空 8.89 米。
- [地质连接](renders/stage_3a2b1cr2d/geology_connection_audit.json)　[支撑图](renders/stage_3a2b1cr2d/support.json)　未发现悬空岩体。[拓扑全扫](renders/stage_3a2b1cr2d/all_meshes.json) 149 个活跃网格数据块，无新增异常。保留冻结连接件 100、62 对历史自交以及道路 644 条开放边。[独立校验](renders/stage_3a2b1cr2d/recheck.json)
- [Git LFS 回读](renders/stage_3a2b1cr2d/lfs.json)　新工程已从远端独立下载并与指针和本地文件核对。SHA-256 为 `86c87335d8f99f25d482f5351c27e34d8ff24c1acc15f20a51d2694df4fa5b2d`。

## 验收影像

Blender 5.2.5 LTS，Cycles CPU，1920×1080，沿用 AgX、曝光 −0.05 和 OIDN。沿用各机位采样数，06–12、side、rim 为 12 spp，eye 为 8 spp，其余为 6 spp。主批次 21 张共 964.0 秒，进程峰值 RSS 2,239.5 MB。[道路视高](renders/stage_3a2b1cr2d/eye.json) 49.5 秒，峰值 2,189.9 MB。22 张合计 1,013.5 秒，R2c 为 1,228.5 秒，峰值 2,189.1 MB。运行负载有差异，无法据此推断加速。另交付 22 组同机位对照和 15 张原像素裁切。索引第 19、20 项及回归 JSON 的 LOD 部分引用 R2c 已有七机位减面证据，本轮没有另做减面。验收页的 95 条动态图片路径和放大切换逻辑经过脚本检查。

[逐帧回归](renders/stage_3a2b1cr2d/regression.json)　建议先看 04 的北段和中段放大图，切换 03、rim 验证转角，再看 08、high、side 和 eye。eye 为道路中心 Y=188 米、距地 1.65 米的临时复核机位，中心命中 Shear08，未写回工程。

| 镜头 | 复核观察 |
|---|---|
| 01、02、05、14 | 峡谷收束、入口和主要剪影保留。02 使用历史临时分区材质。 |
| 03、04、15、fusion、current | 斜层在侧面最明显，正视前后遮挡仍较强。current 沿用历史三件旧雪的默认隐藏设置，全雪预算计入三件。 |
| 06、07 | 06 历史小框暗像素保持 0，07 原岩层接合处无明显重开。 |
| 09、10、13、toe | 坡脚碎岩、道路与人物比例保持。冻结路面仍偏平。 |
| 11、12、rim | 旧平台雪面未重塑，rim 的主要变化在左下岩壁。 |

与已有雪葬之都郊外参考相比，当前峡谷两侧更集中，上部裸岩比例仍高，15 的远峰轮廓较散。本轮校正了两件岩石的断面，未改整体剪影与谷宽。原作异机位对照仅用于定性分析。LocalOnly_reference.jpg 和 LocalOnly_index.jpg 随本地包交付，沿用既有规则不上传含原作的图板。未引入解包模型。

## 复现与结论

1. 使用保留 R2c 工程、检测基线和原始 LF 检测文件的独立副本。SKY_ARCHIVE 指向含 11 份保护文件和 refs 的工程库，默认 D:/Projects/SkyfrostNail。本地包没有重复收录整套历史保护库。使用新输出目录防止重复写入渲染日志。
2. 用 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -t 6 -P west_cr2d.py --` 加步骤名依次执行 build、inspect、verify、contact。另用同一 Blender 环境执行 `-P surface_cr2d.py`，再以 Python 运行 recheck_cr2d.py。通过后用前述步骤命令运行 final 与 eye。历史检测入口沿用 R2 字段，请按 blend_file 和 blend_sha256 识别。本轮工程重存时哈希可能变化，相关审计与渲染应使用同一文件。
3. Python 安装 Pillow 和 NumPy 后执行 focus_cr2d.py、plates_cr2d.py。保留验收页及相邻的 R2c 证据目录。推送后用 `git -c lfs.storage=lfs-verify-r2d lfs fetch --include=dragonspine_canyon_expansion_v3a2b1cr2d.blend origin HEAD` 独立回读，执行 `python package_cr2d.py --lfs`。在工作区干净、提交同步并已有本地参考板时运行 `python package_cr2d.py`，核验 CRC 和逐文件摘要。

**已完成**　北段短尖棱修整、中段斜向断面、同机位回归和历史保护审计。

**部分完成**　中段斜层更清晰，但上方平缓面仍宽。远脊、裸岩与连片雪盖的整体关系仍有差距。

**未完成**　120 万建议目标和人工评分。未冻结西岸，未开始新的分区。

内部保守评分维持 **90/100**。地貌 19/25，地质 18/20，连续性 14/15，积雪 14/15，性能 15/15，保护及交付 10/10。此次进展集中在 04 号局部，尚不足以提高整区还原度评分。
