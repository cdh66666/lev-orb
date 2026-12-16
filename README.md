# lev-orb 底座控制板 · AI 驱动的硬件开发工作流

`#嘉立创EDA AI生态热身赛`

> 用 AI Agent 驱动 **嘉立创EDA专业版 CLI**，把一份**规格 JSON**（器件清单 + 逐脚网络表）从零落成可编辑的原生 `.eprj3` 工程（4 页原理图 + 底座板 PCB 布局），再用导出的**网表**与**电气规则检查（ERC）**反过来证明它是对的。
>
> 这是 **lev-orb「浮光球」**——磁悬浮 + 自转 + POV 体积成像球——B 方案里的**底座控制板**（电源 / 双轴线圈驱动 / 主控 / 灯环接口 / 红外同步）。效果图见 `assets/`。

**当前状态（2026-12-16）**：① 原理图阶段已完成并可一键复现（64 器件 · 231 脚 · 46 网络 · 4 页 · ERC 0 违规）；② **27 种料号（64 位号）全部为立创商城核验日在售现货、带封装与库内 3D 模型**（见 [`docs/06-器件选型与立创商城库存核验.md`](docs/06-器件选型与立创商城库存核验.md)）；③ **底座板 PCB 布局已完成**——Ø160mm 圆形 2 层板，64 个封装全部落位（239 焊盘 / 45 网络）、4×Ø3.2 非金属化安装孔、顶底两层 U1 天线禁布区、18 条横排区块丝印，编辑器回读 0 偏差（见 [`hardware/build/preview/pcb_layout_review.png`](hardware/build/preview/pcb_layout_review.png) 与 `pcb_layout_report.json`）；**布线、覆铜、DRC、Gerber/BOM/坐标文件、转子板、打样实测尚未开始**（按约定：布局由用户确认「满意」后再布线）。当前 `5/5` 测试通过。逐项状态见 [`docs/02-验收表.md`](docs/02-验收表.md)。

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
│  └─ records/2026-12-15_test_run.txt、2026-12-15_schematic_redraw_test_run.txt、2026-12-16_bom_swap_test_run.txt、2026-12-16_pcb_placement_test_run.txt
├─ hardware/
│  ├─ spec/lev-orb-base.json      ★ 原理图规格：64 器件 + 逐脚网络表 + NC 表
│  ├─ spec/lev-orb-base-pcb.json  ★ PCB 布局规格（mm）：板框/安装孔/禁布区/64 位号/18 丝印
│  ├─ lev-orb-base/               ★ 嘉立创EDA原生工程（.eprj3，4 页原理图 + PCB1.epcb2 布局）
│  └─ build/                      流水线产物：网表、ERC 报告、pcb_plan.json、pcb_layout_report.json、预览 PNG、状态文件
├─ workflow/
│  ├─ levorb.py                   原理图驱动（setup / build / netlist / erc / preview / doctor）
│  ├─ pcb_layout.py               PCB 布局规格 mm→mil 计划 + 本地几何校验
│  ├─ pcb_review.py               把真实渲染截图拼成布局评审图（需 Pillow，可选）
│  └─ js/*.js                     通过 `lceda-pro invoke` 执行的编辑器脚本（含 pcb_apply_layout / pcb_status / pcb_export_png / pcb_geom）
└─ tests/
   ├─ test_01_toolchain.py        工具链门禁
   ├─ test_02_project_files.py    工程文件与器件数
   ├─ test_03_netlist_contract.py 231 脚网表契约
   ├─ test_04_erc_clean.py        ERC 清零（集成测试）
   ├─ test_05_pcb_layout.py       PCB 布局契约（64 位号 / 板内 / 0 碰撞 / 孔 / 禁布区 / 丝印 / mil 计划）
   └─ run_all.py                  一键全跑
```

## 环境要求

| 项 | 要求 | 本次实测 |
|---|---|---|
| 嘉立创EDA专业版（桌面客户端） | ≥ 4.1.70，且 `lceda-pro` 在 PATH 上 | 4.1.126，`HALF_OFFLINE` 模式 |
| Python | 3.10+（核心流程仅标准库；`pcb_review.py` 拼评审图需 Pillow，可选） | 3.13 |
| 操作系统 | Windows（本次）；其他系统按客户端支持情况未测 | win32 |
| 网络 | 首次查库/放置器件需要本地器件库缓存（客户端自带） | 本机可用 |

安装步骤：
1. 安装并登录 **嘉立创EDA专业版**（官网 lceda.cn 下载；已装可跳过）。
2. 确认 CLI 可用：终端执行 `lceda-pro --help`，能看到版本头与命令列表。
3. 获取本仓库并进入目录：
   ```bash
   git clone https://github.com/cdh66666/lev-orb && cd lev-orb
   ```
4. 核心流程无需 pip 安装任何依赖（纯标准库）；仅 `pcb_review.py` 重拼评审图需要 Pillow（已附带成品 PNG，可跳过）。

## 运行命令与预期结果

在仓库根目录（`lev-orb/`）依次执行：

| 命令 | 作用 | 预期输出（本次实测） |
|---|---|---|
| `python workflow/levorb.py setup` | 重置原理图并按 spec 建 4 个命名图页 | 返回 `schName=底座原理图`，4 页：01-电源与接口 / 02-主控MCU / 03-线圈驱动 / 04-霍尔传感 |
| `python workflow/levorb.py build` | **主流程**：查库 → 按 `layout.py` 分块放置 64 件 → 块内直连走线 / 电源符号 / 跨块网络标签 → 17 个 NC 标记 → 导出网表 | `components=64, wires=150, gnd=59, pwr=23, labels=69, nc=17, attrs=64, netlist_len=201433, netlist_consistent=true, mismatches=0`（约 3–4 分钟） |
| `python workflow/levorb.py erc` | 跑原理图 ERC（strict，error 与 warn 都算） | `count=0`，写入 `hardware/build/erc_report.json` |
| `python workflow/levorb.py preview` | 导出 4 页 PNG 到 `hardware/build/preview/` | `page1.png … page4.png` 生成 |
| `python workflow/pcb_layout.py` | **PCB 布局校验 + 计划**：mm 规格 → mil 计划，查板内/碰撞/孔/禁布区/丝印压盖 | `ok=true, errors=[], n_components=64, n_texts=18, outline_points=129` → `hardware/build/pcb_plan.json` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_apply_layout.js --args '{"plan": …}'` | 把 `pcb_plan.json` 幂等下发到 PCB1（移动 64 件 + 板框 + 4 孔 + 2 禁布区 + 18 丝印）并保存 | `steps=[moved 64 components, cleaned N old furniture primitives, outline created (128 segments), mounting holes created: 4, keepouts created: 2, texts created: 18], save=true, nComp=64` |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_status.js --args '{"pcbUuid":"23647d4da74b588c"}'` | 回读 PCB 状态核对布局 | 64 器件坐标/旋转 0 偏差、239 焊盘、45 网络、板框 1、孔 4、禁布区 2（层 1/2）、丝印 18 |
| `lceda-pro invoke --session <sid> --code-file workflow/js/pcb_export_png.js --args '{"pcbUuid":"23647d4da74b588c","board":true}'` | 渲染 PCB 画布 PNG（可传 `region:[x0,y0,x1,y1]` mil 局部） | 返回 `b64` PNG；`preview/pcb_layout_*.png` 即由此导出 |
| `python workflow/pcb_review.py` | 把 7 张真实渲染截图拼成评审图（需 Pillow） | `hardware/build/preview/pcb_layout_review.png`（1600×3276） |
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
| `test_05_pcb_layout.py` | 布局契约（纯数据）：64 位号=网表；旋转后全包围盒在 R80 板内、0 碰撞（0.05mm 间隙）、不碰安装孔；4×Ø3.2 非金属化孔在 R73；顶/底天线禁布区只允许 U1 自身；18 条丝印标签不压器件/孔/彼此/板边；`pcb_plan.json` 与 mm 规格 ×39.3701 一致且为闭合 128 边形 | `python tests/test_05_pcb_layout.py` | `components: 64 \| outline: R80mm / 128 seg \| holes: 4x NPTH 3.2mm @R73 \| keepouts: 2 \| labels: 18 \| collisions: 0`，`PASS` |

## 工作流是怎么工作的

1. **输入**：`hardware/spec/lev-orb-base.json`——`parts`（位号、库内器件精确名、所属页）、`nets`（`位号 → {引脚号: 网络名}`）、`nc`（无连接引脚）。
2. **`setup`**：删除旧原理图 → 新建并命名「底座原理图」→ 建 4 个图页并命名（`dmt_Schematic.*`）。
3. **`build`**：
   - 用 `lib_Device.search(精确名)` 定位器件，`sch_SourcePrimitiveComponent.add` 逐件放置（坐标来自 `workflow/layout.py` 的 4 页手绘布局：功能块加细线框 + 标题，坐标统一吸附 5 单位栅格）；
   - `sch_SourcePin.getGeometry` 读每颗引脚的实际坐标与外形包围盒；对照 spec 做**完整性校验**（不许有“既没网络又没标 NC”的脚）；
   - 按人类工程师风格连线：块内同一网络的多个引脚串成**一条折线**（`sch_SourcePrimitiveWire.add({line})` 不写 net 名，画布上不出现压线的蓝色网名）；电源用 `addNetFlag`（GND / +12V / +5V / +3V3）；仅跨块 / 跨页信号用 `addNetLabel` 贴标签；NC 脚调用 `sch_SourcePin.setNoConnect`；
   - 每个器件隐藏长 `Name` 属性（`updateAttribute`），只保留位号；块说明文字 / 设计说明用 `sch_SourcePrimitiveText.add`；
   - 打开全部图页确保读模型一致后，`sch_Netlist.getNetlist('JLCEDA')` 导出网表 → `hardware/build/netlist_jlceda.json`；两次导出逐脚对照 spec，任何不一致即构建失败。
4. **`erc`**：`sch_Drc.check(true, false, true)`，列出全部违规并落盘。EDA 的 `NETOBJECTONGRID` 规则按 **5 单位栅格**检查所有网络对象（导线顶点、电源符号、器件锚点）；首轮 299 条、改画直连折线后又出现 200 条，均由坐标吸附 5 单位栅格后清零。
5. **`preview`**：`sch_ManufactureData.getPngFile` 导出 4 页 PNG（解 zip 存盘）。

## 设计要点（详见 docs/01）

- **电源**：DC-005-A200 12V → D1 B340A 防反接 → `+12V`；LM2596S-5.0/NOPB + L1 100uH（CXP1250-101M-HG(100UH)，3.2A/饱和 4.5A）→ `+5V`（灯环/TSOP）；AMS1117-3.3 → `+3V3`；USB-C（TYPE-C-31-M-12）VBUS 经 D3 并入 `+5V`。
- **双轴线圈驱动**：2× DRV8876PWPR，PMODE=GND（PH/EN 模式：EN/IN1=PWM、PH/IN2=DIR），IMODE=GND（固定关断时间恒流斩波），VREF=3V3，RIPROPI=300Ω → **I_TRIP=2.42A**，采样 1.365 V/A 进 ADC；线圈端子 J2/J3 = KF301-5.0-2P。
- **主控**：ESP32-S3-WROOM-1-N16R8；所有 ADC 信号在 ADC1（IO1/IO2 电流，IO3/IO8/IO9 三轴霍尔），避开 ADC2 与 Wi-Fi 冲突；IO35–37（八线 PSRAM）等 15 个脚打 NC，再加 USB-C J4 的 SBU1/SBU2 共 **17 个 NC**。
- **同步与交互**：TSOP38238 → IO14（PPS_SYNC）；IO21 经 330Ω（R4）驱动灯环座 J5（HX-XH2.54-3PZZ）；RESET/BOOT/USER 三键 SW1–SW3（TS-1187A-B-F-B，按内部 1-2/3-4 常通组接法）；调试座 J6（HX-XH2.54-4PZZ）。
- **器件可得性**：27 种料号 / 64 位号全部核验立创商城国内现货、带封装与 3D 模型，明细见 [`docs/06`](docs/06-器件选型与立创商城库存核验.md)。
- **PCB 布局（布线前 v1）**：**Ø160mm 圆形 2 层板**（R80，128 段闭合板框，1.6mm）；**4×Ø3.2 非金属化安装孔**在 R73 的 45°/135°/225°/315°；**U1 天线禁布区**（顶/底两层，x64.5–73.5 / y−4.5–16.5mm，禁器件/导线/填充/覆铜）；分区：左弧电源（DC 座→LM2596→AMS1117）· 板心霍尔簇（U6/Z 原点、U4/X 东 23mm、U5/Y 北 23mm）· 北区 Y 驱动 + J3 线圈端子 + J5 灯环座 + U9 红外 · 南区 X 驱动 + J2 线圈端子 · 东区 ESP32-S3（天线朝外）+ USB-C J4 + UART J6 + RESET/BOOT/USER 三键。板框/孔/禁布区/丝印全部由脚本下发，`pcb_status.js` 回读 0 偏差；详见 `docs/01` §6.1 与 `hardware/build/pcb_layout_report.json`。

## 限制（如实说明）

- **布局完成、尚未布线**：底座板 64 件已落位并保存到 `PCB1.epcb2`（仅飞线预览，蓝线不是走线）；布线、覆铜、PCB DRC、Gerber/BOM/坐标文件、转子 POV 板、打样与悬浮实测均未开始（等布局确认后继续）。
- 封装库自带位号丝印随器件旋转（180°/270° 倒置或竖排），无公开 API 单独改写；块标签为横排且不压焊盘。
- 禁布区名称不落盘（`PCB_PrimitiveRegion.create` 的 regionName 读回为 undefined），`pcb_apply_layout.js` 采用「全删旧区域再重建 2 个」保证幂等；回读按图层/规则核对（层 1/2，规则 `2,6,5,7`）。
- 无头 CLI 下 `sch_ManufactureData.getBomFile` 抛内部错误（`reading 'uuid'`），本仓库暂未产出 BOM 文件；网表里带 LCSC 料号可用于汇总。
- `+5V` 输出电容 C4 已换为 220uF/16V（ERA16V220M6X11）；USB VBUS 经二极管 D3 直接并入 5V（量产建议换理想二极管/负载开关）。
- L1 新料 `CXP1250-101M-HG(100UH)`（C7461742）核验日国内现货 148 只、成交少但非预售（打样足够，批量需留意补货）；DRV5055Z3QDBZT（C3715873）成交数未公开，国内页现货 2,560。
- 原理图为人类工程师风格（分块框+标题、块内实线直连、电源符号、仅跨块/跨页用网络标签），4 页 PNG 见 `hardware/build/preview/`；网表逐脚与连通性可精确核对。

## 文档索引

- 赛事要点与报名清单：[`docs/00-比赛要点与报名清单.md`](docs/00-比赛要点与报名清单.md)
- 硬件方案与引脚分配：[`docs/01-硬件方案与引脚分配.md`](docs/01-硬件方案与引脚分配.md)
- **目标验收表**：[`docs/02-验收表.md`](docs/02-验收表.md)
- 模型运行记录：[`docs/03-模型运行记录.md`](docs/03-模型运行记录.md)
- 开发记录：[`docs/04-开发记录.md`](docs/04-开发记录.md)
- 演示视频脚本：[`docs/05-演示视频脚本.md`](docs/05-演示视频脚本.md)
