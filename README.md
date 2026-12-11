# 方案二：cctv18 的 6.6.89 分支

## 做法

用 cctv18 维护的 `oneplus/mt6991_v_15.0.2_ace5_ultra_6.6.89` 分支（和社区能开机包同源），版本串对齐后 `make Image`。

```bash
git clone --depth=1 -b oneplus/mt6991_v_15.0.2_ace5_ultra_6.6.89 \
  https://github.com/cctv18/android_kernel_oneplus_mt6991 common
make O=out LLVM=-18 gki_defconfig
# 关 BTF（Ubuntu 自带 pahole 太老）
scripts/config --file out/.config -d DEBUG_INFO_BTF
# 版本串对齐社区能开机包
scripts/config --file out/.config --set-str LOCALVERSION "-android15-8-g29d86c5fc9dd-abogki428889875-4k"
make O=out LLVM=-18 KCFLAGS="-O2 -Wno-error" KALLSYMS_EXTRA_PASS=1 Image
```

## 用到的工作流

| 文件 | 用途 |
|---|---|
| `build-cctv.yml` | 主力（clang-18 + gki_defconfig + 版本串对齐） |
| `build-cctv-orig.yml` | 跑 cctv18 原版本地脚本（验证他能编多大） |
| `build-cctv-gv.yml` | 原版脚本 + gv.c 注入 |
| `build-full.yml` | 加全套安全配置项（IP_SET/BBR/ADIOS 等） |
| `build-118.yml` | 换成 OnePlusOSS 的 6.6.118 源码，配置沿用 |

## 结果

```
cctv18 原版脚本:  33 MB（含 KSU/SUSFS）
本方案（无 KSU）: 30 MB
版本串: 6.6.89-android15-8-g29d86c5fc9dd-abogki428889875-4k ✓
```

**未实机验证。**

## 经验

- 差的那 3 MB 是 `CONFIG_KSU` + SUSFS，**不影响启动**
- 追加安全配置项（IP_SET/BBR/TMPFS）后 Image 不变（本就开着）
- `CONFIG_TRIM_UNUSED_KSYMS=y` 需要 `abi_symbollist.raw`（Kleaf 才生成），make 下必须关掉
- Ubuntu 22.04 没有 `clang-18` 包，要用 `llvm.sh 18`
