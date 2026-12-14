# RDMA 与 DPDK：高性能网络旁路

**目标**：学员能讲清内核收发路径为何成为瓶颈；用 what / why / how 说透 RDMA 与 DPDK；能对照讲师在
**`zhiwang-sp680`** 上的端到端演示读懂带宽与时延数字，并说明何时选谁。

**时长**：约 **2 小时**（4 节 × 25–30 min，含讲师演示）。

**前置知识**：Linux 网络基础（网卡、中断、socket）；有后端或运维经验更佳；**无需**事先会 RDMA /
DPDK。

**演示方式**：**仅讲师**在 `ssh zhiwang-sp680` 上做端到端演示；学员不跟做。

### 文档怎么用

| 资产   | 角色                                                                                                  |
| ------ | ----------------------------------------------------------------------------------------------------- |
| 本讲义 | **教什么**：原理 → 边界 → 工具；内嵌 **zhiwang-sp680 演示剧本**（场景 / 为何 / 看什么 / 参数 / 输出） |

> 本课**无**学员 Demo 仓库、**无**跟做 lab 文。下列命令与读数均来自该机 2026-12-08 同机 hairpin
> 复测；课堂重跑允许有小幅抖动。

```mermaid
flowchart TB
  subgraph pathA [传统路径]
    App1[App] --> Sock[Socket_API]
    Sock --> Kern[Kernel_stack]
    Kern --> Drv[NIC_driver]
    Drv --> Nic1[NIC]
  end
  subgraph pathB [RDMA]
    App2[App] --> Verbs[Verbs_API]
    Verbs --> Rnic[RNIC_DMA]
  end
  subgraph pathC [DPDK]
    App3[App_or_fwd] --> Pmd[PMD_poll]
    Pmd --> Nic3[NIC]
  end
```

两条旁路各自旁开什么：

| 路径   | 旁开什么                         | 编程语义        | 课堂演示落点                   |
| ------ | -------------------------------- | --------------- | ------------------------------ |
| Socket | （不旁开）                       | 字节流 / 报文   | 第 1 节口述路径                |
| RDMA   | 内核协议栈 + 多数载荷拷贝        | 远程内存 / 消息 | `ib_write_bw` / `ib_write_lat` |
| DPDK   | 内核收发包与协议栈（用户态轮询） | 以太网帧 / mbuf | `dpdk-testpmd` flowgen / io    |

---

## 总览

### 原理主线（四层）

| 层             | 讲授核心                                     | 节次    |
| -------------- | -------------------------------------------- | ------- |
| **① 为什么慢** | 内核路径：系统调用、拷贝、中断；旁路总图     | 第 1 节 |
| **② RDMA**     | RoCE / verbs / QP；零拷贝与单边 WRITE        | 第 2 节 |
| **③ DPDK**     | EAL / PMD / 巨页 / 轮询；用户态包处理        | 第 3 节 |
| **④ 怎么选**   | 对照表、选型口诀、坑与口径（hairpin ≠ 跨机） | 第 4 节 |

### 章节与 2 小时路线

