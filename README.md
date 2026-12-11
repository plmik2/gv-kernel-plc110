# gv-kernel-plc110

一加 Ace 5 至尊版（PLC110 / MT6991 / 天玑 9400+）的内核 gv 采集器，以及为它摸索过的所有构建方案。

## 先说结论

| 方案 | 分支 | 状态 |
|---|---|---|
| **kazaf-CI 产线** | 见 `kazaf080726/oppo_oplus_realme_sm8750` 的 fork | **最有希望**（作者实测能开机） |
| cctv18 分支 | `cctv18-branch` | 编出 30 MB，未实机验证 |
| 厂商树叠加 | `vendor-merge` | Kconfig 缺失目录过多，未编成 |
| 官方全量 manifest | `official-manifest` | 编出 30 MB，刷机失败 |

**设备事实：**
```
PLC110 / MT6991 / Android 16 (ColorOS 16.0.10.500)
内核 6.6.118-android15-8-ge58033dc8ea6-abogki498046332-4k
4KB 页 / A/B 槽（活动槽 _b）/ CFI_CLANG=y / MODVERSIONS=y
```

**为什么开源树编出来的内核开不了机：**
```
原厂 kernel（解包）:  36.8 MB，2036 个内置驱动
开源树编出来:         30.5 MB，只有 619 个
缺 1419 项，其中含 OPPO/MTK 私有目录（drivers/soc/oplus 等）
```

实测：刷 30.6 MB 版本 → 过第一屏后循环重启，mrdump / pstore 全空（内核没跑到写日志的阶段）。

## 分支说明

- **`main`** — 总览与结论（本文件）
- **`official-manifest`** — 用官方 kernel_manifest 全量同步（34 仓库）后 `make Image`
- **`cctv18-branch`** — 用 cctv18 的 `oneplus/mt6991_v_15.0.2_ace5_ultra_6.6.89` 分支，版本串对齐
- **`vendor-merge`** — GKI 树 + `kernel_device_modules-6.6` 叠加覆盖（官方 Kleaf 思路的 make 复刻）
- **`kazaf-ci`** — 说明如何用 kazaf080726 的现成 CI 产线注入 gv.c

## 关键产物

- `v14_gv.c` — gv 采集器源码 v1.4（netlink + kprobe + 触摸注入）
- `gvd_v2.cpp` — 用户态调度器（收包 / 统计 / 面板桥接）
- `analysis/device_config` — 从设备 `/proc/config.gz` 提取的真实内核配置（7753 行）
- `analysis/vendor_builtin_modules.txt` — 原厂 152 个内置模块清单

## 已知不可行的路

1. **`.ko` 模块加载** — MT6991 上 insmod 自定义模块即 panic（4 次实测，含最小空模块）
2. **KPM** — ReSukiSU v4.1.0 的 ksud 没有 kpm 子命令
3. **Bazel/Kleaf** — 官方 manifest 不含 Kleaf 主体，无法还原官方构建

## 联系方式

产物与日志在同名 GitHub Actions 的 Release 里。
