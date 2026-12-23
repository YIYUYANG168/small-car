# AEAI 地面小车 · 地面站遥控系统

> AEAI 具身智能部 · 无人机方向嵌入式软件组 · 终轮考核项目
> STM32F103RCT6 两轮差速小车 + PyQt5 雷达地面站

## 项目结构

```
AEAI-final-assessment/
├── firmware/User/         STM32 固件源码（Keil MDK，标准外设库 SPL）
│   ├── robot.h            引脚与整车参数（换车只改这里）
│   ├── main.c             主循环 / 命令处理 / 10ms 控制 / 50ms 遥测
│   ├── motor.c/.h         TB6612 PWM + 方向 + STBY(PB12)
│   ├── encoder.c/.h       TIM2/TIM4 编码器计数
│   ├── mpu6050.c/.h       软件 I2C 直读寄存器（不用 DMP）、零偏校准、航向积分
│   ├── odom.c/.h          里程计 + 中点积分
│   ├── pid.c/.h           位置式 PID（积分限幅）
│   ├── ctrl.c/.h          IDLE/GOTO/VELOCITY 状态机与双环控制
│   ├── protocol.c/.h      0xAA55 帧编解码 + CRC16/MODBUS
│   ├── comm.c/.h          USART1 中断接收 + 帧队列
│   ├── delay.c/.h         SysTick 1ms
│   ├── led.c/.h           PC13 心跳
│   └── stm32f10x_conf.h   SPL 头文件汇总配置
├── firmware/Libraries/    STM32F10x SPL V3.5.0 + CMSIS + 启动文件（已内置）
├── firmware/STM32F103RC.sct    链接脚本（256KB Flash / 48KB RAM）
├── firmware/build_armclang.sh  命令行构建脚本（Arm Compiler 6.21）
├── firmware/AEAI_Robot.uvprojx  Keil µVision 工程（STM32F103RC，AC6.21，已建好）
├── firmware/AEAI_Robot.uvoptx   调试器/展开状态（已设 ST-Link Debugger）
├── firmware/tools/gen_keil_project.py  工程生成脚本
├── firmware/build_keil/        Keil 构建产物（.axf/.hex/.map）
├── groundstation/         地面站（Python 3 + PyQt5 + pyserial）
│   ├── main.py            主窗口：雷达 + 遥测 + 控制 + CSV 录制
│   ├── radar.py           雷达轨迹控件（QPainter 自绘）
│   ├── serial_worker.py   串口线程、收发帧
│   ├── protocol.py        与固件一致的协议实现
│   ├── config.py          串口/波特率/量程
│   ├── app.ico            应用图标（窗口与桌面快捷方式共用）
│   └── requirements.txt
├── serial_assistant/       简易串口助手（PyQt5 + pyserial，复用 groundstation/.venv）
│   ├── main.py             串口收发 / HEX / 日志 / HC-05 AT 快捷指令
│   ├── 启动串口助手.bat    双击启动（本机桌面与开始菜单也已建「串口助手」快捷方式）
│   ├── app.ico             应用图标
│   └── test_serial_assistant.py  自测（loop:// 回环，无需硬件）
├── docs/
│   ├── 方案.md            完整方案、运动学、控制结构、调参步骤
│   ├── 接线图.md          逐引脚接线表与上电检查清单
│   ├── 蓝牙配对.md        单个 HC-05 + 电脑蓝牙配对、AT 设置与地面站连接
│   ├── serial_assistant_preview.png  串口助手界面预览
│   └── wiring.svg         接线框图
└── downloads/             Keil MDK 安装包与驱动下载（自用，可 gitignore）
```

## 提交到 GitHub

- 仓库只提交代码、工程和文档（`README.md`、`docs/`、`firmware/`、`groundstation/`，含预编译的 `hex/bin`）。`.gitignore` 已排除：`downloads/`（约 2 GB 安装包/驱动，有版权且太大）、`groundstation/.venv/`（约 163 MB）、`__pycache__`、Keil 编译中间产物、`*.uvguix.*` 窗口布局（含本机用户名）。
- 本机已执行 `git init -b main` 并暂存文件（129 个文件，约 2.43 MB）。配好 Git 用户名/邮箱并建好空的 GitHub 仓库后：
  ```bash
  git config user.name "你的GitHub用户名"
  git config user.email "你的GitHub邮箱"
  git commit -m "AEAI final assessment: STM32 car firmware + PyQt ground station"
  git remote add origin https://github.com/<你的GitHub用户名>/<仓库名>.git
  git push -u origin main
  ```