| 节    | 时段      | 章节锚点                                 | 原理（讲授）               | 演示（仅讲师 · sp680）              |
| ----- | --------- | ---------------------------------------- | -------------------------- | ----------------------------------- |
| **1** | 0:00–0:30 | [第 1 节](#第-1-节-为什么内核路径会慢)   | 内核路径开销；两条旁路总图 | 登录 + 拓扑口述 + 业务口一瞥        |
| **2** | 0:30–1:00 | [第 2 节](#第-2-节-rdma原理与端到端演示) | RDMA what / why / how      | **建 hairpin → lat → bw**           |
| **3** | 1:00–1:30 | [第 3 节](#第-3-节-dpdk原理与端到端演示) | DPDK what / why / how      | **testpmd flowgen + io → 恢复驱动** |
| **4** | 1:30–2:00 | [第 4 节](#第-4-节-对比选型坑与小结)     | 选型、坑、口径、收束       | 复盘本机实测数字                    |

### 讲师演示机：`zhiwang-sp680`

| 项               | 值                                                                                                                     |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **登录**         | `ssh zhiwang-sp680`（`172.171.113.238`，`root`）                                                                       |
| **SSH / 管理口** | **`enP1s17f3`**，驱动 `igb`，**全程禁止** `dpdk-devbind` / VFIO                                                        |
| **业务卡**       | Hi1822 **SP670**（2×100GE）；PF `enp1s0f0` / `enp1s0f1`，驱动 `hisdk3`                                                 |
| **本课拓扑**     | **`enp1s0f1` 上双 VF hairpin**（同口内部互转；**不是**双口线缆环回，也**不是**跨机）                                   |
| **为何选 f1**    | `enp1s0f1` **100GE 链路 UP**；`enp1s0f0` 常无载波 → 无载波口上 RoCE 易 `PORT_DOWN`                                     |
| **VF / PCI**     | `enp1s0f1v0` → `0000:01:02.2`；`enp1s0f1v1` → `0000:01:02.3`（创建 VF 后确认）                                         |
| **RoCE 设备**    | `rocep1s0f1v0` / `rocep1s0f1v1`（须 `PORT_ACTIVE`）                                                                    |
| **地址**         | ns-a `192.168.253.1/24`，ns-b `192.168.253.2/24`                                                                       |
| **DPDK**         | `/data/sn-demo-dpdk/dpdk-stable-21.11.9`（hinic3 PMD）；`usertools/dpdk-devbind.py`                                    |
| **巨页**         | node0 上 **2 MiB** 页，挂载 **`/dev/hugepages-2M`**（本机默认 hugepage 页大小常为 512 MiB，DPDK 课上强制走 2M 挂载点） |
| **口径**         | 下列数字是 **实验室同机 hairpin**，**不能**当成跨服务器验收 KPI                                                        |

**演示在讲什么场景（一张图）**：

```mermaid
flowchart LR
  subgraph host [zhiwang-sp680]
    PF[enp1s0f1_100GE_UP]
    VFa[VF0_ns_a]
    VFb[VF1_ns_b]
    PF --> VFa
    PF --> VFb
    VFa -->|"hairpin"| VFb
  end
  Mgmt[enP1s17f3_SSH] -.->|do_not_touch| host
```

| 场景步骤   | 在跑什么                    | 为什么要跑                         | 主要看什么                            |
| ---------- | --------------------------- | ---------------------------------- | ------------------------------------- |
| 0 登录自检 | 管理口 / 业务口 / RoCE 清单 | 确认红线与链路，避免误 bind        | `enP1s17f3` Active；`enp1s0f1` UP     |
| 1 建拓扑   | 双 VF + 双 netns + ping     | 模拟「两个容器/租户」共卡互访      | ping 0% loss；RoCE `ACTIVE`           |
| 2 RDMA lat | `ib_write_lat` 1500B        | 证明内存语义旁路后是 **µs 级**时延 | `t_typical`                           |
| 3 RDMA bw  | `ib_write_bw -q 8`          | 证明大块 WRITE 能冲到 **百 Gbps**  | `BW average[Gb/sec]`                  |
| 4 DPDK     | `testpmd` flowgen → io      | 证明用户态轮询发包/转发吞吐        | `Tx-bps` / 单向与双向合计             |
| 5 恢复     | `hisdk3` + `numvfs=0`       | 下课机子仍可 SSH、网卡回内核       | `dpdk-devbind --status` 管理口 Active |

### 不覆盖内容

- SoftRoCE / 学员本机跟做实验
- HPL、HPCG 等应用基准
- 厂商驱动 / firmware 安装长流程
- 统一通信库 API、用户态完整 TCP/IP 栈实现
- eBPF / XDP 深讲（选型表点到为止）
- 把同机 hairpin 数字当作跨机验收 KPI

### 参考

1. [DPDK Programmer's Guide](https://doc.dpdk.org/guides/)
2. [rdma-core](https://github.com/linux-rdma/rdma-core)（verbs 用户态）
3. [perftest](https://github.com/linux-rdma/perftest)（`ib_write_*` / `ib_send_*`）
4. RoCE / InfiniBand 概念：厂商与 IBTA 公开材料（课堂只需要 RoCE v2 + verbs 主线）

[返回总览](#总览)

---

## 第 1 节 · 为什么内核路径会慢

**本节目标**：对齐「慢在哪里」；建立两条旁路的心智模型；讲师登录演示机把拓扑说清。

### 1.1 What：一次 send / recv 走了哪

应用调用 `send` / `recv`（或 `write` / `read`）时，常见路径可以压成五步：

1. **用户态 → 内核**：系统调用，陷入内核。
2. **协议栈**：TCP/UDP、路由、净荷分段与校验相关逻辑。
3. **套接字缓冲**：数据进入 `sk_buff` 等内核缓冲结构（常伴随拷贝）。
4. **驱动与 DMA**：驱动把描述符交给网卡；网卡 DMA 读写主机内存。
5. **中断 / 软中断**：收包侧常见硬中断 → NAPI / softirq → 再把数据送回套接字，用户态再 `recv` 拷出。

```mermaid
sequenceDiagram
  participant App
  participant Kernel
  participant Driver
  participant NIC
  App->>Kernel: syscall send
  Kernel->>Kernel: stack plus sk_buff copy
  Kernel->>Driver: xmit
  Driver->>NIC: doorbell DMA
  NIC-->>Driver: IRQ
  Driver-->>Kernel: softirq
  Kernel-->>App: recv copy out
```

### 1.2 Why：瓶颈通常不是「网卡不够快」

线速网卡（25G / 100G）早已普及，但应用侧仍常见：

| 现象           | 内核路径上常见原因                                 |
| -------------- | -------------------------------------------------- |
| 吞吐打不满     | 每包开销过大：中断、协议栈、多次拷贝、锁与缓存颠簸 |
| 时延抖、尾部长 | 调度、软中断批量、同核争用、中断合并策略变化       |
| CPU 占满却不转 | CPU 花在栈与拷贝上，而不是业务逻辑                 |

可记三个成本桶：

1. **拷贝**：用户缓冲 ↔ 内核缓冲（有时还有驱动环上的额外搬移）。
2. **上下文**：系统调用、中断、软中断与进程调度。
3. **共享结构上的锁与缓存行争用**：多核同时收发包时尤其明显。

> 课上现象对齐：本机业务口已经是
> **100GE**，慢的是软件路径。旁路技术把开销从数据面拿掉或挪到可控位置。

### 1.3 How（概念）：两条旁路

| 旁路     | 一句话                                           | 旁开的核心对象            | 不自动给你的东西  |
| -------- | ------------------------------------------------ | ------------------------- | ----------------- |
| **RDMA** | 网卡按 verbs 直接读写（或投递）远程/本地注册内存 | 内核协议栈 + 多数载荷拷贝 | POSIX socket 语义 |
| **DPDK** | 用户态 PMD 轮询收发包，自己处理帧                | 内核收发包与协议栈        | TCP 等传输语义    |

### 1.4 演示 0：登录 `zhiwang-sp680` 与场景对齐

1. **场景**：讲师机登录；指认管理口 vs 业务口；说明本课只在 **`enp1s0f1` 同口双 VF hairpin** 上测。
2. **为什么要跑**：后面所有命令都依赖「链路 UP + 不碰 SSH 口」；先把红线钉死。
3. **要看什么**：`enP1s17f3` 仍为管理面；`enp1s0f1` `Link detected: yes` 且约 `100000Mb/s`。
4. **命令**：

```bash
ssh zhiwang-sp680

# 口清单：管理口 enP1s17f3；业务口 enp1s0f0/f1
ip -br link

# 业务口链路（课上盯 f1）
ethtool enp1s0f1 | egrep 'Speed|Link detected'

# RoCE 设备是否在（建 VF 前通常只有 PF：rocep1s0f0 / rocep1s0f1）
ibv_devices

# 可选：内核路径仍经中断/驱动（不必深读每个计数器）
ethtool -S enp1s0f1 | head -20
```

5. **期望输出与口述**（示例）：

```text
enP1s17f3        UP     ...   # SSH；后面命令里禁止出现这个 PCI/口名
enp1s0f0         DOWN   ...   # 常无载波；本课不用
enp1s0f1         UP     ...   # 100GE 业务口；本课主战场

Speed: 100000Mb/s
Link detected: yes
```

口述：「今天不是两台服务器互打，而是 **一张 100GE 口上两个 VF 在卡内互访**。数字漂亮，但口径是同机
hairpin。」

---

## 第 2 节 · RDMA：原理与端到端演示

**本节目标**：讲清 RDMA 的 what / why / how；在 sp680 上跑通时延与带宽。

### 2.1 What

**RDMA（Remote Direct Memory Access）**：一端应用注册的内存，可被远端（或本端
RNIC）在硬件协助下直接访问，而无需远端 CPU 介入每一次载荷搬运（单边操作时尤为典型）。

| 名词        | 含义（课堂版）                                                 |
| ----------- | -------------------------------------------------------------- |
| **RNIC**    | 支持 RDMA 的网卡（含 RoCE）                                    |
| **RoCE v2** | RDMA over Converged Ethernet：RDMA 语义跑在 UDP/IP/Ethernet 上 |
| **verbs**   | 用户态编程接口（`ibv_*`）；描述 QP、MR、CQ 等对象              |
| **QP**      | Queue Pair：发送队列 + 接收队列                                |
| **CQ**      | Completion Queue：操作完成通知                                 |
| **MR**      | Memory Region：注册给 RNIC 的内存，带权限与远程键              |

| 类型                  | 谁参与载荷落地              | 直觉比喻               |
| --------------------- | --------------------------- | ---------------------- |
| **WRITE**（单边）     | 本端发；对端 CPU 可不碰载荷 | 「我直接写你的内存」   |
| **READ**（单边）      | 本端读对端已注册内存        | 「我直接读你的内存」   |
| **SEND/RECV**（双边） | 对端必须预先 post RECV      | 「消息投递，双方配合」 |

课堂默认 **RC（Reliable Connection）+ WRITE**，用 perftest 覆盖整条链。

### 2.2 Why

1. **内核旁路**：数据面不走 TCP/IP 协议栈逐层处理。
2. **零拷贝（载荷路径）**：RNIC DMA 直接对注册内存读写。
3. **CPU 可少碰载荷**：单边 WRITE 时对端不必为每个字节做拷贝循环。

适合时延敏感或大块内存搬运。课上用 perftest **证明**这两点：先看 µs 时延，再看百 Gbps 带宽。

### 2.3 How：最小故事（RC WRITE）

1. 两端打开设备，创建 PD / CQ / QP，注册本地缓冲为 **MR**。
2. 交换连接信息（GID、QP 号、PSN、rkey、地址等）——perftest 用带外 Ethernet 交换。
3. QP 进入 RTS；本端 post **WRITE**。
4. RNIC 完成 DMA；完成事件进 **CQ**。

### 2.4 演示 1：建同机双 VF hairpin

1. **场景**：在 `enp1s0f1` 上开 2 个 VF，分别放进 netns `sn-demo-vf-a` / `sn-demo-vf-b`，配
   `192.168.253.1/24` ↔ `.2/24`，用 ping 证明 L2/L3 通。
2. **为什么要跑**：没有两条「端点」就无法演示 RDMA/DPDK 收发；hairpin
   用一张有载波的口模拟两端，不依赖第二台 100GE。
3. **要看什么**：ping **0% loss**；`rocep1s0f1v0/v1` 为 **`PORT_ACTIVE (4)`**；记下 VF 的 PCI（后面
   DPDK 要用）。
4. **命令与参数**：

| 命令 / 参数                 | 含义                                             |
| --------------------------- | ------------------------------------------------ |
| `sriov_numvfs=2`            | 在该 PF 上创建 2 个 VF                           |
| `spoofchk off` / `trust on` | 放宽 VF 源地址检查，便于实验互通（生产策略另议） |
| `ip netns`                  | 用命名空间隔离两个「租户/容器」网络栈            |
| `192.168.253.0/24`          | 本课固定实验网段（与复测日志一致）               |

```bash
PF=enp1s0f1

# 若上次未清干净，先删 netns / 收回 VF（管理口不要动）
ip netns del sn-demo-vf-a 2>/dev/null
ip netns del sn-demo-vf-b 2>/dev/null
echo 0 > /sys/class/net/$PF/device/sriov_numvfs

echo 2 > /sys/class/net/$PF/device/sriov_numvfs
ip link set $PF vf 0 spoofchk off
ip link set $PF vf 1 spoofchk off
ip link set $PF vf 0 trust on
ip link set $PF vf 1 trust on

# 确认 VF netdev 名（通常 enp1s0f1v0 / v1）
ip -br link | grep $PF

VFA=${PF}v0
VFB=${PF}v1
ip netns add sn-demo-vf-a
ip netns add sn-demo-vf-b
ip link set "$VFA" netns sn-demo-vf-a
ip link set "$VFB" netns sn-demo-vf-b

ip netns exec sn-demo-vf-a ip link set lo up
ip netns exec sn-demo-vf-a ip link set "$VFA" up
ip netns exec sn-demo-vf-a ip addr add 192.168.253.1/24 dev "$VFA"

ip netns exec sn-demo-vf-b ip link set lo up
ip netns exec sn-demo-vf-b ip link set "$VFB" up
ip netns exec sn-demo-vf-b ip addr add 192.168.253.2/24 dev "$VFB"

ip netns exec sn-demo-vf-a ping -c 5 192.168.253.2

# RoCE VF 必须 ACTIVE
ibv_devinfo | egrep 'hca_id|state:|link_layer'

# 记下 PCI，供 DPDK 使用（示例复测值）
readlink -f /sys/class/net/$PF/device
# VF PCI 常见为 0000:01:02.2 / 0000:01:02.3 —— 以现场 ls 为准：
ls -l /sys/class/net/$PF/device/virtfn*
```

5. **期望输出**（复测摘录）：

```text
5 packets transmitted, 5 received, 0% packet loss
rtt min/avg/max/mdev = 0.040/0.119/0.318/0.103 ms

hca_id: rocep1s0f1v0
    state: PORT_ACTIVE (4)
    link_layer: Ethernet
hca_id: rocep1s0f1v1
    state: PORT_ACTIVE (4)
```

口述：「ping 仍走内核栈，RTT 是 **0.x ms**。下一枪用 RDMA WRITE，时延应掉到 **数
µs**——数量级差在这里。」

### 2.5 演示 2：RDMA 时延（`ib_write_lat`）

1. **场景**：ns-b 起 server，ns-a 起 client；两端用各自 RoCE VF；测 **RC WRITE** 单边写时延；主看
   **1500B**（可选再跑 2B）。
2. **为什么要跑**：带宽高不等于交互快；时延才直接对应「紧耦合通信」诉求。1500B
   接近常见报文量级，便于和网络同学对齐口径。
3. **要看什么**：结果表里的 **`t_typical[usec]`**（主讲）；辅看 `t_avg`、`t_min`、`99% percentile`。
4. **命令与参数**：

| 参数                | 含义                                        |
| ------------------- | ------------------------------------------- |
| `-d rocep1s0f1v*`   | 绑定该 RoCE 设备（必须与 netns 内 VF 对应） |
| `-F`                | 不提示确认，适合脚本/演示                   |
| `-s 1500`           | 每轮载荷 1500 字节                          |
| `-n 10000`          | 迭代 10000 次，压低偶然抖动                 |
| 先 server 后 client | client 参数末尾带对端 IP `192.168.253.2`    |

```bash
# 终端逻辑：先起 server（后台），再起 client
ip netns exec sn-demo-vf-b ib_write_lat -d rocep1s0f1v1 -F -s 1500 -n 10000 &
sleep 1
ip netns exec sn-demo-vf-a ib_write_lat -d rocep1s0f1v0 -F -s 1500 -n 10000 192.168.253.2

# 可选对照：2B
ip netns exec sn-demo-vf-b ib_write_lat -d rocep1s0f1v1 -F -s 2 -n 10000 &
sleep 1
ip netns exec sn-demo-vf-a ib_write_lat -d rocep1s0f1v0 -F -s 2 -n 10000 192.168.253.2
```

5. **期望输出与怎么读**（2026-12-08 retest，client 侧）：

```text
RDMA_Write Latency Test
Device         : rocep1s0f1v0
Number of qps  : 1
Connection type: RC
Link type      : Ethernet
GID index      : 1
...
 #bytes #iterations  t_min  t_max  t_typical  t_avg  ...
 1500    10000        5.59   17.01  6.31       6.30
```

| 字段                             | 怎么讲                             |
| -------------------------------- | ---------------------------------- |
| `Connection type: RC`            | 可靠连接，适合 WRITE               |
| `Link type: Ethernet`            | RoCE（以太承载），不是原生 IB 线缆 |
| `GID: ...255:255:192:168:253:01` | IPv4 mapped GID，对应该 netns 地址 |
| **`t_typical ≈ 6.31 µs`**        | **主读数**：典型单次 WRITE 时延    |
| `t_min / 99%`                    | 最好情况与尾部；课上点一句即可     |

口述对照：刚才 ping avg ~**0.12 ms = 120 µs**；RDMA WRITE typical ~**6.3
µs**。强调：**同机**，跨机还会更高；不要把 6.3 说成「已通过跨机 ≤5 µs」。

### 2.6 演示 3：RDMA 带宽（`ib_write_bw`）

1. **场景**：同一 hairpin；**8 个 QP** 并行 RC WRITE；消息大小 **65536 B**；看平均带宽。
2. **为什么要跑**：时延证明「够快」，带宽证明「大块搬运能吃到口速」。`-q 8` 加深并行，避免单 QP
   成为软件瓶颈。
3. **要看什么**：**`BW average[Gb/sec]`**；可提一句 `MsgRate[Mpps]`。
4. **命令与参数**：

| 参数             | 含义                                                               |
| ---------------- | ------------------------------------------------------------------ |
| `-q 8`           | 8 个 QP（队列对）并行                                              |
| `--report_gbits` | 带宽用 **Gb/sec** 显示                                             |
| `-s 65536`       | 每消息 64 KiB（大块，利于跑满带宽）                                |
| `-n 5000`        | 迭代次数（实际输出里 iterations 可能因实现统计方式更大，以表为准） |
| `-F`             | 非交互                                                             |

```bash
ip netns exec sn-demo-vf-b \
  ib_write_bw -d rocep1s0f1v1 -F -q 8 --report_gbits -s 65536 -n 5000 &
sleep 1
ip netns exec sn-demo-vf-a \
  ib_write_bw -d rocep1s0f1v0 -F -q 8 --report_gbits -s 65536 -n 5000 192.168.253.2
```

课堂可再跑 **2～3 次**看稳定性（复测三次：113.45 / 114.97 / 111.58）。

5. **期望输出与怎么读**：

```text
RDMA_Write BW Test
Number of qps   : 8
Connection type : RC
TX depth        : 128
...
 #bytes  #iterations  BW peak[Gb/sec]  BW average[Gb/sec]  MsgRate[Mpps]
 65536   865582        0.00             113.45              0.216391
```

| 字段                              | 怎么讲                                               |
| --------------------------------- | ---------------------------------------------------- |
| `Number of qps: 8`                | 与 `-q 8` 对应；多 QP 抬吞吐                         |
| **`BW average ≈ 111–115 Gb/sec`** | **主读数**；100GE 同机 hairpin 上冲过「95G」量级     |
| `MsgRate ~0.22 Mpps`              | 大消息下包率不高是正常的——带宽靠大块，不靠包率       |
| `BW peak` 常为 0.00               | perftest 某些版本/模式不填 peak；**以 average 为准** |

口述：「这是 **RDMA WRITE 内存搬运** 的带宽，不是 TCP iperf，也不是 DPDK 转发。」

> 清场可留到 DPDK 段前：若继续 DPDK，需要把 VF **移出 netns 并改绑 `vfio-pci`**，见第 3 节。

---

## 第 3 节 · DPDK：原理与端到端演示

**本节目标**：讲清 DPDK 的 what / why / how；在同一对 VF 上用 `testpmd` 展示用户态吞吐，并恢复驱动。

### 3.1 What

**DPDK**：用户态库 + PMD，让应用 **轮询** 网卡队列收发包，旁开内核协议栈与中断驱动收包路径。

| 名词        | 含义（课堂版）                                            |
| ----------- | --------------------------------------------------------- |
| **EAL**     | 巨页、核、PCI 设备初始化                                  |
| **PMD**     | Poll Mode Driver：用户态驱动，轮询 RX/TX 环               |
| **巨页**    | 大页内存，降低页表压力、便于 DMA                          |
| **mbuf**    | 包缓冲描述符                                              |
| **testpmd** | 官方试验程序；本课用 `flowgen`（生成流量）与 `io`（转发） |

### 3.2 Why

1. 去掉中断驱动收包热路径。
2. 旁开内核协议栈；帧在用户态处理。
3. 绑核后数据面更可预期。

**不是**远程内存语义：DPDK 给你的是 **包**，不是 verbs WRITE。

### 3.3 How：本机最小落地

1. 保证 node0 **2 MiB 巨页**，使用 **`/dev/hugepages-2M`**。
2. 停掉 netns 占用，把 **业务 VF PCI** 绑到 `vfio-pci`（**绝不**绑 `enP1s17f3`）。
3. 启动 `dpdk-testpmd`：先 `flowgen` 看单侧 TX，再 `io` + `start tx_first` 看双向。
4. `quit` 后 **`dpdk-devbind.py -b hisdk3`** 恢复。

### 3.4 演示 4：从 RDMA 拓扑切到 DPDK

1. **场景**：同一对 VF（`0000:01:02.2` / `0000:01:02.3`）改由 DPDK PMD 接管。
2. **为什么要跑**：RDMA 与 DPDK **不能**同时用内核 RoCE 栈与 vfio 占用同一 VF；必须显式切换。
3. **要看什么**：bind 后 VF 不再出现在内核 netdev；管理口仍为 `igb *Active*`。
4. **命令**：

```bash
DPDK=/data/sn-demo-dpdk/dpdk-stable-21.11.9
DEVBIND=$DPDK/usertools/dpdk-devbind.py
TESTPMD=$DPDK/build/app/dpdk-testpmd
VF0=0000:01:02.2   # 以现场 virtfn 为准
VF1=0000:01:02.3

# 释放 netns 对 VF 的占用
ip netns del sn-demo-vf-a 2>/dev/null
ip netns del sn-demo-vf-b 2>/dev/null
# 若 VF 仍挂在 PF 下且为 netdev，确认名称后 down；再 bind

# 巨页：本机在 node0 预留 2MiB 页（若已是 4096 可跳过）
mkdir -p /dev/hugepages-2M
mount -t hugetlbfs -o pagesize=2M none /dev/hugepages-2M 2>/dev/null || true
echo 4096 > /sys/devices/system/node/node0/hugepages/hugepages-2048kB/nr_hugepages
grep -i huge /proc/meminfo

# 只绑业务 VF
$DEVBIND --status
$DEVBIND -b vfio-pci $VF0 $VF1
$DEVBIND --status
# 确认：enP1s17f3 仍为 igb Active；VF 出现在 vfio-pci 列表
```

### 3.5 演示 5：`testpmd` flowgen（单核/单侧发包能力）

1. **场景**：两端口进入 testpmd；设固定 MAC 与 `eth-peer`；`flowgen` 生成 1500B 包并尝试发向 peer。
2. **为什么要跑**：先回答「用户态 PMD **能不能发出去**、单侧 TX
   大概多少」，对应「单核发包能力」叙事；此时 **Rx≈0 也可能正常**（对端未真正吃回流时）。
3. **要看什么**：`show port stats all` 里的 **`Tx-bps`**（bit/s → 除以 1e9 得 Gbps）。复测稳定段约
   **49.3 Gbps**。
4. **命令与参数**：

| 参数                            | 含义                                                            |
| ------------------------------- | --------------------------------------------------------------- |
| `-l 0-4`                        | 用 node0 的 CPU（核号可按现场 `numactl -H` 微调；网卡在 node0） |
| `-n 4`                          | 内存通道数（EAL）                                               |
| `--huge-dir=/dev/hugepages-2M`  | **强制 2M 巨页挂载点**（勿用默认 512M 挂载去凑 DPDK）           |
| `-m 1024`                       | 预分配内存量级（MB）                                            |
| `-a $VF0 -a $VF1`               | 只探测这两个 VF                                                 |
| `--file-prefix=sndemo`          | 多进程/残留 socket 隔离前缀                                     |
| `mac_addr set` / `set eth-peer` | 固定 MAC，让 flowgen/io 知道对端                                |
| `set fwd flowgen`               | 流量生成模式                                                    |
| `set txpkts 1500`               | 包长 1500B                                                      |
| `start`                         | 开始转发/生成                                                   |

```bash
$TESTPMD -l 0-4 -n 4 --huge-dir=/dev/hugepages-2M -m 1024 \
  -a $VF0 -a $VF1 --file-prefix=sndemo -- -i
```

进入交互后（与复测一致）：

```text
mac_addr set 0 02:00:00:aa:aa:01
mac_addr set 1 02:00:00:aa:aa:02
set eth-peer 0 02:00:00:aa:aa:02
set eth-peer 1 02:00:00:aa:aa:01
set fwd flowgen
set txpkts 1500
start
show port stats all
show port stats all
stop
```

5. **期望输出与怎么读**（复测摘录，第二枪 stats 更有意义）：

```text
NIC statistics for port 0
  RX-packets: 8
  TX-packets: 57400743
  Throughput (since last show)
  Rx-pps: 0          Rx-bps: 1784
  Tx-pps: 4105927    Tx-bps: 49139742648
```

| 字段                                | 怎么讲                                                                      |
| ----------------------------------- | --------------------------------------------------------------------------- |
| `Probe PCI ... net_hinic3`          | hinic3 PMD 接管成功                                                         |
| **`Tx-bps ≈ 4.91e10` → ~49.1 Gbps** | **主读数**：单侧用户态发包                                                  |
| `Rx-bps ≈ 0`                        | flowgen 场景下对端未必形成有效环回；**不要**用这一枪谈「线速转发」          |
| `TX-errors` 很大                    | flowgen 狂发时常见；课上解释为生成路径拥塞/丢弃统计，**仍以 Tx-bps 讲能力** |

口述：「~49G 是 **DPDK 单侧 TX 能力** 的课堂读数，用来对比内核路径；下一步才看真正的收发转发。」

### 3.6 演示 6：`testpmd` io + `start tx_first`（双向转发）

1. **场景**：同一会话内 `set fwd io`，`start tx_first 256` 先灌包再进入收发转发；两口互相 peer。
2. **为什么要跑**：这才接近「用户态转发数据面」；要分开报 **单向** 与 **双向合计**，禁止折算吹牛。
3. **要看什么**：每个 port 的 **`Rx-bps` / `Tx-bps`**；
   - **单向**：取单方向峰值（例如 port0 的 Rx-bps 或文档约定的单向口径）≈ **45 Gbps**
   - **双向合计**：`port0.Rx-bps + port1.Rx-bps`（或两侧 Rx 之和）≈ **89–90 Gbps**
4. **命令**：

```text
set fwd io
start tx_first 256
show port stats all
show port stats all
stop
quit
```

| 参数                 | 含义                                             |
| -------------------- | ------------------------------------------------ |
| `set fwd io`         | 收到什么转发什么（最轻量转发路径）               |
| `start tx_first 256` | 启动前先向每口打 256 个包，帮助打通 hairpin 转发 |

5. **期望输出与怎么读**（复测摘录）：

```text
NIC statistics for port 0
  Rx-pps: 3709729    Rx-bps: 44496731472    # ~44.5 Gbps
  Tx-pps: 3751069    Tx-bps: 44992589384

NIC statistics for port 1
  Rx-pps: 3751035    Rx-bps: 44992185352    # ~45.0 Gbps
  Tx-pps: 3709697    Tx-bps: 44496349192
```

复测脚本汇总（`04-dpdk-calc.txt`）：

```text
flowgen-ish max tx 49.274...
io window uni=44.99 bi=89.49
BEST_UNI=44.99
BEST_BI=89.49
```

| 口径            | 读数           | 课堂怎么说                           |
| --------------- | -------------- | ------------------------------------ |
| flowgen TX      | ~**49.3 Gbps** | 单侧发包能力                         |
| io **单向**     | ~**45 Gbps**   | 转发主叙事用单向                     |
| io **双向合计** | ~**89.5 Gbps** | 可分列展示；**不得**说成「单向 90G」 |
| 对比 RDMA WRITE | ~**113 Gbps**  | 语义不同：内存 WRITE vs 包转发       |

### 3.7 演示 7：恢复驱动（下课必做）

1. **场景**：VF 回到 `hisdk3`；`numvfs=0`；确认 SSH 口仍在。
2. **为什么要跑**：不恢复则业务 VF 消失、巨页残留，影响后续使用；管理口若被误绑会直接丢 SSH。
3. **要看什么**：`enP1s17f3` 行尾 **`*Active*`**；业务 PF 为 `hisdk3`。

```bash
$DEVBIND -b hisdk3 $VF0 $VF1
echo 0 > /sys/class/net/enp1s0f1/device/sriov_numvfs
$DEVBIND --status
ip -br link | egrep 'enP1s17f3|enp1s0f1'
```

期望：

```text
0000:01:00.1 ... if=enp1s0f1 drv=hisdk3
0001:02:00.3 ... if=enP1s17f3 drv=igb ... *Active*
```

### 3.8 与「有协议」的边界

DPDK 给出的是帧的高速出入口。要 TCP/HTTP 需用户态栈或只把 DPDK 当转发层。不要暗示「装了 DPDK =
Redis/HTTP 自动变快」。

---

## 第 4 节 · 对比选型、坑与小结

**本节目标**：一张表完成选型；用 sp680 实录钉死口径；三句话收束。

### 4.1 对照表

| 维度         | Socket（内核）   | RDMA                      | DPDK                            |
| ------------ | ---------------- | ------------------------- | ------------------------------- |
| **编程模型** | BSD socket       | verbs（QP/MR/CQ）         | EAL + PMD + mbuf                |
| **旁路对象** | 无               | 内核栈 + 载荷拷贝（典型） | 内核收发包与协议栈              |
| **CPU 角色** | 参与栈与拷贝     | 控制面；载荷可少碰        | 数据面核常被轮询占满            |
| **本课读数** | ping ~0.1 ms     | lat ~6.3 µs；bw ~113 Gbps | TX ~49G；io 单向 ~45 / 双向 ~90 |
| **运维成本** | 低               | RoCE、注册内存、驱动      | 巨页、IOMMU、绑核、误 bind      |
| **适用**     | 存量应用、管理面 | 远程内存、紧耦合 RPC      | 网关、vSwitch、包处理           |

eBPF/XDP（点到为止）：内核数据面早期挂载，适合策略热更新与观测；**不是**本课第三条主路径。

### 4.2 选型口诀

| 需求场景                       | 优先考虑         |
| ------------------------------ | ---------------- |
| 远程内存语义、超低时延紧耦合   | **RDMA**         |
| 包转发、自定义帧处理、线速网元 | **DPDK**         |
| 存量 socket、运维简单优先      | **Socket**       |
| 内核内过滤/观测、热更新策略    | **eBPF**（延伸） |

### 4.3 坑清单（结合本机）

| 坑                     | 在 sp680 上的表现                | 对策                                                    |
| ---------------------- | -------------------------------- | ------------------------------------------------------- |
| **管理口误 bind**      | SSH 断                           | 只绑 `0000:01:02.2/3`；`enP1s17f3` 永不出现在 bind 命令 |
| **用无载波口**         | `enp1s0f0` → RoCE `PORT_DOWN`    | 本课固定 **`enp1s0f1`**                                 |
| **巨页页大小搞错**     | 默认 512M hugepagefs；DPDK 要 2M | `--huge-dir=/dev/hugepages-2M` + node0 `nr_hugepages`   |
| **NUMA**               | 网卡在 node0；错核会慢           | `-l` 选 node0 CPU                                       |
| **hairpin 当跨机 KPI** | 验收口径翻车                     | 每张表口头声明「同机 f1 hairpin」                       |
| **双向折单向**         | 把 ~90 说成单向 90G              | 分列：单向 ~45 / 双向合计 ~90                           |
| **测完不恢复**         | VF 悬在 vfio                     | `hisdk3` + `numvfs=0`                                   |

### 4.4 本机演示数字速查（2026-12-08 retest）

| 步骤           | 工具                        | 主读数                                  |
| -------------- | --------------------------- | --------------------------------------- |
| L3 通          | ping                        | 5/5，avg ~0.12 ms                       |
| RDMA lat 1500B | `ib_write_lat`              | **t_typical 6.31 µs**（2B：5.96 µs）    |
| RDMA bw        | `ib_write_bw -q 8 -s 65536` | **113.45 / 114.97 / 111.58 Gbps**       |
| DPDK flowgen   | `testpmd`                   | **Tx ~49.3 Gbps**（Rx≈0 可接受）        |
| DPDK io        | `testpmd` + `tx_first`      | 单向 **~45.0**；双向合计 **~89.5 Gbps** |
| 恢复           | `dpdk-devbind -b hisdk3`    | 管理口 `igb *Active*`                   |

### 4.5 三句话收束

1. **What**：内核路径贵在系统调用、拷贝与中断；RDMA 是内存/消息旁路，DPDK 是用户态包旁路。
2. **Why**：要的是可预期的微秒时延或线速包处理——本机 100GE 已经就位，慢的是栈。
3. **How**：在 **`zhiwang-sp680` / `enp1s0f1` hairpin** 上，用 perftest 看见 ~6.3 µs 与 ~113
   Gbps，用 testpmd 看见 ~49G TX 与 ~45/90 转发；**选型看语义，看数先看拓扑口径**。

### 4.6 延伸阅读

- DPDK 官方 guides：EAL、PMD、testpmd
- rdma-core man：`ibv_reg_mr`、`ibv_post_send`
- `ib_write_bw -h` / `ib_write_lat -h`
- 本讲义 [不覆盖内容](#不覆盖内容)

[返回总览](#总览)
