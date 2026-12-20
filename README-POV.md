# 浮光球 POV 旧工程记录

> 2026 年 12 月 17 日的旧版硬件资料仅供追溯，以下进度和测试只适用于旧版。[查看微潮 R2 方案](README.md)。

**[接手请先看报名与已定事项](docs/00-比赛要点与报名清单.md)** · 2026-12-17 已确认立项通过，作品提交截止 2027-02-12。硬件将重新设计，以下为旧版实现记录，旧测试与采购清单不适用于新设计。

## 旧版底座控制板与开发工作流

`#嘉立创EDA AI生态热身赛`

> 用 AI Agent 驱动 **嘉立创EDA专业版 CLI**，把一份**规格 JSON**（器件清单 + 逐脚网络表）从零落成可编辑的原生 `.eprj3` 工程（4 页原理图 + 紧凑 Ø100mm 底座板 PCB：布局 → 自动布线 → GND 覆铜 → DRC 清零 → 制造文件导出），再用导出的**网表 / ERC / DRC / 回读报告 / 测试**反过来证明它是对的。
>
> 这是 **lev-orb「浮光球」**——磁悬浮 + 自转 + POV 体积成像球——B 方案里的**底座控制板**（电源 / 双轴线圈驱动 / 主控 / 灯环接口 / 红外同步）。整机效果图见下方图库。

**当前状态（2026-12-17 第 9 轮：用真实 PCB 3D 继续整机建模渲染 + 采购清单）**：
④ **整机 3D 建模完成**：把当前 PCB1 的**真实 3D**（`hardware/build/3d/lev-orb-base.obj.zip`，由专业版 `get3DFile` 导出：64,414 顶点 / 106,292 面）导入 Blender，按 `hardware/spec/lev-orb-mech.json` 建出**底座 Ø120×47**（4×Ø32 线圈、Ø100/Ø60 环磁、16 位灯环、顶盖、铝壳 + 真实 PCB）与 **Ø110 悬浮球**（悬浮磁体/磁轭、Ø4 立轴、双叶片 6 弧 ×16=96 LED POV 转子、亚克力空心球），**9 张 Cycles 渲染图**（`hardware/build/3d/renders/` → 辉光/标注成品 `hardware/build/3d/post/` → 9 宫格总览 `hardware/build/3d/lev-orb-3d_overview.png`，见下方图库）；**采购/加工清单**见 [`docs/08-3D装配与采购清单.md`](docs/08-3D装配与采购清单.md)（底座板 27 料号 64 位号 BOM + 整机新增 22 项 + 估算预算 ≈¥440–810）。⚠️ 渲染图是**真实几何建模的概念渲染，不是实物照片**；外壳/球/叶片暂无加工图，转子 PCB 尚未设计（M3 里程碑）。

**上一轮（2026-12-16 第 8 轮：布局规整 v4 + 布线可用）**：
① 原理图阶段已完成并可一键复现（64 器件 · 231 脚 · 46 网络 · 4 页 · ERC 0 违规）；
② **27 种料号（64 位号）全部为立创商城核验日在售现货、带封装与库内 3D 模型**（见 [`docs/06`](docs/06-器件选型与立创商城库存核验.md)）；
③ **底座板 PCB 全流程已完成**——**Ø100mm（R50）圆形 2 层板**：**第 8 轮布局规整 v4** 把 64/64 器件全部改为正交朝向、10 组阻容/配置行列等间距（2.5 / 4.0 / 5.0 / 11.0 mm）、USB-C J4 改为东缘 `(44.33,0)` rot90 正交贴边（内凹 0.45mm）、U1 主控移到北中 `(27,11.5)` 且天线禁布区随移（x16.1–37.6 / y21.0–30.5）；内置自动布线 **`autoroute-3` 16.6 分钟 45/45 网全有铜**（作业结果 717 段 / 77 过孔），自写双层 A* 规划器 **局部拆线重布**修复 U2 散热盘热过孔旁 12 条 spacing → 最终 **723 段走线（顶层 573 / 底层 150）+ 88 过孔**、45/45 网有铜，顶/底 **GND 实心覆铜**各 1 块，**DRC 0 违规**（布线前 222 → autoroute-3 后 12 → 局部重布后 0 → 覆铜后 0）；64 封装全部落位（239 焊盘 / 45 网络，回读 0 偏差）、4×Ø3.2 非金属化安装孔（R45.5）、顶/底天线禁布区、19 条横排丝印；**8 份制造文件**已导出到 `hardware/build/manufacturing/`（Gerber ZIP / BOM xlsx+csv / 坐标 CSV / DXF / PDF / 板信息 / IPC-D-356A）。`5/5` 测试通过。
> ⚠️ 自动布线与局部重布为机器结果（DRC 0），**投板前建议人工复核**电源/大电流路径（当前 `+12V/+5V/+3V3` 与信号同为 10 mil，建议加粗并补地过孔缝合）与 USB-C 差分对；打样下单需本人账号。逐项状态见 [`docs/02-验收表.md`](docs/02-验收表.md)，实测日志见 [`docs/records/2026-12-16_pcb_assembly_v3_test_run.txt`](docs/records/2026-12-16_pcb_assembly_v3_test_run.txt)。