- GitHub 上新建仓库选 **Public**、不要勾选 Add a README/.gitignore/License（空仓库才好直接 push）。若 `git push` 提示登录，浏览器里登录 GitHub 授权即可（或把 `origin` 换成带 Personal Access Token 的 HTTPS 地址）。
- 验证视频：录好后压成 720p H.264 的 MP4（建议 < 50 MB；GitHub 单文件硬上限 100 MB），放 `docs/demo/` 并在 README 里加链接。视频内容要让评委同时看到**真实小车、验证过程和地面站数据/轨迹**。
- 最后把仓库 URL 发邮件到 `3412142826@qq.com`（任务书要求），邮件里可附一句 commit 号或视频链接。

## 硬件清单

| 类别 | 型号 | 数量 |
| --- | --- | --- |
| 控制板 | STM32F103RCT6 最小系统板 | 1 |
| 电机 | JGB520-333rpm（带 AB 相编码器） | 2 |
| 驱动 | TB6612FNG 双路模块 | 1 |
| 底盘 | 两轮差速底盘 + 65mm 轮×2 + 万向轮 | 1 |
| 姿态 | MPU6050 (GY-521) | 1 |
| 无线 | HC-05 蓝牙模块 | 1（车上从机；电脑内置蓝牙作主端，见 [docs/蓝牙配对.md](docs/蓝牙配对.md)） |
| 下载 | CH340 USB 转串口 | 1 |
| 供电 | 12V 锂电池 + LM2596 5V 降压 | 1 套 |
| 其他 | 杜邦线、电容 220uF、扎带 | 若干 |

接线详见 [docs/接线图.md](docs/接线图.md) 与 [docs/wiring.svg](docs/wiring.svg)。

## 固件编译（Keil MDK）

本仓库已内置 STM32F10x 标准外设库 SPL V3.5.0（`firmware/Libraries/`，含 CMSIS、启动文件 `startup_stm32f10x_hd.s`、`system_stm32f10x.c`）与链接脚本 `firmware/STM32F103RC.sct`，无需再单独找 SPL。

### 方式一：命令行一键编译（已实测通过）

```bash
bash firmware/build_armclang.sh
```

脚本调用 `D:\Keil_v5` 里的 Arm Compiler 6.21（armclang / armasm / armlink / fromelf），产物在 `firmware/build_armclang/`：`firmware.axf`、`firmware.hex`、`firmware.bin`。实测：0 Error，ROM 15,540 B，RAM 2,128 B（初始 SP=0x20000850，向量表在 0x08000000）。

> Keil 默认在 `D:\Keil_v5`（已从 C 盘迁到 D 盘）。装在别处时：`KEIL=/d/你的Keil目录 bash firmware/build_armclang.sh`。脚本已自动设置绿色版需要的 `ARM_TOOL_VARIANT=mdk_lite`、`ARM_PRODUCT_PATH`、`ARM_PRODUCT_DEF`（后两者跟随 `KEIL` 自动换算）。

### 方式二：µVision 图形界面工程（工程已建好，已实测）

工程文件是 `firmware/AEAI_Robot.uvprojx`，直接双击就会用 µVision 打开（已给本机当前 Windows 用户写入 `.uvprojx → D:\Keil_v5\UV4\UV4.exe` 的默认关联，实测双击等价方式能打开并显示工程路径；若换 Windows 用户或重装系统，右键文件 → 打开方式 → 选择 `D:\Keil_v5\UV4\UV4.exe` 即可）。需 Keil MDK 5.39 + DFP 2.4.1；本机 `D:\Keil_v5` 已装好。目标 `STM32F103RC` / Arm Compiler 6.21（AC6），75 个文件已分三组加入：

- `User`：11 个 `.c` + 头文件（全部业务代码）
- `CMSIS`：`startup_stm32f10x_hd.s`、`system_stm32f10x.c` 及相关头文件（`core_cm3.c` 只列出、不参与编译，AC6 不支持它的老式内联汇编）
- `StdPeriph_Driver`：SPL 全部 23 个 `.c` + 头文件

