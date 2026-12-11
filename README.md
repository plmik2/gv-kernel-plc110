# 方案三：GKI + 厂商树叠加覆盖

## 思路

复刻官方 Kleaf 的做法——把 `kernel_device_modules-6.6`（完整厂商内核树）叠加覆盖到 GKI 树上，让厂商驱动编进 Image。

```bash
# 叠加
cd kernel_device_modules-6.6 && tar cf - . | (cd common && tar xf -)
# 关键：恢复被覆盖的 GKI Makefile（厂商那份没有 Image 目标）
cp /tmp/gki-Makefile.bak Makefile
# 开内置开关（Kleaf 注入的，make 下没有定义，直接改 Makefile.ext 的条件）
sed -i 's/^ifeq (\$(CONFIG_DEVICE_MODULES_ALLOW_BUILTIN),y)/ifneq (,)/' Makefile.ext
# 修正 obj-y 路径（叠加后驱动已在本地 drivers/）
sed -i 's|\.\./\$(DEVICE_MODULES_REL_DIR)/||g' Makefile.ext
# 挂进主 Makefile / Kconfig
echo 'include Makefile.ext' >> Makefile
echo 'source "Kconfig.ext"' >> Kconfig
```

## 用到的工作流

| 文件 | 用途 |
|---|---|
| `build-vendor-full.yml` | 主力（叠加 + 全套 Kconfig 修复） |
| `build-vendor.yml` | 早期目录探测 |

## 结果

**未编成。** Kconfig 解析阶段一直失败。

## 踩过的坑（都是真问题，逐个修过）

| 坑 | 现象 | 解法 |
|---|---|---|
| `$(srctree)` 为空 | 路径变成 `/../kernel_device_modules` | 改 `$(CURDIR)` |
| `$(CURDIR)` 指向 `out/` | 少一层 | 用 `$(CURDIR)/../../` |
| `obj-y` 不支持 `../` | 静默跳过 | 叠加后改成本地 `drivers/xxx/` |
| tar 覆盖 Makefile | 找不到 `Image` 目标 | 覆盖后恢复 GKI 版本 |
| `$(KCONFIG_EXT_PREFIX)` 空变量 | `source` 路径全错 | 全局清空 |
| Kconfig 引用缺失目录 | `can't open file` | 建占位 / 注释 / 从别的机型借 |
| `errors='replace'` 读写 | 文件编码被破坏，满屏乱码 | 改二进制安全处理 |
| 兜底注释不落盘 | 注释了但没写回 | `changed` 标志（原来比 `len` 永远相等） |

## 从别处借到的

```
drivers/soc/oplus  ← OnePlusOSS/android_kernel_oneplus_mt6893 (24 文件)
                   ← LineageOS/android_kernel_oneplus_sm8150 (46 文件)
```

## 根本限制

开源树里 Kconfig 引用的缺失目标 **1129+ 个**，逐个补不现实。**而且补了也缺代码本身，Image 长不到 36.8 MB。**