## 图库（效果图 · 原理图 · PCB）

**整机 3D 建模渲染（真实建模 · Blender Cycles · 第 9 轮 · 点图看大图）**

[![整机 3D 建模总览](docs/images/3d_overview.jpg)](hardware/build/3d/lev-orb-3d_overview.png)

| | | |
|---|---|---|
| [![整机主视图](docs/images/3d_full_hero.jpg)](hardware/build/3d/post/full_hero.png)<br>整机主视图：底座 Ø120×47 + Ø110 球，气隙 35mm，球内 3 层球壳 POV 光轨 | [![整机夜景](docs/images/3d_full_night.jpg)](hardware/build/3d/post/full_night.png)<br>夜景：仅 POV 光轨 + 底座灯环自发光 | [![整机正视](docs/images/3d_full_front.jpg)](hardware/build/3d/post/full_front.png)<br>正视（正交）：底座 47 / 气隙 35 / 球 Ø110 比例 |
| [![底座总成](docs/images/3d_base_assembled.jpg)](hardware/build/3d/post/base_assembled.png)<br>底座总成（闭合）：铝壳 + 顶盖 + 16 位灯环 | [![底座开盖](docs/images/3d_base_open.jpg)](hardware/build/3d/post/base_open.png)<br>开盖：**真实 PCB 3D 导入**（蓝阻焊 + 64 器件）+ 灯环 | [![线圈与环磁](docs/images/3d_base_coils.jpg)](hardware/build/3d/post/base_coils.png)<br>4 线圈 @(±34,0)/(0,±34) + 环磁 z17.2–27.2 |
| [![底座爆炸](docs/images/3d_base_exploded.jpg)](hardware/build/3d/post/base_exploded.png)<br>底座爆炸图（铝壳→线圈→环磁→PCB→灯环→顶盖） | [![转子](docs/images/3d_orb_detail.jpg)](hardware/build/3d/post/orb_detail.png)<br>双叶片 POV 转子：6 弧 ×16=96 LED + C3/LiPo/TP4056/MT3608 | [![球爆炸](docs/images/3d_orb_exploded.jpg)](hardware/build/3d/post/orb_exploded.png)<br>悬浮球爆炸图（球壳→转子→磁轭/环磁/立轴） |

> 说明：上面一组 `3d_*.jpg` 是第 9 轮按当前真实 PCB 3D + 结构规格**实际建模渲染**出的工程沟通图（放大看 `hardware/build/3d/post/*.png`）；接下来 4 张 `effect-*.jpg` 是项目最初的目标效果图（概念参考，非实物）。结构和采购明细见 [`docs/08-3D装配与采购清单.md`](docs/08-3D装配与采购清单.md)。

**整机效果图（目标形态：紧凑小巧的磁悬浮浮光球）**

| | |
|---|---|
| ![地球](docs/images/effect-earth.jpg) | ![水母](docs/images/effect-jellyfish.jpg) |
| 球内旋转 LED 盘 POV 体积成像——地球 | 内容：水母 |
| ![蝴蝶](docs/images/effect-butterfly.jpg) | ![锦鲤](docs/images/effect-koi.jpg) |
| 内容：蝴蝶 | 内容：锦鲤 |

**底座板 PCB 布线 / 覆铜评审图（Ø100mm · 真实编辑器渲染）**

![PCB 评审图](hardware/build/preview/pcb_layout_review.png)

**机械装配与接口（v4 规整版 · [`docs/07`](docs/07-机械装配与接口说明.md)）**

![机械装配与接口](hardware/build/preview/pcb_assembly_plan.png)

**全板 · 功能分区示意图 · 6 个分区放大**

| | |
|---|---|
| ![全板布线覆铜](hardware/build/preview/pcb_compact_full.png) 全板（红=顶层铜 / 蓝=底层铜，大面积色块为 GND 覆铜；含 723 段走线 / 88 过孔） | ![布局示意](hardware/build/preview/pcb_floorplan.png) 功能分区示意（`workflow/pcb_floorplan.py` 由规格数据绘制，v4 正交+10 组行列） |
| ![电源区](hardware/build/preview/pcb_compact_power.png) ① 电源区（左弧） | ![霍尔簇](hardware/build/preview/pcb_compact_hall.png) ② 霍尔簇（板心） |
| ![北区](hardware/build/preview/pcb_compact_north.png) ③ 北区 Y 驱动 / 灯环 / 红外 | ![南区](hardware/build/preview/pcb_compact_south.png) ④ 南区 X 驱动 |
| ![东区主控](hardware/build/preview/pcb_compact_mcu.png) ⑤ 东区主控 ESP32-S3 | ![接口按键](hardware/build/preview/pcb_compact_io.png) ⑥ 接口 / 按键 |

**原理图 4 页（嘉立创EDA 导出，人类工程师风格分块）**