1. 打开工程后按 **F7** 编译（或工具栏 Build），输出在 `firmware/build_keil/`：
   ```
   Program Size: Code=12972 RO-data=404 RW-data=12 ZI-data=1508
   ".\build_keil\AEAI_Robot.axf" - 0 Error(s), 0 Warning(s).
   ```
   即约 13.3 KB Flash、1.5 KB RAM（在 MDK-Lite 32 KB 限制内），生成 `AEAI_Robot.axf`、`AEAI_Robot.hex`（37,716 B）、`AEAI_Robot.map`。工程默认勾选 MicroLIB（命令行脚本不勾，两种 hex 都能烧）。
2. 工程已配好：Define `USE_STDPERIPH_DRIVER,STM32F10X_HD`、Include Paths、Scatter File `STM32F103RC.sct`、Create HEX File、输出目录 `build_keil\`；`Debug` 页的调试器已写为 **ST-Link Debugger**（`STLink\ST-LINKIII-KEIL_SWO.dll`）。
3. 烧录（二选一）：
   - **ST-Link（SWD，工程已预选）**：SWDIO→PA13、SWCLK→PA14、GND→GND、3.3V→3.3V（NRST 可选）。Options for Target → Debug → Settings → Port 选 `SW`；Flash Download 页应带 `STM32F10x` 算法（0x08000000，大小 512 KB；F103RC 的 256 KB 在前半段，足够烧本工程）。点工具栏 **LOAD（F8）** 下载后复位运行。若换了别的探针或提示找不到设备：Debug → Settings 里在 ST-Link 适配器列表中选中你的 Serial No. 即可。
   - **串口 ISP（CH340 + FlyMcu）**：BOOT0=1 接 3.3V、BOOT1=0 → 复位 → FlyMcu 选 `firmware/build_keil/AEAI_Robot.hex` 烧录 → BOOT0 恢复 0 → 复位。接线见 [docs/接线图.md](docs/接线图.md)。
4. 工程由 `firmware/tools/gen_keil_project.py` 生成（从 CMSIS 5.9.0 的 AC6 例程模板改成 STM32F103RC 的器件、存储器、头文件、启动文件和 SPL）。以后增减源文件可直接在 Keil 里改，或改脚本重跑；`AEAI_Robot.uvoptx` 保存调试器与展开状态，`AEAI_Robot.uvguix.Lenovo` 只是窗口布局（可删，Keil 自动重建）。

> 实测记录（2026-12-20，Keil 在 `D:\Keil_v5`）：`UV4.exe -j0 -r AEAI_Robot.uvprojx` 批处理重建通过，0 Error / 0 Warning；GUI 打开工程正常，关闭时 uvoptx/uvguix 自动保存。

### 烧录实测记录（2026-12-21，ST-Link 已接通并烧录成功）

- **识别到的探针**：`STM32 STLink`，`USB\VID_0483&PID_3748`，ST-Link UID `37FF71064E573436AB611343`。插上最初是「其他设备 / 代码 28」；原因是 ST 旧版驱动包签名证书（STMicroelectronics，2022-01-12 签发、2023-01-13 到期）在本机（2026 年）无法通过自动信任链校验（setupapi 报 `0xE0000242 / 0x800b0109`）。将 ST 签名证书加入本机「受信任的发布者」、中间证书加入本机「中级证书颁发机构」后，管理员执行 `pnputil /add-driver stlink_dbg_winusb.inf /install` 成功，设备状态变为 `OK / USBDevice / STM32 STLink`。换一台电脑若也遇到代码 28，可在设备管理器手动更新驱动 → 指向 `D:\Keil_v5\ARM\STLink\USBDriver\stlink_dbg_winusb.inf`，并按同样方法信任 ST 证书；或者直接用下面 `tools/flash_venv` 的 pyocd（不依赖 Keil GUI 对话框）。
- **芯片确认**（pyocd 0.47.0 通过 ST-Link 读寄存器）：`DBGMCU_IDCODE (0xE0042000) = 0x10036414` → DEV_ID=`0x414`（STM32F10x 高密度）、REV_ID=`0x1003`；Flash 容量寄存器 `0x1FFFF7E0 = 0x0100` → **256 KB**；UID=`05DCFF39-37324243-57016436`。与 **STM32F103RCT6**（高密度、256 KB Flash / 48 KB RAM）一致。
- **烧录前备份**：已用 pyocd 把芯片内原固件整片读出到 `downloads/stm32_original_flash_backup.bin`（262,144 B，本地自用不上传）。
- **烧录结果**（按实际硬件 TB6612 适配并重新编译后的最终固件）：`pyocd flash -t stm32f103rc -f 1000000 firmware/build_keil/AEAI_Robot.hex` → 擦除 7 个扇区，写入 14,336 B，`exit=0`；回读 `0x08000000` 起 14,336 B 与 HEX 解析出的 13,392 B 镜像逐字节一致（`VERIFY PASS`），向量表 `SP=0x200005F0`、`Reset=0x08000145`；复位后 `Core 0: Running`。**代码已真实下载进芯片并运行**；电机/传感器/蓝牙等实车功能仍需接好线后逐项验证。
- **2026-12-22 晚：新固件已重烧**（含全局限速 6B VELOCITY / vmax、`drive_wheels` 等比兜底、编码器 CC1E/CC2E 显式使能，Keil `Code=13196 RO-data=404 RW-data=16 ZI-data=1504`）：`pyocd flash -t stm32f103rc -f 1M -e auto firmware/build_keil/AEAI_Robot.hex` → 擦除 7 扇区、编程 14,336 B，`exit=0`；暂停内核后从 `0x08000000` 读回 0x3530（13,616）B，与 HEX 解析出的 13,616 B 镜像逐字节一致（`READBACK True`），向量表 `SP=0x200005F0`、`Reset=0x08000145`，PC=`0x08000F5A`，恢复后 `Core 0: Running`。**新代码已下载进芯片运行**；编码器反馈是否恢复需实车低目标速度验证。
- **TB6612 适配记录（2026-12-21 晚）**：实际电机驱动为 TB6612FNG（非 L298N）。`robot.h`/`motor.c` 新增 `PB12 → STBY` 推挽输出（`motor_init()` 在 PWM 就绪后拉高，之前保持低电平待机），方向/PWM 引脚沿用 PA6/PA7（PWMA/PWMB）、PA4/PA5（AIN1/AIN2）、PB0/PB1（BIN1/BIN2）；Keil 重建 `Code=12972 RO-data=404 RW-data=12 ZI-data=1508`、0 Error/0 Warning，并已重烧上述最终 hex（`VERIFY PASS`）。
- 免开 Keil 的命令行烧录（已配好）：`tools/flash_venv/Scripts/pyocd.exe flash -t stm32f103rc -f 1000000 firmware/build_keil/AEAI_Robot.hex`；查看探针 `tools/flash_venv/Scripts/pyocd.exe list`。

> Keil 位置：绿色版已整体迁到 `D:\Keil_v5`（原 `C:\Keil_v5` 已移除）；若以后要再换目录，需同步改 `D:\Keil_v5\TOOLS.INI` 中 `RTEPATH`、`[ARM] PATH`、`[ARMADS] PATH` 三处为新的 Keil 根目录，并更新快捷方式目标；命令行脚本只需 `KEIL=/新目录`。
> 备份（`downloads/`）：`MDK539_v2.EXE`（CRC 校验通过的 MDK 5.39 安装包，本身就是 zip，可直接解压到 `D:\Keil_v5`）、`Keil.STM32F1xx_DFP.2.4.1.pack`、`CH341SER.EXE`、`TOOLS.INI`（解压后需把 RTEPATH/PATH 三处改成解压目录，或直接使用 `downloads\TOOLS.INI` 里已配好的 D 盘版本）。

## 地面站运行

![地面站界面预览（模拟遥测数据）](docs/groundstation_preview.png)

界面左侧是 3 m 量程的雷达轨迹图（绿线为已走轨迹、黄色三角为小车与航向、红色准星为点击的目标点），右侧是串口连接、遥测数值和控制按钮。上图为模拟遥测渲染的预览（`groundstation/tools/make_preview.py` 生成）。

```bash
cd groundstation
# 首次运行：创建虚拟环境并装依赖（本机已建好 .venv，可直接跳到启动那行）
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
# 国内网络装得慢时可加 -i https://pypi.tuna.tsinghua.edu.cn/simple

