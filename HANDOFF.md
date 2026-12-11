# gv 内核项目交接文档

更新时间：2026-12-11 22:25（方案 D 已刷机成功，进入调试阶段）

---

## 一、GitHub 凭据

```
Token: 见本地文档（不提交到仓库）
账户:   plmik2
```

**相关仓库：**

| 仓库 | 用途 |
|---|---|
| `plmik2/gv-kernel-plc110` | 主仓库，方案文档 + 分析产物 |
| `plmik2/oppo_oplus_realme_sm8750` | fork 的 kazaf 产线（带 gv 注入），**现在的主力** |

---

## 二、设备事实

```
型号:     OnePlus Ace 5 至尊版 (PLC110)
SoC:      MT6991 / 天玑 9400+
系统:     Android 16 (ColorOS 16.0.10.500 CN01)
内核:     原厂 6.6.118-android15-8-ge58033dc8ea6-abogki498046332-4k
页大小:   4 KB
A/B 槽:   活动槽 _b（boot_b = /dev/block/sdc77 / by-name/boot_b，64 MB）
安全:     CFI_CLANG=y / MODVERSIONS=y / SHADOW_CALL_STACK=y / ARM64_BTI=y
解锁:     verifiedbootstate = orange
Root:     ReSukiSU LKM（su 上下文 u:r:ksu:s0）
```

**vendor 模块：** 373 个 .ko 在 `/vendor/lib/modules/`，vermagic 为
`6.6.118-android15-8-o-g15bab650beb0-4k`（`o-` 前缀，和设备 uname 不同，不影响加载）

---

## 三、★ 方案 D 已成功（2026-12-11 22:06）

**刷入 kazaf 产线编的 6.6.89 内核（含 gv）后正常开机。**

```
刷入的包:   plmik2/oppo_oplus_realme_sm8750 release OPPO-OPlus-Realme-build-261211173413
            AnyKernel3_BakaSU_35307_6.6_android15-8-g29d86c5fc9dd-abogki428889875-4k.zip
运行内核:   6.6.89-android15-8-g29d86c5fc9dd-abogki428889875-4k
模块加载:   lsmod 697 个（vendor 模块全上，WiFi/显示/触摸正常）
kprobe:     /sys/kernel/debug/kprobes/list 里 udp_queue_rcv_one_skb+0x0（gv 挂的）
gv 存在:    Image 里能搜到 "gv: netlink create failed"（gv.c 的 pr_err 串）
```

**结论：GKI 内核替换这条路对 MT6991 是通的**，前提是用 kazaf 那条产线（cctv18 的
6.6.89 源码 + BakaSU + 他们的 defconfig），不是官方 OSS 树的 gki_defconfig。

### 刷写流程（不用 fastboot，走无线 adb）

平板容器里 **没有 `/dev/bus/usb`**，fbfast 那套走不通。实际用的路子：

```bash
# 1. 手机开「无线调试」，平板 adb 通过 mDNS 自动发现
adb devices        # adb-3B65A900MZL00000-xxxx._adb-tls-connect._tcp.  device  PLC110

# 2. 平板侧把 Image 塞回原厂 boot（magiskboot 是包里的 aarch64 静态件，proot 里能跑）
./magiskboot unpack -h ota-boot.img      # HEADER_VER v4, RAMDISK_SZ 0, KERNEL_FMT lz4_legacy
cp Image kernel
./magiskboot repack ota-boot.img new-boot_b.img   # 37.5 MB 的 Image → lz4 17.9 MB

# 3. 推送 + 备份 + 写 + 回读校验
adb push new-boot_b.img /data/local/tmp/gv-boot_b.img
adb shell "su -c 'dd if=/dev/block/by-name/boot_b of=/sdcard/Download/boot_b_bak.img bs=1M'"
adb shell "su -c 'dd if=/data/local/tmp/gv-boot_b.img of=/dev/block/by-name/boot_b bs=1M conv=fsync'"
adb reboot
```

**回退资产（都是同一个原厂 boot_b，sha256 `c664a0ad0353da27ee65b16ade2b6079...`）：**
- 手机 `/sdcard/Download/boot_b_bak_1211.img`
- 平板 `/sdcard/Download/ota-boot.img`、`/root/workspace/gv-kernel/bootwork/boot_b_orig_phone.img`
- a 槽 boot_a 里是更早刷进去的 6.6.89（kazaf 原版，不含 gv）

**注意 `kernel_suffix` 输入别乱填**：传非空值会改写 LOCALVERSION，版本串变成
`6.6.89-118gv` 这种，跟能开机包不一致，得重编。留空才得到
`6.6.89-android15-8-g29d86c5fc9dd-abogki428889875-4k`。

---

## 四、★ 已定位并修复的崩溃（gv v14 → v1.5.0）

**症状：** gvd 一跑起来，几十秒内内核 Oops、整机重启。

**pstore 证据**（`/sys/fs/pstore/console-ramoops-0`，2 MB）：

```
Comm: gvd  (PID 17092)
Unable to handle kernel NULL pointer dereference at 0000000000000000
pc : __skb_ext_put+0x18/0x14c
Call trace:
  __skb_ext_put → skb_release_head_state → consume_skb
  → netlink_unicast → netlink_sendmsg → __sys_sendto
```