| | |
|---|---|
| ![原理图 1](docs/images/schematic-page1.png) 01-电源与接口 | ![原理图 2](docs/images/schematic-page2.png) 02-主控MCU |
| ![原理图 3](docs/images/schematic-page3.png) 03-线圈驱动 | ![原理图 4](docs/images/schematic-page4.png) 04-霍尔传感 |

## 这个仓库有什么

```
lev-orb/
├─ README.md
├─ docs/
│  ├─ 00-比赛要点与报名清单.md     赛事规则、提交要求、时间线、需本人操作的步骤
│  ├─ 01-硬件方案与引脚分配.md     电源链路 / 线圈驱动核算 / MCU 引脚表 / PCB 分区 / 已知限制
│  ├─ 02-验收表.md                目标 × 验收命令 × 预期 × 实测
│  ├─ 03-模型运行记录.md          模型厂商 / 版本 / 命令 / 实测输出
│  ├─ 04-开发记录.md              按时间顺序的真实开发日志
│  ├─ 05-演示视频脚本.md          分镜与录制要点
│  ├─ 06-器件选型与立创商城库存核验.md  27 种料号 / 64 位号：立创编号、现货、成交、封装、3D、换料清单
│  ├─ 07-机械装配与接口说明.md     v4 规整布局：板框/紧固件/接口贴边/按键/装配顺序/净高/机械校验
│  ├─ 08-3D装配与采购清单.md       第 9 轮：整机 3D 建模尺寸/装配顺序、底座 BOM 27 料号、整机新增采购 22 项、预算
│  ├─ images/                     效果图 4 张 + 原理图 4 页 + 第 9 轮 3D 渲染缩略 10 张（README 图库用）
│  └─ records/                    各轮实测日志（test / schematic_redraw / bom_swap / pcb_placement / pcb_compact_route / pcb_assembly_v3）
├─ hardware/
│  ├─ spec/lev-orb-base.json      ★ 原理图规格：64 器件 + 逐脚网络表 + NC 表
│  ├─ spec/lev-orb-base-pcb.json  ★ PCB 布局规格（mm）：Ø100 板框/安装孔/禁布区/64 位号旋转/10 组行列/19 丝印
│  ├─ spec/lev-orb-mech.json      ★ 第 9 轮整机机械规格（mm）：底座 Ø120×47 / 球 Ø110 / 磁体 / 立轴 / 双叶片 96 LED 转子 / POV
│  ├─ lev-orb-base/               ★ 嘉立创EDA原生工程（.eprj3，4 页原理图 + PCB1.epcb2 已布局/布线/覆铜）
│  └─ build/                      流水线产物：网表、ERC 报告、pcb_plan.json、pcb_layout_report.json、
│                                 pcb_route_report.json、preview/（渲染图+示意图）、manufacturing/（制造文件 8 份）、
│                                 3d/（lev-orb-base.obj.zip 真实 PCB 3D；renders/ 9 张原始渲染；post/ 9 张标注成品；总览 PNG）
├─ workflow/
│  ├─ levorb.py                   原理图驱动（setup / build / netlist / erc / preview / doctor）
│  ├─ pcb_layout.py               PCB 布局规格 mm→mil 计划 + 本地几何/正交/行列/机械校验
│  ├─ pcb_verify.py               回读编辑器：布局 / 布线 / 覆铜 / DRC，写两份报告
│  ├─ pcb_export.py               导出 Gerber / BOM / 坐标 / DXF / PDF / 板信息 / IPC356 到 manufacturing/
│  ├─ pcb_capture.py              调编辑器渲染全板 + 6 个分区 PNG 到 preview/
│  ├─ pcb_review.py               把截图拼成评审图（需 Pillow，可选）
│  ├─ pcb_floorplan.py            由规格数据画功能分区示意图（需 Pillow，可选）
│  ├─ pcb_assembly_plan.py        由规格数据画机械装配/接口示意图（需 Pillow，可选）
│  ├─ build_3d_scene.py           第 9 轮：Blender 无头整机建模 + Cycles 渲染（导入真实 PCB OBJ；9 个 --shot）
│  ├─ postfx_3d.py                第 9 轮：渲染图辉光 + 中文标注条 + 9 宫格总览 + 缩略 JPEG（需 Pillow）
│  └─ js/*.js                     `lceda-pro invoke` 编辑器脚本：apply_layout（64 件/板框/孔/禁布区/丝印）/
│                                 clear_copper（清旧铜）/ route_start·route_poll·route_log（自动布线作业）/
│                                 reroute_fix（局部拆线重布）/ pour（GND 覆铜）/ drc / export_png / export_file
└─ tests/
   ├─ test_01_toolchain.py        工具链门禁
   ├─ test_02_project_files.py    工程文件与器件数
   ├─ test_03_netlist_contract.py 231 脚网表契约
   ├─ test_04_erc_clean.py        ERC 清零（集成测试）
   ├─ test_05_pcb_layout.py       PCB 布局契约（Ø100 / 64 位号 / 0 碰撞 / 孔 / 禁布区 / 19 丝印 / 正交 / 行列）
   └─ run_all.py                  一键全跑
```

