# lev-orb 底座控制板 · AI 驱动的硬件开发工作流

`#嘉立创EDA AI生态热身赛`

> 用 AI Agent 驱动 **嘉立创EDA专业版 CLI**，把一份**规格 JSON**（器件清单 + 逐脚网络表）从零落成可编辑的原生 `.eprj3` 工程（4 页原理图 + 紧凑 Ø100mm 底座板 PCB：布局 → 自动布线 → GND 覆铜 → DRC 清零 → 制造文件导出），再用导出的**网表 / ERC / DRC / 回读报告 / 测试**反过来证明它是对的。
>
> 这是 **lev-orb「浮光球」**——磁悬浮 + 自转 + POV 体积成像球——B 方案里的**底座控制板**（电源 / 双轴线圈驱动 / 主控 / 灯环接口 / 红外同步）。整机效果图见下方图库。

**当前状态（2026-12-16 第 6 轮）**：
① 原理图阶段已完成并可一键复现（64 器件 · 231 脚 · 46 网络 · 4 页 · ERC 0 违规）；
② **27 种料号（64 位号）全部为立创商城核验日在售现货、带封装与库内 3D 模型**（见 [`docs/06`](docs/06-器件选型与立创商城库存核验.md)）；
③ **底座板 PCB 全流程已完成**——按"紧凑小巧"改为 **Ø100mm（R50）圆形 2 层板**：64 个封装全部落位（239 焊盘 / 45 网络）、4×Ø3.2 非金属化安装孔（R45.5）、顶/底两层 U1 天线禁布区、19 条横排丝印，编辑器回读 0 偏差；内置自动布线 **100% 布通**（832 段走线：顶层 628 / 底层 204；105 个过孔）；顶层 + 底层 **GND 实心覆铜**各 1 块；**DRC 0 违规**（布线前 228 → 布线后 0 → 覆铜后 0）；**8 份制造文件已导出**到 `hardware/build/manufacturing/`（Gerber ZIP / BOM xlsx+csv / 坐标 CSV / DXF / PDF / 板信息 / IPC-D-356A）。`5/5` 测试通过。
> ⚠️ 自动布线为机器结果（DRC 0），**投板前建议人工复核**电源/大电流路径与 USB-C 差分对；打样下单需本人账号。逐项状态见 [`docs/02-验收表.md`](docs/02-验收表.md)，实测日志见 [`docs/records/2026-12-16_pcb_compact_route_test_run.txt`](docs/records/2026-12-16_pcb_compact_route_test_run.txt)。

## 图库（效果图 · 原理图 · PCB）

**整机效果图（目标形态：紧凑小巧的磁悬浮浮光球）**

| | |
|---|---|
| ![地球](docs/images/effect-earth.jpg) | ![水母](docs/images/effect-jellyfish.jpg) |
| 球内旋转 LED 盘 POV 体积成像——地球 | 内容：水母 |
| ![蝴蝶](docs/images/effect-butterfly.jpg) | ![锦鲤](docs/images/effect-koi.jpg) |
| 内容：蝴蝶 | 内容：锦鲤 |

**底座板 PCB 布线 / 覆铜评审图（Ø100mm · 真实编辑器渲染）**

![PCB 评审图](hardware/build/preview/pcb_layout_review.png)

**全板 · 功能分区示意图 · 6 个分区放大**

