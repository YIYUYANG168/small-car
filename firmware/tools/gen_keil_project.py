# -*- coding: utf-8 -*-
"""生成 Keil MDK 5.39 (AC6.21) 工程 AEAI_Robot.uvprojx。

以 Keil 安装包自带的 AC6 示例工程为 XML 模板（保证节点顺序/字段齐全），
把目标器件、包、编译选项、分组源文件替换为本固件的配置。
只需运行一次；修改源文件后重新运行即可更新文件列表。
"""
import glob
import os
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(
    r"D:\Keil_v5\ARM\PACK\ARM\CMSIS\5.9.0\CMSIS\DSP\Examples\ARM\arm_dotproduct_example",
    "arm_dotproduct_example.uvprojx",
)
OUT = os.path.join(ROOT, "AEAI_Robot.uvprojx")

ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")


def set_text(parent, tag, value):
    el = parent.find(tag)
    if el is None:
        el = ET.SubElement(parent, tag)
    el.text = str(value)
    return el


def win(rel):
    return rel.replace("/", "\\")


def add_group(groups, name, files):
    """files: [(relpath, FileType)]，FileType 1=C 2=Asm 5=Text/Header"""
    g = ET.SubElement(groups, "Group")
    ET.SubElement(g, "GroupName").text = name
    fs = ET.SubElement(g, "Files")
    for rel, ftype in files:
        f = ET.SubElement(fs, "File")
        ET.SubElement(f, "FileName").text = os.path.basename(rel)
        ET.SubElement(f, "FileType").text = str(ftype)
        ET.SubElement(f, "FilePath").text = ".\\" + win(rel)