**根因：** `gv_nl_input()`（netlink_kernel_cfg.input 回调）末尾写了 `kfree_skb(skb)`，
而 `netlink_unicast_kernel()` 调用完回调**自己还会 `consume_skb()`** —— 同一个 skb
被释放两遍，第二次读到已回收内存里的 `skb->extensions`，空指针崩。

gvd 的 `report_thread()` 每 800 ms 发一次 `GV_CMD_STATS`，所以一启动必崩。

**修复：** 删掉那行 `kfree_skb(skb)`，`GV_VER` 提到 1.5.0。
`gv_broadcast()` 里 nlmsg_new/nlmsg_put 失败时的 kfree_skb **要保留**（那是自己造的 skb，
没交给 netlink）。

**注意：** 广播路径（kprobe → netlink_broadcast → 用户态）本来就是好的，
只有「用户态 sendto 命令 → 内核回调」这条路会崩。

---

## 五、已验证的采集链路（v14 内核上实测）

用**不发任何命令**的探针版 gvd（`gvd_probe.cpp`，去掉了 cmd_stats/cmd_set_port/cmd_bind）：

```
[gvd] 包=416 字节=99253 丢弃=0        # 12 分钟稳定运行，无崩溃
```

说明：kprobe 挂钩 ✓、编译期 offsetof 偏移 ✓、netlink 广播到用户态 ✓、
sk_buff 长度三重夹 ✓。

---

## 六、gv 采集器源码

**`v15_gv.c`**（14903 字节）— 放 `kernel/gv.c`，Makefile 加 `obj-y`

- netlink（proto `NETLINK_USERSOCK`=2 / 组 1）双向通信
- kprobe 挂 `udp_queue_rcv_one_skb`（回退 `udp_queue_rcv_skb`）+ `drm_atomic_commit_tail`（帧节拍，实测没挂上）
- 偏移用编译期 `offsetof`，护栏是四条 `_Static_assert`
- MT protocol B 触摸注入（workqueue）
- 无 `/proc`、无 `/sys/module` 参数、无 `/dev` 节点
- 默认完全静默（`pr_debug`）

**用户态：** `gvd_v2.cpp` → `gvd_v2`（1.08 MB 静态 aarch64）
- 收包 / 统计 / unix socket 桥接面板（`/data/local/tmp/gvd.sock`）
- 触摸注入命令、断线重连

---

## 七、已知不可行的路

1. **`.ko` 模块加载** — MT6991 上 insmod 自定义模块即 panic（4 次实测，含最小空模块）
2. **KPM** — ReSukiSU v4.1.0 的 ksud 没有 `kpm` 子命令
3. **Bazel/Kleaf** — 官方 manifest 不含 Kleaf 主体
4. **拿完整私有源码** — `drivers/soc/oplus` 等在开源仓库里不存在
5. **官方 OSS 树 + gki_defconfig** — 30.5 MB / 619 个 =y，刷进去循环重启（缺 1419 项）
6. **fbfast / USB 直通** — 平板容器现在没有 `/dev/bus/usb`，改走无线 adb

---

## 八、下一步

1. 等 v1.5.0 构建（run `48801475443`，head `96d2e689`）→ 下载 → 打包 boot_b → 刷 → 
   `uname -r` 应仍是 `6.6.89-android15-8-g29d86c5fc9dd-abogki428889875-4k`
2. 刷完跑完整 `gvd`，验证 `stats` 命令**不再崩**，能拿到内核计数
3. 触摸注入：`GV_CMD_BIND` 绑 touch 设备名 → `GV_CMD_TOUCH`
4. 面板 App（`com.gv.panel`）对接真实协议
5. **协议解析**（王者荣耀同步包字段/加密）仍需实抓，属于未知区

---

## 九、本地文件

```
/root/workspace/gv-kernel/
├── v15_gv.c                          gv 源码 v1.5.0（已修 netlink 双重释放）
├── v14_gv.c                          旧版（有 bug，留作对照）
├── bootwork/
│   ├── magiskboot                    arm64 静态，proot 里能跑
│   ├── boot_b_orig_phone.img         手机当前 boot_b 备份（原厂）
│   └── new-boot_b.img                打包好的待刷镜像
├── userspace/
│   ├── gvd_v2.cpp / gvd_v2           完整版用户态
│   └── gvd_probe.cpp / gvd_probe     探针版（不发命令，只收包）
└── analysis/                         三份 config 与对比

手机侧：/data/local/tmp/gvd_probe, /sdcard/Download/boot_b_bak_1211.img
```

---

## 十、环境注意

- 平板（OPD2508，KernelSU）上跑 DSH，**proot 里 uid=0 是假 root**，看不到 Android 进程，
  不能 `am`/`pm`，无 `/dev/bus/usb`
- 操作手机走 **无线调试 + adb**（平板 WiFi 10.0.0.220，mDNS 自动发现设备）
- GitHub 直连 release 资产约 30 KB/s；用 API asset 签名链接 + 12 线程 Range 分段能到 ~300 KB/s
- 产线构建 ccache 命中时 6 分钟出包，改 version 相关会失效重编