| | |
|---|---|
| ![全板布线覆铜](hardware/build/preview/pcb_compact_full.png) 全板（红=顶层铜 / 蓝=底层铜，大面积色块为 GND 覆铜） | ![布局示意](hardware/build/preview/pcb_floorplan.png) 功能分区示意（`workflow/pcb_floorplan.py` 由规格数据绘制） |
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
│  ├─ 01-硬件方案与引脚分配.md     电源链路 / 线圈驱动核算 / MCU 引脚表 / 已知限制
│  ├─ 02-验收表.md                目标 × 验收命令 × 预期 × 实测
│  ├─ 03-模型运行记录.md          模型厂商 / 版本 / 命令 / 实测输出
│  ├─ 04-开发记录.md              按时间顺序的真实开发日志
│  ├─ 05-演示视频脚本.md          分镜与录制要点
│  ├─ 06-器件选型与立创商城库存核验.md  27 种料号 / 64 位号：立创编号、现货、成交、封装、3D、换料清单
│  ├─ images/                     效果图 4 张 + 原理图 4 页（README 图库用）
│  └─ records/                    各轮实测日志（2026-12-15 test / schematic_redraw；2026-12-16 bom_swap / pcb_placement / pcb_compact_route）
├─ hardware/
│  ├─ spec/lev-orb-base.json      ★ 原理图规格：64 器件 + 逐脚网络表 + NC 表
│  ├─ spec/lev-orb-base-pcb.json  ★ PCB 布局规格（mm）：Ø100 板框/安装孔/禁布区/64 位号/19 丝印
│  ├─ lev-orb-base/               ★ 嘉立创EDA原生工程（.eprj3，4 页原理图 + PCB1.epcb2 已布线覆铜）
│  └─ build/                      流水线产物：网表、ERC 报告、pcb_plan.json、pcb_layout_report.json、
│                                 pcb_route_report.json、preview/（渲染图+示意图）、manufacturing/（制造文件 8 份）
├─ workflow/
│  ├─ levorb.py                   原理图驱动（setup / build / netlist / erc / preview / doctor）
│  ├─ pcb_layout.py               PCB 布局规格 mm→mil 计划 + 本地几何校验
│  ├─ pcb_verify.py               回读编辑器：布局 / 布线 / 覆铜 / DRC，写两份报告
│  ├─ pcb_export.py               导出 Gerber / BOM / 坐标 / DXF / PDF / 板信息 / IPC356 到 manufacturing/
│  ├─ pcb_capture.py              调编辑器渲染全板 + 6 个分区 PNG 到 preview/
│  ├─ pcb_review.py               把截图拼成评审图（需 Pillow，可选）
│  ├─ pcb_floorplan.py            由规格数据画功能分区示意图（需 Pillow，可选）
│  └─ js/*.js                     `lceda-pro invoke` 编辑器脚本：apply_layout（64 件/板框/孔/禁布区/丝印）/
│                                 route_start·route_poll·route_log（自动布线作业）/ pour（GND 覆铜）/ drc /
│                                 route_status / status / export_png / export_file / geom
└─ tests/
   ├─ test_01_toolchain.py        工具链门禁
   ├─ test_02_project_files.py    工程文件与器件数
   ├─ test_03_netlist_contract.py 231 脚网表契约
   ├─ test_04_erc_clean.py        ERC 清零（集成测试）
   ├─ test_05_pcb_layout.py       PCB 布局契约（Ø100 / 64 位号 / 0 碰撞 / 孔 / 禁布区 / 19 丝印 / mil 计划）
   └─ run_all.py                  一键全跑
```

## 环境要求

| 项 | 要求 | 本次实测 |
|---|---|---|
| 嘉立创EDA专业版（桌面客户端） | ≥ 4.1.70，且 `lceda-pro` 在 PATH 上 | 4.1.126，`HALF_OFFLINE` 模式 |
| Python | 3.10+（核心流程仅标准库；`pcb_review.py` / `pcb_floorplan.py` 出图需 Pillow，可选） | 3.13 |
| 操作系统 | Windows（本次）；其他系统按客户端支持情况未测 | win32 |
| 网络 | 首次查库/放置器件需要本地器件库缓存（客户端自带） | 本机可用 |

安装步骤：
1. 安装并登录 **嘉立创EDA专业版**（官网 lceda.cn 下载；已装可跳过）。
2. 确认 CLI 可用：终端执行 `lceda-pro --help`，能看到版本头与命令列表。
3. 获取本仓库并进入目录：
   ```bash
   git clone https://github.com/cdh66666/lev-orb && cd lev-orb
   ```
4. 核心流程无需 pip 安装任何依赖（纯标准库）；仅重拼评审图/分区示意图需要 Pillow（已附带成品 PNG，可跳过）。

## 运行命令与预期结果

在仓库根目录（`lev-orb/`）依次执行（`<sid>` 为 `lceda-pro session list` 里打开本工程的存活会话）：

| 命令 | 作用 | 预期输出（本次实测） |
|---|---|---|
| `python workflow/levorb.py setup` | 重置原理图并按 spec 建 4 个命名图页 | 返回 `schName=底座原理图`，4 页：01-电源与接口 / 02-主控MCU / 03-线圈驱动 / 04-霍尔传感 |
| `python workflow/levorb.py build` | **原理图主流程**：查库 → 按 `layout.py` 分块放置 64 件 → 块内直连走线 / 电源符号 / 跨块网络标签 → 17 个 NC → 导出网表 | `components=64, wires=150, gnd=59, pwr=23, labels=69, nc=17, attrs=64, netlist_len=201433, netlist_consistent=true, mismatches=0`（约 3–4 分钟） |
| `python workflow/levorb.py erc` | 跑原理图 ERC（strict，error 与 warn 都算） | `count=0`，写入 `hardware/build/erc_report.json` |
| `python workflow/levorb.py preview` | 导出 4 页 PNG 到 `hardware/build/preview/` | `page1.png … page4.png` 生成 |
| `python workflow/pcb_layout.py` | **PCB 布局校验 + 计划**：mm 规格 → mil 计划，查板内/碰撞/孔/禁布区/禁止文字压盖 | `ok=true, errors=[], n_components=64, n_texts=19, outline_points=129` → `hardware/build/pcb_plan.json` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_apply_layout.js --args '{"plan": …}'` | 把 `pcb_plan.json` 幂等下发到 PCB1（移动 64 件 + Ø100 板框 + 4 孔 + 2 禁布区 + 19 丝印）并保存 | `steps=[moved 64 components, cleaned N old furniture primitives, outline created (128 segments), mounting holes created: 4, keepouts created: 2, texts created: 19], save=true, nComp=64` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_route_start.js --args '{"pcbUuid":"23647d4da74b588c"}'` | 启动编辑器内置**自动布线**异步作业 | 返回 `jobId`（本次 `autoroute-1`） |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_route_poll.js --args '{"jobId":"autoroute-1"}'` | 轮询布线作业进度 | 本次 16:49:39 启动 → 17:11:22 `{state:"completed", progress:100}`（约 21.7 分钟），日志 1324 条，`routabitity=100%`；完成后铜即提交，`pcb_Document.save()` 落盘 `PCB1.epcb2` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_pour.js --args '{"pcbUuid":"23647d4da74b588c","net":"GND","layers":[1,2],"outlinePoints":<plan.outline.points>,"width":8}'` | 顶层 + 底层 GND 实心覆铜并 `rebuildAllCopperRegions()` | `removed=0, created=[GND_POUR_L1, GND_POUR_L2], rebuild≈917ms, save=true, pours=2` |
| `python workflow/pcb_verify.py --session <sid>` | 回读编辑器：布局 / 走线 / 过孔 / 覆铜 / DRC，写报告 | `components: 64 \| pads: 239 \| pads_with_net: 222 \| nets: 45 \| mismatches: 0` → `outline_ok=True holes_ok=True keepout_ok=True labels_ok=True` → `route: lines=832 {'1': 628, '2': 204} vias=105 nets_with_copper=45/45 pours=2 \| DRC total=0 state=passed`，`VERIFY OK` |
| `python workflow/pcb_export.py --session <sid>` | 导出 8 份制造文件到 `hardware/build/manufacturing/` | `gerber_*.zip`(1,115,891B) / `bom_*.xlsx`(9,059B) / `bom_*-csv.csv`(4,796B) / `pnp_*-cpl.csv`(26,156B) / `dxf_*.dxf`(2,958,141B) / `pdf_*.pdf`(1,403,979B) / `pinfo_*.txt`(728B) / `ipc356_*.356a`(45,234B)，`EXPORT OK` |
| `python workflow/pcb_capture.py --session <sid> --prefix pcb_compact` | 编辑器渲染全板 + 6 分区截图 | `preview/pcb_compact_full.png` + `power/hall/north/south/mcu/io` 共 7 张 1109×914 |
| `python workflow/pcb_review.py` | 把 7 张真实渲染截图拼成评审图（需 Pillow） | `hardware/build/preview/pcb_layout_review.png`（1600×3408） |
| `python workflow/pcb_floorplan.py` | 由规格数据画功能分区示意图（需 Pillow） | `hardware/build/preview/pcb_floorplan.png`（1600×1600） |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_drc.js --args '{"pcbUuid":"23647d4da74b588c"}'` | 单独跑 PCB DRC | `{total:0, state:"passed", hist:{}}`（布线前为 228 条） |
| `python tests/run_all.py` | 跑全部 5 个测试 | `5/5 passed` |

> `build` 会先调用 `setup` 重置当前工程的原理图；`build`/`erc`/`preview` 若发现没有存活的 CLI 会话，会用
> `lceda-pro open --path … --headless true` 自行打开工程（无界面）。也可以在专业版里手动打开工程后运行。

### 5 个测试案例（≥3 个的要求）

| 测试 | 验证什么 | 命令 | 预期结果 |
|---|---|---|---|
| `test_01_toolchain.py` | 客户端存在且版本 ≥4.1.70；`mode query` 合法 | `python tests/test_01_toolchain.py` | 打印客户端版本与运行模式，`PASS test_01_toolchain` |
| `test_02_project_files.py` | `.eprj3` 文件夹工程存在、4 页非空 `.esch2`、网表 64 个唯一位号且与 spec 一致 | `python tests/test_02_project_files.py` | `components: 64 \| unique designators OK`，`PASS` |
| `test_03_netlist_contract.py` | 231 个引脚逐脚等于 spec 网络（大小写不敏感）；17 个 NC 脚确实悬空；关键链路抽样（PWM/DIR、IPROPI、CPH/CPL、霍尔 RC、灯环、USB、CC、电源轨成员数） | `python tests/test_03_netlist_contract.py` | `pins checked: 231`、`nets: 46 \| spot checks OK`，`PASS` |
| `test_04_erc_clean.py` | 通过工作流跑 ERC 并核对 `erc_report.json` 的 `count==0`（需本机客户端，属集成测试） | `python tests/test_04_erc_clean.py` | `ERC violations: 0 \| consistent: True`，`PASS` |
| `test_05_pcb_layout.py` | 布局契约（纯数据）：64 位号=网表；旋转后全包围盒在 R50（Ø100）板内、0 碰撞（0.05mm 间隙）、不碰安装孔；4×Ø3.2 非金属化孔在 R45.5；顶/底天线禁布区规则 `[5,6,7]` 只允许 U1 自身；19 条丝印标签不压器件/孔/彼此/板边；`pcb_plan.json` 与 mm 规格 ×39.3701 一致且为闭合 128 边形 | `python tests/test_05_pcb_layout.py` | `components: 64 \| outline: R50mm / 128 seg \| holes: 4x NPTH 3.2mm @R45.5 \| keepouts: 2 \| labels: 19 \| collisions: 0`，`PASS` |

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
6. **PCB 布局**：`pcb_layout.py` 把 mm 规格转 mil 计划并本地校验（碰撞 / 余量 / 孔 / 禁布区 / 文字压盖）→ `pcb_apply_layout.js` 幂等下发（先删旧家具：层 11 旧板框、全部 Region、所有 MH 焊盘、层 3/4 全部丝印，再重建）→ `save()`。
7. **布线**：`pcb_route_start.js` 调编辑器内置 `startAutoRouting` 异步作业（约 21.7 分钟，进度 1→100）；完成时铜提交进文档 → `save()`。
8. **覆铜**：`pcb_pour.js` 删旧覆铜 → 用板框多边形在层 1/2 各建 `GND_POUR_L1/L2` 实心覆铜 → `rebuildAllCopperRegions()` → `save()`。
9. **核对与导出**：`pcb_verify.py` 回读状态、走线、过孔、覆铜与 DRC 并逐件对照计划写报告；`pcb_export.py` 导出 8 份制造文件；`pcb_capture.py` + `pcb_review.py` 出评审图。

## 设计要点（详见 docs/01）

- **电源**：DC-005-A200 12V → D1 B340A 防反接 → `+12V`；LM2596S-5.0/NOPB + L1 100uH（CXP1250-101M-HG(100UH)，3.2A/饱和 4.5A）→ `+5V`（灯环/TSOP）；AMS1117-3.3 → `+3V3`；USB-C（TYPE-C-31-M-12）VBUS 经 D3 并入 `+5V`。
- **双轴线圈驱动**：2× DRV8876PWPR，PMODE=GND（PH/EN 模式：EN/IN1=PWM、PH/IN2=DIR），IMODE=GND（固定关断时间恒流斩波），VREF=3V3，RIPROPI=300Ω → **I_TRIP=2.42A**，采样 1.365 V/A 进 ADC；线圈端子 J2/J3 = KF301-5.0-2P。
- **主控**：ESP32-S3-WROOM-1-N16R8；所有 ADC 信号在 ADC1（IO1/IO2 电流，IO3/IO8/IO9 三轴霍尔），避开 ADC2 与 Wi-Fi 冲突；IO35–37（八线 PSRAM）等 15 个脚打 NC，再加 USB-C J4 的 SBU1/SBU2 共 **17 个 NC**。
- **同步与交互**：TSOP38238 → IO14（PPS_SYNC）；IO21 经 330Ω（R4）驱动灯环座 J5（HX-XH2.54-3PZZ）；RESET/BOOT/USER 三键 SW1–SW3（TS-1187A-B-F-B）；调试座 J6（HX-XH2.54-4PZZ）。
- **器件可得性**：27 种料号 / 64 位号全部核验立创商城国内现货、带封装与 3D 模型，明细见 [`docs/06`](docs/06-器件选型与立创商城库存核验.md)。
- **PCB（紧凑 Ø100mm）**：**圆形 Ø100mm / R50mm 2 层板**（128 段闭合板框，1.6mm，板框内常规打样价位）；**4×Ø3.2 非金属化安装孔**在 R45.5 的 45°/135°/225°/315°；**U1 天线禁布区**（顶/底两层，x24.5–46.0 / y9.5–19.0mm，规则 5/6/7 禁走线/填充/覆铜）；分区：左弧电源（DC 座→B340A→C1→LM2596S + 续流/100µH → C4 → AMS1117-3.3）· 板心霍尔簇（U6/Z 原点、U4/X 东 23mm、U5/Y 北 23mm，各自 RC 贴脚）· 北区 Y 驱动（U3+自举/VM 退耦 → J3 Y 线圈端子；J5 灯环座 + U9 红外 + R4）· 南区 X 驱动（U2 镜像 → J2 X 线圈端子）· 东区主控（U1 ESP32-S3 天线朝北 + 去耦；J4 USB-C、J6 UART0、SW1–SW3）；**自动布线 832 段 + 105 过孔，双面 GND 实心覆铜，DRC 0**；详见 `docs/01` §6.1 与 `hardware/build/pcb_layout_report.json`、`pcb_route_report.json`。

## 限制（如实说明）

- **自动布线结果建议人工复核**：编辑器内置 auto-router 已 100% 布通且 DRC 0，但电源/线圈大电流路径、USB-C 差分对（DP/DN）与地过孔缝合建议投板前在专业版里目检/加粗；本仓库的 DRC 是编辑器规则检查，不等同于嘉立创 DFM 工厂审核。
- 自动布线作业本身耗时约 21.7 分钟（工具内部启发式，非本仓库代码），期间 `pcb_route_poll.js` 只轮询进度；完成后务必 `pcb_Document.save()`，否则铜只在内存里。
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
- 本轮实测日志（DeepSeek）：[`docs/records/2026-12-16_pcb_compact_route_test_run.txt`](docs/records/2026-12-16_pcb_compact_route_test_run.txt)
- Google Gemini 独立验收日志：[`docs/records/2026-12-16_gemini_test_run.txt`](docs/records/2026-12-16_gemini_test_run.txt)
