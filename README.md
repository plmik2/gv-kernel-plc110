# 方案一：官方全量 manifest 编译

## 做法

用官方 `kernel_manifest`（`oneplus_ace5_ultra_b.xml`）同步全部 34 个仓库，再 `make Image`。

```bash
curl Xiaomichael/kernel_manifest/oneplus/mt6991/oneplus_ace5_ultra_b.xml
# 按 manifest 并行下载 34 个 project 的 tar.gz
make O=out gki_defconfig
make O=out KALLSYMS_EXTRA_PASS=1 Image
```

## 用到的工作流

| 文件 | 用途 |
|---|---|
| `build-official.yml` | b 版本（6.6.118）+ gki_defconfig |
| `build-v.yml` | v 版本（6.6.89） |
| `build-plain.yml` | 对照组（不含 gv.c） |

## 结果

**编出来了，但刷机失败。**

```
Image: 30,509,568 字节（30.5 MB）
版本串: 6.6.118-android15-8-ge58033dc8ea6-abogki498046332-4k
刷入后: 过第一屏 → 循环重启
mrdump: 256 MB 全 0
pstore: 空
```

## 经验

- 34 个仓库里只有 2 个真正需要（GKI 内核 + 厂商驱动），其余 32 个是 codelinaro 的 Bazel 依赖，经常超时
- `gki_defconfig` 只提供 619 个内置项，原厂有 2036 个，**差 1419 项**
- 编出的 Image 比原厂小 6.3 MB，缺的正是 OPPO/MTK 私有驱动
