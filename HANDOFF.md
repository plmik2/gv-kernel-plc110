# gv 内核项目交接文档

生成时间：2026-12-11 18:00
会话：230+ 轮，因上下文过长需转新会话

---

## 一、GitHub 凭据

```
Token: 见本地文档（不提交到仓库）
账户:   plmik2
```

**相关仓库：**

| 仓库 | 用途 |
|---|---|
| `plmik2/gv-kernel-plc110` | 主仓库，五个方案分支 |
| `plmik2/oppo_oplus_realme_sm8750` | fork 的社区产线（带 gv 注入） |

---

## 二、设备事实

```
型号:     OnePlus Ace 5 至尊版 (PLC110)
SoC:      MT6991 / 天玑 9400+
系统:     Android 16 (ColorOS 16.0.10.500 CN01)
内核:     6.6.118-android15-8-ge58033dc8ea6-abogki498046332-4k
页大小:   4 KB
A/B 槽:   活动槽 _b（boot_b = /dev/block/sdb77，64 MB）
安全:     CFI_CLANG=y / MODVERSIONS=y / SHADOW_CALL_STACK=y / ARM64_BTI=y
解锁:     verifiedbootstate = orange
Root:     ReSukiSU（LKM 模式）
```

**vendor 模块：** 373 个 .ko 在 `/vendor/lib/modules/`，vermagic 为
`6.6.118-android15-8-o-g15bab650beb0-4k`（注意 `o-` 前缀，和设备 uname 不同）

---

## 三、核心结论（最重要）

### 为什么开源树编出来开不了机

```
原厂 kernel（从设备 boot_b 解包）:  36.8 MB，2036 个 =y 内置项
开源树 + gki_defconfig:             30.5 MB，只有 619 个 =y
差 1419 项，含 OPPO/MTK 私有目录
```

**实测症状：** 刷入后过第一屏 → 循环重启。**mrdump 分区 256 MB 全 0，pstore 全空**，说明内核没跑到写日志的阶段。

### 但配置本身不是问题

对比三个内核的 config：

```
原厂（设备 /proc/config.gz）:   2250 项，=y 2036
凌晨道晚安H 的能开机版(38 MB):  2256 项，=y 2043
两边完全相同:                   2023 项
```

**能开机版只多 20 项，全是 ADIOS / MEMCOMP / LTO 这类非启动必需功能。**

**所以：问题是源码树能否支撑编译出 2043 个 =y，不是配置写错。**

---

## 四、五个方案

### 方案 A：官方全量 manifest（`main` / `official-manifest` 分支）

用 OnePlusOSS 的 `kernel_manifest` 同步 34 个仓库后 `make Image`。

```
Image: 30,509,568 字节（30.5 MB）
版本串: 6.6.118-android15-8-ge58033dc8ea6-abogki498046332-4k ✓
结果: 刷机失败，循环重启
```

**32 个仓库是 codelinaro 的 Bazel 依赖，经常超时，实际只需 2 个。**

### 方案 B：cctv18 的 6.6.89 分支（`cctv18-branch` 分支）

```
源码: oneplus/mt6991_v_15.0.2_ace5_ultra_6.6.89
Image: 30 MB / 版本串 6.6.89-...g29d86c5fc9dd... ✓
结果: 未实机验证
```

**关键教训：**
- 必须关 `CONFIG_DEBUG_INFO_BTF`（Ubuntu 自带 pahole 太老）
- 必须关 `CONFIG_TRIM_UNUSED_KSYMS`（需要 `abi_symbolslist.raw`，Kleaf 才生成）

### 方案 C：厂商树叠加（`vendor-merge` 分支）

把 `kernel_device_modules-6.6` 叠加覆盖到 GKI 树上。

**失败，Kconfig 解析卡死。** 踩过的坑：
```
$(srctree) 为空           → 改 $(CURDIR)
$(CURDIR) 指向 out/       → 用 ../../
obj-y 不支持 ../          → 改本地路径
tar 覆盖 Makefile         → 覆盖后恢复 GKI 版
$(KCONFIG_EXT_PREFIX) 空  → 全局清空
Kconfig 引用缺失目录      → 建占位/注释/从别的机型借
errors='replace' 写坏编码 → 改二进制安全
兜底注释不落盘            → 用 changed 标志
```
**缺失目标 1129+ 个，逐个补不现实，且补了也缺代码本身。**

**从别处借到：**
```
drivers/soc/oplus    ← OnePlusOSS/android_kernel_oneplus_mt6893 (24 文件)
                     ← LineageOS/android_kernel_oneplus_sm8150 (46 文件)
```

### 方案 D：kazaf 社区产线 ★ 最有希望

仓库 `plmik2/oppo_oplus_realme_sm8750`（fork 自 kazaf080726）

**为什么最有希望：作者实测能开机（酷安帖子原话），源码用的就是 cctv18 的 6.6.89，我 fork 后只加了 gv.c 注入一步。**