## 环境要求

| 项 | 要求 | 本次实测 |
|---|---|---|
| 嘉立创EDA专业版（桌面客户端） | ≥ 4.1.70，且 `lceda-pro` 在 PATH 上 | 4.1.126，`HALF_OFFLINE` 模式 |
| Python | 3.10+（核心流程仅标准库；`pcb_review.py` / `pcb_floorplan.py` 出图需 Pillow，可选） | 3.13 |
| 操作系统 | Windows（本次）；其他系统按客户端支持情况未测 | win32 |
| Blender（仅第 9 轮 3D 建模渲染，可选） | ≥ 4.2；GPU（OPTIX/CUDA）加速可选，CPU 渲染也可但慢 | 5.1.2 + RTX 4060（Cycles OPTIX + OpenImageDenoise） |
| 网络 | 首次查库/放置器件需要本地器件库缓存（客户端自带） | 本机可用 |

安装步骤：
1. 安装并登录 **嘉立创EDA专业版**（官网 lceda.cn 下载；已装可跳过）。
2. 确认 CLI 可用：终端执行 `lceda-pro --help`，能看到版本头与命令列表。
3. 获取本仓库并进入目录：
   ```bash
   git clone https://github.com/cdh66666/lev-orb && cd lev-orb
   ```
4. 核心流程无需 pip 安装任何依赖（纯标准库）；仅重拼评审图/分区示意图/3D 后处理需要 Pillow（已附带成品 PNG，可跳过）。第 9 轮 3D 渲染另需 Blender 5.x（已附带 9 张成品图，可跳过）。

## 运行命令与预期结果

在仓库根目录（`lev-orb/`）依次执行（`<sid>` 为 `lceda-pro session list` 里打开本工程的存活会话）：

