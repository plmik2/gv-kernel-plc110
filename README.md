# 方案四：kazaf080726 的现成 CI 产线

## 为什么这条最有希望

这是社区作者 `kazaf080726` 已经**实测能开机**的构建流程（酷安帖子明说「本人已测试，能正常开机」），我 fork 过来只加了一步 gv.c 注入。

## 仓库

```
fork:  plmik2/oppo_oplus_realme_sm8750
原仓:  kazaf080726/oppo_oplus_realme_sm8750
父仓:  cctv18/oppo_oplus_realme_sm8750
```

## 用到的 workflow

`.github/workflows/fastbuild_6.6.118_mtk.yml`

**名称：（天玑特供）6.6.118 欧加真OKI内核快速构建**

## 它做了什么

```bash
# 源码（注意：还是 6.6.89 分支，只是版本串叫 118）
aria2c cctv18/android_kernel_oneplus_mt6991/archive/refs/heads/
       oneplus/mt6991_v_15.0.2_ace5_ultra_6.6.89.zip

# 工具链（官方指定的 clang-r510928）
aria2c cctv18/oneplus_sm8650_toolchain/releases/download/
       LLVM-Clang18-r510928/clang-r510928.zip
aria2c .../build-tools.zip

# 补丁与配置
BakaSU / SUSFS / lz4 1.10.0+zstd 1.5.7
网络功能增强 / BBR / ADIOS / Re-Kernel / 基带保护
```

## 我加的注入

插在「添加 KernelSU」步骤之前（此时源码已 clone 完）：

```yaml
- name: 注入 gv.c（自定义）
  run: |
    SRC="$GITHUB_WORKSPACE/kernel_workspace/common"
    cp gv.c "$SRC/kernel/gv.c"
    cd "$SRC" && python3 inject.py
```

## 作者实测的配置

```
内核版本: 6.6.118-android15-8-g29d86c5fc9dd-abogki428889875-4k
SukiSU / susfs=true / LZ4=true / 网络增强=true
BBR+Brutal=true / Droidspaces=standard
ADIOS=true / Re-Kernel=true / 基带保护=true
```

**已知问题（作者自述）：Seccomp 编译后无法开启。** 不影响开机。

## 结论

**编译流程本身没问题，唯一变量就是 gv.c。** 这是目前成功率最高的一条。
