#!/usr/bin/env bash
# 用 Keil MDK 5.39 自带的 Arm Compiler 6 (armclang/armasm/armlink/fromelf) 命令行编译本工程
# 用法： bash build_armclang.sh        （在任意目录执行均可）
# 需要： D:\Keil_v5 已解压（绿色版，已从 C 盘迁到 D 盘），或通过环境变量 KEIL 指定 Keil 根目录（MSYS 路径，如 /d/Keil_v5）
set -e
cd "$(dirname "$0")"
KEIL="${KEIL:-/d/Keil_v5}"
BIN="$KEIL/ARM/ARMCLANG/bin"

export ARM_TOOL_VARIANT=mdk_lite
# Keil 根目录换了以后，这两个指向产品定义文件的路径要跟着变（转成 Windows 形式给 armclang）
KEIL_WIN="${KEIL_WIN:-$(cygpath -w "$KEIL")}"
export ARM_PRODUCT_PATH="$KEIL_WIN\\ARM\\sw\\mappings"
export ARM_PRODUCT_DEF="$KEIL_WIN\\ARM\\sw\\mappings\\mdk_lite.elmap"

OUT=build_armclang
rm -rf "$OUT"
mkdir -p "$OUT"

INC="-IUser -ILibraries/STM32F10x_StdPeriph_Driver/inc -ILibraries/CMSIS/CM3/CoreSupport -ILibraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x"
FLAGS="--target=arm-arm-none-eabi -mcpu=cortex-m3 -mthumb -O2 -DUSE_STDPERIPH_DRIVER -DSTM32F10X_HD -ffunction-sections -fdata-sections -Wno-unused-function -Wno-unused-variable -Wno-unused-parameter -Wno-sign-compare -Wno-invalid-source-encoding"

echo "== compile C =="
n=0
for src in User/*.c Libraries/STM32F10x_StdPeriph_Driver/src/*.c Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/system_stm32f10x.c; do
  obj="$OUT/$(basename "${src%.c}").o"
  "$BIN/armclang.exe" $FLAGS $INC -c "$src" -o "$obj"
  n=$((n+1))
done
echo "compiled $n C files"

echo "== assemble startup =="
"$BIN/armasm.exe" --cpu=Cortex-M3 -g "Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/startup/arm/startup_stm32f10x_hd.s" -o "$OUT/startup.o"

echo "== link =="
OBJS="$OUT/startup.o $(ls $OUT/*.o | grep -v startup.o | tr '\n' ' ')"
"$BIN/armlink.exe" --cpu=Cortex-M3 --scatter=STM32F103RC.sct --entry=Reset_Handler --summary_stderr --info sizes -o "$OUT/firmware.axf" $OBJS

echo "== hex/bin =="
"$BIN/fromelf.exe" --i32combined --output="$OUT/firmware.hex" "$OUT/firmware.axf"
"$BIN/fromelf.exe" --bin --output="$OUT/firmware.bin" "$OUT/firmware.axf"
ls -la "$OUT/firmware.axf" "$OUT/firmware.hex" "$OUT/firmware.bin"
echo "BUILD OK"