def main():
    tree = ET.parse(TEMPLATE)
    root = tree.getroot()
    targets = root.find("Targets")
    tpl_target = targets.find("Target")
    # 模板有 5 个 target，只保留第一个做底板
    for t in list(targets):
        if t is not tpl_target:
            targets.remove(t)
    t = tpl_target

    set_text(t, "TargetName", "STM32F103RC")
    set_text(t, "pCCUsed", "6210000::V6.21::ARMCLANG")
    set_text(t, "uAC6", "1")

    co = t.find("TargetOption/TargetCommonOption")
    set_text(co, "Device", "STM32F103RC")
    set_text(co, "Vendor", "STMicroelectronics")
    set_text(co, "PackID", "Keil.STM32F1xx_DFP.2.4.1")
    set_text(co, "PackURL", "http://www.keil.com/pack/")
    set_text(co, "Cpu", 'IROM(0x08000000,0x40000) IRAM(0x20000000,0xC000) CPUTYPE("Cortex-M3") CLOCK(72000000) ELITTLE')
    set_text(co, "FlashUtilSpec", "")
    set_text(co, "StartupFile", "")
    set_text(co, "FlashDriverDll",
             "UL2CM3(-S0 -C0 -P0 -FD20000000 -FC1000 -FN1 -FF0STM32F10x_512 "
             "-FS08000000 -FL080000 -FP0($$Device:STM32F103RC$Flash\\STM32F10x_512.flm))")
    set_text(co, "DeviceId", "0")
    set_text(co, "RegisterFile", "$$Device:STM32F103RC$Device\\Include\\stm32f10x.h")
    set_text(co, "SFDFile", "$$Device:STM32F103RC$SVD\\STM32F103xx.svd")
    set_text(co, "bCustSvd", "0")
    set_text(co, "UseEnv", "0")
    for tag in ("BinPath", "IncludePath", "LibPath", "RegisterFilePath", "DBRegisterFilePath"):
        set_text(co, tag, "")
    ts = co.find("TargetStatus")
    for k in ("Error", "ExitCodeStop", "ButtonStop", "NotGenerated", "InvalidFlash"):
        set_text(ts, k, "0")
    set_text(co, "OutputDirectory", ".\\build_keil\\")
    set_text(co, "OutputName", "AEAI_Robot")
    set_text(co, "CreateExecutable", "1")
    set_text(co, "CreateLib", "0")
    set_text(co, "CreateHexFile", "1")
    set_text(co, "DebugInformation", "1")
    set_text(co, "BrowseInformation", "0")
    set_text(co, "ListingPath", ".\\build_keil\\")
    set_text(co, "HexFormatSelection", "1")
    set_text(co, "Merge32K", "0")
    set_text(co, "CreateBatchFile", "0")
    set_text(co, "SelectedForBatchBuild", "1")

    # 调试器/仿真器 DLL（Cortex-M3）
    dll = t.find("TargetOption/DllOption")
    for k, v in {
        "SimDllName": "SARMCM3.DLL", "SimDllArguments": "-REMAP",
        "SimDlgDll": "DCM.DLL", "SimDlgDllArguments": "-pCM3",
        "TargetDllName": "SARMCM3.DLL", "TargetDllArguments": "-REMAP",
        "TargetDlgDll": "TCM.DLL", "TargetDlgDllArguments": "-pCM3",
    }.items():
        set_text(dll, k, v)

    # Flash 下载算法: 使用本 DFP 的默认算法
    fl1 = t.find("TargetOption/Utilities/Flash1")
    for k, v in {"UseTargetDll": "1", "UseExternalTool": "0", "RunIndependent": "0",
                 "UpdateFlashBeforeDebugging": "1", "Capability": "1", "DriverSelection": "4096"}.items():
        set_text(fl1, k, v)

    # ---------- 编译/汇编/链接选项 ----------
    arm = t.find("TargetOption/TargetArmAds")
    misc = arm.find("ArmAdsMisc")
    set_text(misc, "AdsCpuType", '"Cortex-M3"')
    set_text(misc, "RvctDeviceName", "STM32F103RC")
    set_text(misc, "useUlib", "1")
    set_text(misc, "hadIROM", "1")
    set_text(misc, "hadIRAM", "1")
    for k in ("Ro1Chk", "Ro2Chk", "Ro3Chk", "Ir1Chk", "Ir2Chk", "Ra1Chk", "Ra2Chk", "Ra3Chk", "Im1Chk", "Im2Chk"):
        set_text(misc, k, "0")
    set_text(misc, "Ir1Chk", "1")
    set_text(misc, "Im1Chk", "1")
    mem = misc.find("OnChipMemories")
    set_text(mem.find("IRAM"), "StartAddress", "0x20000000"); set_text(mem.find("IRAM"), "Size", "0xC000")
    set_text(mem.find("IROM"), "StartAddress", "0x8000000"); set_text(mem.find("IROM"), "Size", "0x40000")
    set_text(mem.find("OCR_RVCT4"), "Type", "1"); set_text(mem.find("OCR_RVCT4"), "StartAddress", "0x8000000"); set_text(mem.find("OCR_RVCT4"), "Size", "0x40000")
    set_text(mem.find("OCR_RVCT9"), "Type", "0"); set_text(mem.find("OCR_RVCT9"), "StartAddress", "0x20000000"); set_text(mem.find("OCR_RVCT9"), "Size", "0xC000")

    cads = arm.find("Cads")
    # AC6: Optim 3 = -O2；OneElfS = -ffunction-sections
    set_text(cads, "Optim", "3")
    set_text(cads, "oTime", "0")
    set_text(cads, "OneElfS", "1")
    set_text(cads, "wLevel", "3")
    set_text(cads, "v6Lang", "3")
    set_text(cads, "v6LangP", "3")
    set_text(cads, "vShortEn", "1")
    set_text(cads, "vShortWch", "1")
    set_text(cads, "v6Lto", "0")
    set_text(cads, "v6WtE", "0")
    set_text(cads, "v6Rtti", "0")
    vc = cads.find("VariousControls")
    set_text(vc, "MiscControls", "-fdata-sections -Wno-unused-function -Wno-unused-variable -Wno-unused-parameter -Wno-sign-compare -Wno-invalid-source-encoding")
    set_text(vc, "Define", "USE_STDPERIPH_DRIVER,STM32F10X_HD")
    set_text(vc, "Undefine", "")
    set_text(vc, "IncludePath", r".\User;.\Libraries\STM32F10x_StdPeriph_Driver\inc;.\Libraries\CMSIS\CM3\CoreSupport;.\Libraries\CMSIS\CM3\DeviceSupport\ST\STM32F10x")

    aads = arm.find("Aads")
    set_text(aads, "ClangAsOpt", "4")
    avc = aads.find("VariousControls")
    set_text(avc, "MiscControls", "--cpu=Cortex-M3")

    ld = arm.find("LDads")
    # umfTarg=0: 使用自定义分散加载文件（STM32F103RC.sct）
    set_text(ld, "umfTarg", "0")
    set_text(ld, "ScatterFile", ".\\STM32F103RC.sct")
    set_text(ld, "Misc", "--entry=Reset_Handler")
    set_text(ld, "IncludeLibs", "")
    set_text(ld, "IncludeLibsPath", "")
    set_text(ld, "LinkerInputFile", "")
    set_text(ld, "DisabledWarnings", "")
    # 取消 Use Memory Layout from Target Dialog
    ro1 = ld.find("RepFail"); set_text(ld, "RepFail", "1")

    # ---------- 分组文件 ----------
    old_groups = t.find("Groups")
    t.remove(old_groups)
    groups = ET.SubElement(t, "Groups")

    user_c = sorted(glob.glob(os.path.join(ROOT, "User", "*.c")))
    user_h = sorted(glob.glob(os.path.join(ROOT, "User", "*.h")))
    add_group(groups, "User",
              [(os.path.relpath(p, ROOT), 1) for p in user_c] + [(os.path.relpath(p, ROOT), 5) for p in user_h])

    cmsis_files = [
        ("Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/startup/arm/startup_stm32f10x_hd.s", 2),
        ("Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/system_stm32f10x.c", 1),
        ("Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/stm32f10x.h", 5),
        ("Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/system_stm32f10x.h", 5),
        ("Libraries/CMSIS/CM3/CoreSupport/core_cm3.h", 5),
        ("Libraries/CMSIS/CM3/CoreSupport/core_cm3.c", 5),
    ]
    for rel, _ in cmsis_files:
        if not os.path.exists(os.path.join(ROOT, rel)):
            raise SystemExit("missing: " + rel)
    add_group(groups, "CMSIS", cmsis_files)

    spl_c = sorted(glob.glob(os.path.join(ROOT, "Libraries", "STM32F10x_StdPeriph_Driver", "src", "*.c")))
    spl_h = sorted(glob.glob(os.path.join(ROOT, "Libraries", "STM32F10x_StdPeriph_Driver", "inc", "*.h")))
    add_group(groups, "StdPeriph_Driver",
              [(os.path.relpath(p, ROOT), 1) for p in spl_c] + [(os.path.relpath(p, ROOT), 5) for p in spl_h])

    # ---------- RTE 清空（纯 SPL 工程，不用 RTE 组件） ----------
    old_rte = root.find("RTE")
    if old_rte is not None:
        root.remove(old_rte)
    rte = ET.SubElement(root, "RTE")
    ET.SubElement(rte, "apis"); ET.SubElement(rte, "components"); ET.SubElement(rte, "files")
    li = root.find("LayerInfo")
    if li is not None:
        root.remove(li)

    ET.indent(tree, space="  ")
    xml = ET.tostring(root, encoding="unicode")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8" standalone="no" ?>\n')
        f.write(xml)
        f.write("\n")
    print("wrote", OUT, "files:", len(user_c) + len(cmsis_files) + len(spl_c) + len(spl_h))


if __name__ == "__main__":
    main()