| 命令 | 作用 | 预期输出（本次实测） |
|---|---|---|
| `python workflow/levorb.py setup` | 重置原理图并按 spec 建 4 个命名图页 | 返回 `schName=底座原理图`，4 页：01-电源与接口 / 02-主控MCU / 03-线圈驱动 / 04-霍尔传感 |
| `python workflow/levorb.py build` | **原理图主流程**：查库 → 按 `layout.py` 分块放置 64 件 → 块内直连走线 / 电源符号 / 跨块网络标签 → 17 个 NC → 导出网表 | `components=64, wires=150, gnd=59, pwr=23, labels=69, nc=17, attrs=64, netlist_len=201433, netlist_consistent=true, mismatches=0`（约 3–4 分钟） |
| `python workflow/levorb.py erc` | 跑原理图 ERC（strict，error 与 warn 都算） | `count=0`，写入 `hardware/build/erc_report.json` |
| `python workflow/levorb.py preview` | 导出 4 页 PNG 到 `hardware/build/preview/` | `page1.png … page4.png` 生成 |
| `python workflow/pcb_layout.py` | **PCB 布局校验 + 计划**：mm 规格 → mil 计划，查板内/碰撞/孔/禁布区/正交朝向/行列对齐/禁止文字压盖 | `ok=true, errors=[], n_components=64, n_texts=19, outline_points=129, orthogonal=64, rows=10, edge_recess_mm={J1:0.7, J4:0.45}` → `hardware/build/pcb_plan.json` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_clear_copper.js --args '{"pcbUuid":"23647d4da74b588c"}'` | 改版前清掉旧走线/过孔/覆铜（`await delete`） | `deletedLines / deletedVias / deletedPours`, `save=true` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_apply_layout.js --args '{"plan": …}'` | 把 `pcb_plan.json` 幂等下发到 PCB1（移动 64 件 + Ø100 板框 + 4 孔 + 2 禁布区 + 19 丝印）并保存 | `steps=[moved 64 components, cleaned N old furniture primitives, outline created (128 segments), mounting holes created: 4, keepouts created: 2, texts created: 19], save=true, nComp=64` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_route_start.js --args '{"pcbUuid":"23647d4da74b588c"}'` | 启动编辑器内置**自动布线**异步作业 | 返回 `jobId`（本轮 `autoroute-3`） |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_route_poll.js --args '{"jobId":"autoroute-3"}'` | 轮询布线作业进度 | 19:57:24 启动 → 20:14:02 `{state:"completed", progress:100}`（**16.6 分钟**），日志 880 条 / 30 轮迭代，`result.routabitity=1`（PCB Score 982.46）；作业结果 717 段 / 77 过孔 / 45 网有铜，`pcb_Document.save()` 落盘 |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_reroute_fix.js --args '{"plan": <reroute_fix.json>}'` | **局部拆线重布**（幂等替换）：删 4 段含 U2 热过孔旁 3 条 L2 竖线与 +12V 斜段 → 重建 13 段 + 3 过孔（另一次更正 +12V 3 个过孔间距） | `deleted 6 / deletedVias 3 / createdLines 6 / createdVias 3 / saved true`，重开 PCB 标签页后 **DRC 12 → 0** |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_pour.js --args '{"pcbUuid":"23647d4da74b588c","net":"GND","layers":[1,2],"outlinePoints":<plan.outline.points>,"width":8}'` | 顶层 + 底层 GND 实心覆铜并 `rebuildAllCopperRegions()` | `removed=0, created=[GND_POUR_L1, GND_POUR_L2], rebuild=853ms, save=true, pours=2` |
| `python workflow/pcb_verify.py --session <sid>` | 回读编辑器：布局 / 走线 / 过孔 / 覆铜 / DRC，写报告 | `components: 64 \| pads: 239 \| pads_with_net: 222 \| nets: 45 \| mismatches: 0` → `outline_ok=True holes_ok=True keepout_ok=True labels_ok=True` → `route: lines=723 {'1': 573, '2': 150} vias=88 nets_with_copper=45/45 pours=2 \| DRC total=0 state=passed`，`VERIFY OK` |
| `python workflow/pcb_export.py --session <sid>` | 导出 8 份制造文件到 `hardware/build/manufacturing/` | `gerber_*.zip`(1,093,208B) / `bom_*.xlsx`(9,059B) / `bom_*-csv.csv`(4,796B) / `pnp_*-cpl.csv`(26,014B) / `dxf_*.dxf`(2,924,419B) / `pdf_*.pdf`(1,360,808B) / `pinfo_*.txt`(725B) / `ipc356_*.356a`(41,617B)，`EXPORT OK` |
| `python workflow/pcb_capture.py --session <sid> --prefix pcb_compact` | 编辑器渲染全板 + 6 分区截图 | `preview/pcb_compact_full.png` + `power/hall/north/south/mcu/io` 共 7 张 1109×914 |
| `python workflow/pcb_review.py` | 把 7 张真实渲染截图拼成评审图（需 Pillow） | `hardware/build/preview/pcb_layout_review.png`（1600×3408） |
| `python workflow/pcb_floorplan.py` | 由规格数据画功能分区示意图（需 Pillow） | `hardware/build/preview/pcb_floorplan.png`（1600×1600） |
| `python workflow/pcb_assembly_plan.py` | 由规格数据画机械装配/接口示意图（需 Pillow） | `hardware/build/preview/pcb_assembly_plan.png`（1800×1280） |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_drc.js --args '{"pcbUuid":"23647d4da74b588c"}'` | 单独跑 PCB DRC | `{total:0, state:"passed", hist:{}}`（本轮历史：布局后 222 No Connection → autoroute-3 后 12 Safe Spacing → 局部重布后 0 → 覆铜后 0） |
| `python tests/run_all.py` | 跑全部 5 个测试 | `5/5 passed` |
| `python workflow/postfx_3d.py` | 第 9 轮 3D 图后处理：高亮辉光 + 底部中文标注条 + 9 宫格总览 + `docs/images/3d_*.jpg` 缩略（需 Pillow 与下方已渲染的 9 张 raw） | `hardware/build/3d/post/*.png` 9 张 1200×1613；`hardware/build/3d/lev-orb-3d_overview.png` 1800×2707；10 张 JPEG |

> `build` 会先调用 `setup` 重置当前工程的原理图；`build`/`erc`/`preview` 若发现没有存活的 CLI 会话，会用
> `lceda-pro open --path … --headless true` 自行打开工程（无界面）。也可以在专业版里手动打开工程后运行。

**第 9 轮 · 整机 3D 建模渲染（可选，Blender 无头）**

```bash
# 9 个 --shot：base_assembled | base_open | base_coils | base_exploded | orb_detail | orb_exploded | full_hero | full_night | full_front
blender --background --python workflow/build_3d_scene.py -- --shot full_hero --res 1200x1500 --samples 80 --out hardware/build/3d/renders/full_hero.png --root .
python workflow/postfx_3d.py
```

- 输入：`hardware/spec/lev-orb-mech.json`（整机尺寸 mm）+ `hardware/build/3d/lev-orb-base.obj.zip`（当前 PCB1 真实 3D，`eda.pcb_ManufactureData.get3DFile(...,'obj',['Component Model','Via','Silkscreen','Wire In Signal Layer'],'Outfit',true)` 导出）；脚本会把 OBJ 抬到板面 z=30mm 并按材质名重上蓝阻焊/铜/金/钢/红等材质。
- 预期（本次实测）：单张约 5 s（1200×1500，64 spp 底座/球特写、80 spp 整机 3 张，RTX 4060）；9 张 raw 1.30–1.66 MB/张（`renders/`），`postfx_3d.py` 出 9 张标注成品 + 1800×2707 总览；`--pov 0` 可关掉球内 POV 光轨；`full_*` 自动隐藏真实转子集合（只显示 POV 光轨模拟）。尺寸/装配/采购见 [`docs/08`](docs/08-3D装配与采购清单.md)。

### 5 个测试案例（≥3 个的要求）

| 测试 | 验证什么 | 命令 | 预期结果 |
|---|---|---|---|
| `test_01_toolchain.py` | 客户端存在且版本 ≥4.1.70；`mode query` 合法 | `python tests/test_01_toolchain.py` | 打印客户端版本与运行模式，`PASS test_01_toolchain` |
| `test_02_project_files.py` | `.eprj3` 文件夹工程存在、4 页非空 `.esch2`、网表 64 个唯一位号且与 spec 一致 | `python tests/test_02_project_files.py` | `components: 64 \| unique designators OK`，`PASS` |
| `test_03_netlist_contract.py` | 231 个引脚逐脚等于 spec 网络（大小写不敏感）；17 个 NC 脚确实悬空；关键链路抽样（PWM/DIR、IPROPI、CPH/CPL、霍尔 RC、灯环、USB、CC、电源轨成员数） | `python tests/test_03_netlist_contract.py` | `pins checked: 231`、`nets: 46 \| spot checks OK`，`PASS` |
| `test_04_erc_clean.py` | 通过工作流跑 ERC 并核对 `erc_report.json` 的 `count==0`（需本机客户端，属集成测试） | `python tests/test_04_erc_clean.py` | `ERC violations: 0 \| consistent: True`，`PASS` |
| `test_05_pcb_layout.py` | 布局契约（纯数据）：64 位号=网表；旋转后全包围盒在 R50（Ø100）板内、0 碰撞（0.05mm 间隙）、不碰安装孔；4×Ø3.2 非金属化孔在 R45.5；顶/底天线禁布区规则 `[5,6,7]` 只允许 U1 自身；19 条丝印标签不压器件/孔/彼此/板边；**64/64 正交朝向（0/90/180/270°）**；**10 组功能行列等间距对齐**；`pcb_plan.json` 与 mm 规格 ×39.3701 一致且为闭合 128 边形 | `python tests/test_05_pcb_layout.py` | `components: 64 \| outline: R50mm / 128 seg \| holes: 4x NPTH 3.2mm @R45.5 (3.5mm keepout) \| keepouts: 2 \| labels: 19 \| edge: J1=0.70 / J4=0.45 (east) \| buttons: 3 @ 7.4mm \| orthogonal: 64 \| rows: 10 \| collisions: 0`，`PASS` |

## 工作流是怎么工作的

1. **输入**：`hardware/spec/lev-orb-base.json`——`parts`（位号、库内器件精确名、所属页）、`nets`（`位号 → {引脚号: 网络名}`）、`nc`（无连接引脚）；`hardware/spec/lev-orb-base-pcb.json`——板框 / 安装孔 / 禁布区 / 64 器件坐标旋转 / 丝印。
2. **`setup`**：删除旧原理图 → 新建并命名「底座原理图」→ 建 4 个图页并命名（`dmt_Schematic.*`）。
3. **`build`**：
   - 用 `lib_Device.search(精确名)` 定位器件，`sch_SourcePrimitiveComponent.add` 逐件放置（坐标来自 `workflow/layout.py` 的 4 页手绘布局：功能块加细线框 + 标题，坐标统一吸附 5 单位栅格）；
   - `sch_SourcePin.getGeometry` 读每颗引脚的实际坐标与外形包围盒；对照 spec 做**完整性校验**（不许有"既没网络又没标 NC"的脚）；
   - 按人类工程师风格连线：块内同一网络的多个引脚串成**一条折线**（`sch_SourcePrimitiveWire.add({line})` 不写 net 名，画布上不出现压线的蓝色网名）；电源用 `addNetFlag`（GND / +12V / +5V / +3V3）；仅跨块 / 跨页信号用 `addNetLabel` 贴标签；NC 脚调用 `sch_SourcePin.setNoConnect`；
   - 每个器件隐藏长 `Name` 属性（`updateAttribute`），只保留位号；块说明文字 / 设计说明用 `sch_SourcePrimitiveText.add`；
   - 打开全部图页确保读模型一致后，`sch_Netlist.getNetlist('JLCEDA')` 导出网表 → `hardware/build/netlist_jlceda.json`；两次导出逐脚对照 spec，任何不一致即构建失败。
4. **`erc`**：`sch_Drc.check(true, false, true)`，列出全部违规并落盘。EDA 的 `NETOBJECTONGRID` 规则按 **5 单位栅格**检查所有网络对象；吸附后清零。
5. **`preview`**：`sch_ManufactureData.getPngFile` 导出 4 页 PNG（解 zip 存盘）。
6. **PCB 布局**：`pcb_layout.py` 把 mm 规格转 mil 计划并本地校验（碰撞 / 余量 / 孔 / 禁布区 / 正交朝向 / 10 组行列 / 文字压盖）→ `pcb_apply_layout.js` 幂等下发（先删旧家具：层 11 旧板框、全部 Region、所有 MH 焊盘、层 3/4 全部丝印，再重建）→ `save()`。
7. **布线**：`pcb_route_start.js` 调编辑器内置 `startAutoRouting` 异步作业（`autoroute-3` 约 16.6 分钟，进度 1→100，45/45 网有铜）；完成时铜提交进文档 → `save()` → DRC 报 12 条热过孔 spacing → `pcb_reroute_fix.js` 按预先规划好的绕行路径**局部拆线重布**（删旧线/过孔 → 建新线/过孔 → `save()`），关/重开 PCB 标签页刷新连通性后 **DRC 0**。
8. **覆铜**：`pcb_pour.js` 删旧覆铜 → 用板框多边形在层 1/2 各建 `GND_POUR_L1/L2` 实心覆铜 → `rebuildAllCopperRegions()`（853ms）→ `save()`。
9. **核对与导出**：`pcb_verify.py` 回读状态、走线、过孔、覆铜与 DRC 并逐件对照计划写报告；`pcb_export.py` 导出 8 份制造文件；`pcb_capture.py` + `pcb_review.py` 出评审图；`pcb_assembly_plan.py` 出装配接口图。

## 设计要点（详见 docs/01）

- **电源**：DC-005-A200 12V → D1 B340A 防反接 → `+12V`；LM2596S-5.0/NOPB + L1 100uH（CXP1250-101M-HG(100UH)，3.2A/饱和 4.5A）→ `+5V`（灯环/TSOP）；AMS1117-3.3 → `+3V3`；USB-C（TYPE-C-31-M-12）VBUS 经 D3 并入 `+5V`。
- **双轴线圈驱动**：2× DRV8876PWPR，PMODE=GND（PH/EN 模式：EN/IN1=PWM、PH/IN2=DIR），IMODE=GND（固定关断时间恒流斩波），VREF=3V3，RIPROPI=300Ω → **I_TRIP=2.42A**，采样 1.365 V/A 进 ADC；线圈端子 J2/J3 = KF301-5.0-2P。
- **主控**：ESP32-S3-WROOM-1-N16R8；所有 ADC 信号在 ADC1（IO1/IO2 电流，IO3/IO8/IO9 三轴霍尔），避开 ADC2 与 Wi-Fi 冲突；IO35–37（八线 PSRAM）等 15 个脚打 NC，再加 USB-C J4 的 SBU1/SBU2 共 **17 个 NC**。
- **同步与交互**：TSOP38238 → IO14（PPS_SYNC）；IO21 经 330Ω（R4）驱动灯环座 J5（HX-XH2.54-3PZZ）；RESET/BOOT/USER 三键 SW1–SW3（TS-1187A-B-F-B）；调试座 J6（HX-XH2.54-4PZZ）。
- **器件可得性**：27 种料号 / 64 位号全部核验立创商城国内现货、带封装与 3D 模型，明细见 [`docs/06`](docs/06-器件选型与立创商城库存核验.md)。
- **PCB（紧凑 Ø100mm · 第 8 轮规整 v4）**：**圆形 Ø100mm / R50mm 2 层板**（128 段闭合板框，1.6mm，板框内常规打样价位）；**4×Ø3.2 非金属化安装孔**在 R45.5 的 45°/135°/225°/315°（紧固件禁布 ≥3.5mm）；**64/64 器件正交朝向（0/90/180/270°）+ 10 组功能行列等间距对齐**（霍尔 RC 2.5mm、Y/X 配置行 4.0mm、自举对 11.0mm、MCU 去耦/配置行 4.0mm、USB 列 5.0mm）；**U1 天线禁布区**（顶/底两层，x16.1–37.6 / y21.0–30.5mm，规则 5/6/7 禁走线/填充/覆铜）；分区：左弧电源（DC 座→B340A→C1→LM2596S + 续流/100µH → C4 → AMS1117-3.3，成列对齐）· 板心霍尔簇（U6/Z 原点、U4/X 东 23mm、U5/Y 北 23mm，RC 成行成列）· 北区 Y 驱动（U3+自举/VM 退耦 → J3 Y 线圈端子；J5 灯环座 + U9 红外 + R4）· 南区 X 驱动（U2 镜像 → J2 X 线圈端子）· 东区主控/接口（U1 ESP32-S3 北中 (27,11.5) 天线朝北 + 去耦；J4 USB-C 东缘 (44.33,0) rot90 正交贴边内凹 0.45mm + R5/R6/D3 列；J6 UART0；SW1–SW3 一线 y=35.5 间距 7.4mm）；**自动布线 `autoroute-3` 16.6 分钟 + 局部重布修复 12 条 spacing → 723 段走线 / 88 过孔 / 45 网全有铜，双面 GND 实心覆铜，DRC 0**；详见 `docs/01` §6.1、`docs/07` 与 `hardware/build/pcb_layout_report.json`、`pcb_route_report.json`。

## 限制（如实说明）

- **第 9 轮整机 3D 是概念建模渲染**：底座 PCB 是从编辑器导出的真实 3D，但外壳/线圈/环磁/球壳/磁体/立轴/双叶片转子/转子电子是按 `lev-orb-mech.json` 尺寸的程序化概念件，**不是可制造 CAD（无 STL/STEP 加工图与公差）**，渲染图也不是实物照片；转子 PCB 尚未设计（M3 里程碑），转子电子（C3/LiPo/TP4056/MT3608/IR）只是按规格预留的占位模型。POV 地球为「LED 旋转轨迹 + 程序化海陆着色」的长曝光模拟，不代表已实测成像效果；采购价为公开渠道估算，以下单页为准。
- **自动布线 + 局部重布结果建议人工复核**：编辑器内置 auto-router 已把 45/45 网布通（`autoroute-3` 16.6 分钟），U2 热过孔旁 12 条 spacing 由本仓库规划器（2 mil 网格双层 A*）拆线重布修复到 DRC 0；但机器不会替你判断电源/大电流路径宽度——当前 `+12V/+5V/+3V3` 与信号同为 10 mil（0.254mm），`+12V` 绕行为机器规划，投板前建议在专业版里加粗电源/线圈走线、补地过孔缝合，USB-C 差分对也在可用范围内自行目检；本仓库的 DRC 是编辑器规则检查，不等同于嘉立创 DFM 工厂审核。
- 自动布线作业耗时 16.6 分钟（工具内部启发式，非本仓库代码），期间 `pcb_route_poll.js` 只轮询进度；完成后务必 `pcb_Document.save()`，否则铜只在内存里。局部重布用到的「U2 封装内 4 个热过孔」不在 `pcb_PrimitiveVia.getAll()` 里（属封装内图元，DRC 也暴露它们），规划器按封装坐标把它们当 GND 过孔避让。
- 封装库自带位号丝印随器件旋转（180°/270° 倒置或竖排），无公开 API 单独改写；19 条区块标签为横排且不压焊盘/孔/彼此/板边（`pcb_layout.py` 校验）。
- 禁布区名称不落盘（`PCB_PrimitiveRegion.create` 的 regionName 读回为 undefined），`pcb_apply_layout.js` 采用"全删旧区域再重建 2 个"保证幂等；回读按图层/规则核对（层 1/2，规则 `5,6,7`）；禁布区若含 NO_COMPONENTS(2)，U1 自身会被判 Other Spacing，故只保留走线/填充/覆铜三条。
- 编辑器导出的制造文件文件名/扩展名不规范（Gerber 为 ZIP、坐标 CSV 为 UTF-16LE + TAB 且无扩展名、DXF/板信息无扩展名）——`workflow/pcb_export.py` 已按魔数重命名，尺寸/格式见 `docs/records/2026-12-16_pcb_compact_route_test_run.txt`。
- `+5V` 输出电容 C4 已换为 220uF/16V（ERA16V220M6X11）；USB VBUS 经二极管 D3 直接并入 5V（量产建议换理想二极管/负载开关）。
- L1 新料 `CXP1250-101M-HG(100UH)`（C7461742）核验日国内现货 148 只、成交少但非预售（打样足够，批量需留意补货）；DRV5055Z3QDBZT（C3715873）成交数未公开，国内页现货 2,560。
- 原理图为人类工程师风格（分块框+标题、块内实线直连、电源符号、仅跨块/跨页用网络标签），4 页 PNG 见 `docs/images/` 与 `hardware/build/preview/`；网表逐脚与连通性可精确核对。
- 转子 POV 板、打样焊接、线圈台架、悬浮闭环实测尚未开始（下一里程碑）。

## 文档索引

- 赛事要点与报名清单：[`docs/00-比赛要点与报名清单.md`](docs/00-比赛要点与报名清单.md)
- 硬件方案与引脚分配：[`docs/01-硬件方案与引脚分配.md`](docs/01-硬件方案与引脚分配.md)
- **目标验收表**：[`docs/02-验收表.md`](docs/02-验收表.md)
- 模型运行记录（已实测通过 DeepSeek + Google 两家，OpenAI 待配额恢复补测）：[`docs/03-模型运行记录.md`](docs/03-模型运行记录.md)
- 开发记录：[`docs/04-开发记录.md`](docs/04-开发记录.md)
- 演示视频脚本：[`docs/05-演示视频脚本.md`](docs/05-演示视频脚本.md)
- 器件选型与立创商城库存核验：[`docs/06-器件选型与立创商城库存核验.md`](docs/06-器件选型与立创商城库存核验.md)
- 机械装配与接口说明（v4 规整版）：[`docs/07-机械装配与接口说明.md`](docs/07-机械装配与接口说明.md)
- **3D 装配 / 实时建模与采购清单（第 9 轮）**：[`docs/08-3D装配与采购清单.md`](docs/08-3D装配与采购清单.md)
- 第 9 轮 3D 建模渲染实测日志：[`docs/records/2026-12-17_3d_model_test_run.txt`](docs/records/2026-12-17_3d_model_test_run.txt)
- 本轮实测日志（第 8 轮规整布局 + autoroute-3 + 局部重布/覆铜/DRC/导出）：[`docs/records/2026-12-16_pcb_assembly_v3_test_run.txt`](docs/records/2026-12-16_pcb_assembly_v3_test_run.txt)
- 第 6 轮紧凑 Ø100 布线实测日志：[`docs/records/2026-12-16_pcb_compact_route_test_run.txt`](docs/records/2026-12-16_pcb_compact_route_test_run.txt)
- Google Gemini 独立验收日志：[`docs/records/2026-12-16_gemini_test_run.txt`](docs/records/2026-12-16_gemini_test_run.txt)