# 启动界面
.venv/Scripts/python.exe main.py
```

本机桌面已创建 **「地面站」快捷方式**（`C:\Users\Lenovo\Desktop\地面站.lnk`，目标为 `groundstation\.venv\Scripts\pythonw.exe "…\groundstation\main.py"`，图标 `groundstation\app.ico`），直接双击即可启动；若整个工程移动了目录，需要按新路径重建快捷方式。

1. 本机已把默认串口配成 **COM7（HC-05 蓝牙出站口，115200 8N1）**，打开地面站下拉框会默认选中它并排在最前；确认后点「连接」即可（不用再手动选 COM6/COM8）。换电脑或重新配对后 COM 号可能变化，点「刷新」选择带“蓝牙链接上的标准串行”的传出端口；默认值在 `groundstation/config.py` 的 `SERIAL_PORT`。
   - 本机不要选：`COM6`（CH340 USB 串口，烧录/AT 配置用）、`COM8`（蓝牙传入 Incoming 口）。只有 `COM7` 是绑定到 HC-05 的蓝牙传出/Outgoing 口。
   - 蓝牙配对成功后 Windows 会生成两个口：出站口是电脑主动连 HC-05 用的（地面站用这个），传入口不能主动连接。
2. 雷达实时显示小车位置（mm）、朝向、轨迹；右侧显示 x/y/yaw/v/vL/vR/状态。
3. 鼠标左键点击雷达地图任意位置 → 发送 GOTO，小车前往该点；GOTO 的前进速度和原地/纠偏转向都受「最大速度上限 (mm/s)（全局限速）」约束。
4. 「最大速度上限 (mm/s)（全局限速）」控制**所有运动指令**：GOTO 与下方手动 `v(mm/s)` / `w(deg/s)`。手动 `v` 默认 200；改上限或 `v` 时，`w` 的可调范围自动收缩，保证单轮目标线速度 `|v| + |w|·轮距/2 ≤ 上限`（轮距取 `groundstation/config.py` 的 `TRACK_WIDTH_MM=140`）。该上限是**目标轮速上限**：需要速度闭环（编码器反馈正常）才能实际守住；若编码器没接好、极性反或低速积分饱和，速度环会输出满 PWM，需先排查编码器。
5. 「急停」发 STOP；「复位里程计/航向」发 RESET；也可手动发速度 `v(mm/s)` / `w(deg/s)`。
6. 「开始录制CSV」把遥测保存下来，用于计算直线偏移误差 δ。

无硬件自检（假串口）：`.venv/Scripts/python.exe groundstation/tools/test_serial_worker.py`（验证线程收发 GOTO/VELOCITY/STOP/RESET 帧与遥测解码）；`groundstation/tools/test_speed_limit.py`（验证默认值、上限降低、手动 v/w 联动与 GOTO 上限）。改完代码要关闭旧窗口重新启动地面站才生效。

## 串口助手（电脑没装串口软件时用）

![串口助手界面预览（模拟数据）](docs/serial_assistant_preview.png)

项目自带一个简易串口助手 `serial_assistant/main.py`（PyQt5 + pyserial，直接复用 `groundstation/.venv`）。本机已创建桌面和开始菜单快捷方式「串口助手」；也可以双击 `serial_assistant/启动串口助手.bat`，或命令行启动：

```bash
# 在项目根目录执行
groundstation/.venv/Scripts/python.exe serial_assistant/main.py
```

功能：串口刷新 / 打开关闭（固定 8N1）、波特率 9600~921600、文本或 HEX 发送、文本或 HEX 显示、行尾 CRLF/LF/CR/无、发送历史（↑↓）、发送回显、自动滚动、清空 / 保存日志、RX/TX 字节计数，以及 **HC-05 AT 快捷指令面板**（AT / 设为从机 / 数据波特率 115200 / 配对码 1234 / 改名 / 查询 / 重启，自动固定加 CRLF）。

### 用串口助手配置 HC-05（最常用）

1. CH340 接好 HC-05（CH340 TXD→HC-05 RXD、CH340 RXD→HC-05 TXD 交叉；GND 共地），**按住 HC-05 按键上电，等指示灯变成约 2 秒慢闪一次后继续按住、不要松手**。带板载按键的 ZS-040 模块松开按键后会回到“精简 AT 模式”（`AT` 可能还回 `OK`，但 `AT+UART?` 等很多指令不再回应），所以配置期间要全程按住；如果你的模块是带 `KEY` 引脚而非按键的版本，才把 `KEY` 接 3.3V（ZS-040 板边的 `EN` 是稳压器使能，不要当作 KEY 用）。
2. 打开串口助手 → 点「刷新」→ 串口选 `USB-SERIAL CH340 (COMx)` → 波特率选 **38400** → 点「打开串口」。
3. 点快捷按钮 `AT [测试]`，接收区应显示白色 `OK`（蓝色 `>>> AT\r\n` 只是本机发送回显，可以在界面里取消勾选）。
4. 保持按键按住，先点「查波特率 [AT+UART?]」：应回 `+UART:<当前值>,0,0` 和 `OK`。若当前值不是 115200，再点「数据波特率 115200」`AT+UART=115200,0,0`，回 `OK` 后保持按住再查一次确认。**若发完 AT+UART 后 38400 查不到回应**：部分固件改完波特率后 AT 口也立即变成 115200，保持按键按住、把助手波特率切到 115200 再点「查波特率」；若仍没有，重新按住按键上电后再测。
5. 再依次点「配对码 1234」`AT+PSWD=1234`、「设为从机」`AT+ROLE=0`，每条都应回 `OK`；用「查配对码?」「查角色?」确认生效。若发完某条后灯变快闪/没回应，重新按住按键上电并全程按住再查。
6. 配置正确后松开按键、断电，**不按按键**重新上电进入数据模式（灯快闪）；然后按 [docs/蓝牙配对.md](docs/蓝牙配对.md) 在 Windows 里配对 HC-05，地面站选蓝牙 Outgoing COM 口 115200。

其他说明：

- 文本发送默认行尾 **CRLF**（AT 指令需要 `\r\n`）；HEX 发送请写 `AA 55 01 02` 或 `AA550102`，HEX 模式不追加行尾。
- 同一个 COM 口同一时刻只能被一个程序占用：用串口助手时先关闭地面站（反之亦然）。
- 自测（离屏、不需要硬件，7 项全过，含 `loop://` 虚拟回环文本/HEX/AT 指令收发）：
  ```bash
  cd serial_assistant
  ../groundstation/.venv/Scripts/python.exe test_serial_assistant.py
  ```