**已产出三个版本：**

| 版本 | tag | 源码 | 版本串 | 大小 | gv |
|---|---|---|---|---|---|
| 改 118 | `261211124331` | 6.6.89 | 6.6.118-...g29d86c5fc9dd... | 35.85 MB | ✓ |
| **原生 6.6.89** | `261211173413` | 6.6.89 | **6.6.89-...g29d86c5fc9dd...** | 35.85 MB | ✓ |
| **真 b_16.0.0** | `261211174017` | b_16.0.0 | **6.6.118-...ge58033dc8ea6...** | 未测 | ✓ |

**「原生 6.6.89」和能开机包的对比：**
```
能开机包:  36.61 MB  6.6.89-...g29d86c5fc9dd...
我们新编:  35.85 MB  6.6.89-...g29d86c5fc9dd...   ← 版本串完全一致

F2FS 1490=1490  EROFS 286=286  UFS 513=513  MMC 50=50  dm-verity 13=13
Binder 780 vs 760（差 20，KSU 版本差异）
```

**这是唯一一个「和能开机包同版本串、同驱动量、只多了 gv」的包。**

### 方案 E：eBPF（备选，未深入）

会话早期实测可行：
```
✓ bpf_probe_read_kernel 可用
✓ kprobe attach 可用
✓ udp_queue_rcv_one_skb 命中 22 次
✗ bpf_trace_printk 被拒（EPERM）
```

**不改内核、不刷机、零变砖风险。** 如果方案 D 失败，这是唯一的退路。

---

## 五、gv 采集器源码

**`v14_gv.c`（16843 字节）** — 放在 `kernel/gv.c`，Makefile 加 `obj-y`

**设计：**
- netlink（proto 2 / 组 1）双向通信
- kprobe 挂 `udp_queue_rcv_one_skb` 抓 UDP
- 偏移用编译期 `offsetof`（不依赖 BTF）
- MT protocol B 触摸注入（workqueue）
- 无 `/proc`、无 `/sys/module` 参数、无 `/dev` 节点
- 默认完全静默（`pr_debug`）

**用户态：`gvd_v2.cpp`（1081 KB 静态二进制）**
- 收包 / 统计 / unix socket 桥接面板
- 触摸注入命令
- 断线重连

---

## 六、已知不可行的路

1. **`.ko` 模块加载** — MT6991 上 insmod 自定义模块即 panic（4 次实测，含最小空模块），pstore 回溯是 `do_mem_abort`
2. **KPM** — ReSukiSU v4.1.0 的 ksud 没有 `kpm` 子命令
3. **Bazel/Kleaf** — 官方 manifest 不含 Kleaf 主体，无法还原官方构建
4. **拿完整私有源码** — `drivers/soc/oplus` 等在开源仓库里根本不存在

---

## 七、下一步

**今晚：刷「原生 6.6.89」版**

```
https://github.com/plmik2/oppo_oplus_realme_sm8750/releases/download/OPPO-OPlus-Realme-build-261211173413/AnyKernel3_BakaSU_35307_6.6_android15-8-g29d86c5fc9dd-abogki428889875-4k.zip
```

刷前：
```bash
su
cat /dev/block/by-name/boot_b > /sdcard/Download/boot_b_$(date +%m%d).img
ls -l /sdcard/Download/boot_b_*.img   # 必须 67108864
```

刷后：
```bash
uname -r    # 期望 6.6.89-android15-8-g29d86c5fc9dd-abogki428889875-4k
```

**如果不行，按顺序：**
1. 刷同仓库的 `261211174017`（真 b_16.0.0）
2. 刷 kazaf 原版包，确认机器和产线没问题
3. 转 eBPF

---

## 八、本地文件位置

```
/root/workspace/gv-kernel/
├── v14_gv.c                          gv 源码 v1.4
├── scripts/build_vendor.sh           厂商树叠加脚本（坑最多的那条）
├── userspace/gvd_v2.cpp              用户态
├── analysis/
│   ├── device_config                 设备真实配置（7753 行）
│   ├── wananh_config                 能开机版配置（7761 行）
│   ├── gki_defconfig                 官方精简配置（619 个 =y）
│   └── vendor_builtin_modules.txt    原厂 152 个内置模块
└── README.md                         方案总览（已推 GitHub main）

/sdcard/Download/
├── gv-kernel-kazaf-gv.zip            35.85 MB（改 118 版）
├── boot_b_backup.img                 原厂 boot_b 备份
└── DSH-Go/gv-kernel-交接文档.md      本文档
```

---

## 九、容器环境注意

```
内存: 10.9 GB 总，4.07 GB available，Swap 用了 4.2 GB
DSH:  主进程 341 MB
```

**proot 里的 uid=0 是假 root**，看不到 Android 进程，不能执行 `am`/`pm`/`cmd`，无法重启 App。

**要操作 Android 层必须走 Shizuku/ADB 通道。**