## 通信协议（摘要）

串口 115200 8N1。帧：`0xAA 0x55 | LEN | TYPE | SEQ | PAYLOAD | CRC16_L CRC16_H`，CRC16/MODBUS 覆盖 `LEN..PAYLOAD`，多字节小端。

| TYPE | 方向 | 含义 |
| --- | --- | --- |
| 0x01 | 车→PC | 遥测 18B：i32 x, i32 y, i16 yaw(0.01°), i16 v, i16 vL, i16 vR, u8 status, u8 battery |
| 0x02 | PC→车 | GOTO 10B：i32 x_mm, i32 y_mm, i16 vmax_mm_s |
| 0x03 | PC→车 | VELOCITY 4B 或 6B：i16 v_mm_s, i16 w(0.01°/s) [, i16 vmax_mm_s]；6B 时 vmax 为全局限速 50..800（旧固件忽略追加的 vmax 仍兼容） |
| 0x04 | PC→车 | STOP |
| 0x05 | PC→车 | RESET |
| 0x06 | 车→PC | ACK 3B：type, seq, status |

## 验收自测清单

- [ ] 直线行驶：发 GOTO(x=5000,y=0,vmax=300)，用 CSV/卷尺算偏移 δ，要求 δ < 1.0°/5m
- [ ] 调速：不同 vmax 速度变化平滑、可测
- [ ] 转向：GOTO 侧向目标点能原地转向再前进
- [ ] 启停：STOP 立即停、GOTO 到点自动停
- [ ] 遥测：地面站实时显示位置/方位/速度并画出轨迹
- [ ] 点击地图任意点，小车走到对应位置
- [ ] 录屏：数据 + 实车 + 地面站同框
- [ ] GitHub 仓库 URL 发至 3412142826@qq.com

## 注意

- 固件两种方式都已用 Arm Compiler 6.21 编译链接通过：命令行脚本（0 Error，1 条 armasm 过时警告可忽略）与 Keil 工程 `AEAI_Robot.uvprojx`（0 Error / 0 Warning，生成 `firmware/build_keil/AEAI_Robot.hex`）。**真车已验证**：ST-Link 烧录/校验通过、HC-05 遥测约 20 Hz 正常、TB6612 B 通道驱动正常；**速度闭环与编码器反馈仍待实车确认**——架空车轮发手动 `v=100,w=0`，遥测 `vL/vR` 应接近 +100；若轮子飞转但 `vL/vR≈0` 或为负，先查编码器供电、左编码器 PA0/PA1 分压、右编码器 PB6/PB7 接线与相序。电机方向、MPU6050 零偏、轮径/轮距按实车调（见 `docs/方案.md` 调参步骤）。
- 参数（轮径 32.5mm、轮距 140mm）需按实际底盘实测修改 `firmware/User/robot.h` 与地面站 `config.py` 的量程。
