# 微服务分布式架构 2 天 — 环境搭建与第一天实录（一个栈：Java 主干 + Python AI）

配套讲义：[`learning-microservices-in-2-days.md`](./learning-microservices-in-2-days.md)（原理和第二天课堂命令都在这里）\
配套代码：[`../demo/ms-lab/`](../demo/ms-lab/)（唯一的教学栈，命名空间 `ms-lab`）

> 本文是练习环境搭建，以及第一天 §1–§7 的命令和实测。第二天 §8–§14
> 的实现、代码和课堂命令在讲义各节的「演示」。\
> **语言分工原则：需要 Java 的地方用 Java，需要 Python 的地方用 Python。**
>
> - **Day 1 + Day 2 §8（§1–§8）：Java。** Spring Cloud
>   治理：Feign、Nacos、Gateway、Outbox、观测、幂等、金丝雀。
> - **Day 2 §9–§12：Python。** 模型服务化（BentoML + PyTorch）、智能路由与扩缩容（线性回归 +
>   Prophet）、AIOps（STL / IsolationForest / Trace 根因）。
> - **§13：混合。** Java 网关与订单 + Python 模型服务 + AIOps 端到端串联与故障注入。

## 练习环境搭建

本章节提供在一台 **Ubuntu 24.04** 上从零完成练习环境搭建的步骤。

总体来说，步骤如下：

1. 先搭建一套 Kubernetes 集群
2. 再把本仓库 `demo/ms-lab` 的源码打成镜像，由 `deploy.sh` 在命名空间 `ms-lab` 里拉起约 14 个
   Pod。Java 侧是 Spring Cloud：Gateway、订单、库存、用户、推荐 BFF，注册到 Nacos。Python
   侧是推荐模型、智能路由和 AIOps。中间件包括 Redis、Jaeger、Prometheus、Grafana。

**本班现有学员机已经是这个结构。**
在那些机器上不要重做本节，直接从后面的实验开始。在自己的机器上复现时，才需要从第 0 步按顺序做完。

### 0. 软硬件与版本一览

构建和约 14 个 Pod 在同一台机器上。构建时 CPU 会打满一段时间，整次构建常见 30–90 分钟。

| 项        | 要求 / 版本                                                                                  | 备注                                                                                              |
| --------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| 硬件内存  | **≥ 16 GiB**（推荐）；**≥ 14 GiB 可跑**；**8 GiB 不稳定**                                    | 构建和 Pod 在同一台机器上；8 GiB 在构建或跑全套时都可能 OOM                                       |
| CPU       | ≥ 4 核                                                                                       | 构建镜像时 CPU 会打满                                                                             |
| 磁盘      | 可用 ≥ **40 GiB**                                                                            | `model-service` 镜像约 2 GiB，再加上基础设施镜像                                                  |
| GPU       | **不需要**                                                                                   | 排序模型用 CPU（torch CPU）                                                                       |
| OS        | Ubuntu **24.04**                                                                             | 下面的命令按 root 写；不是 root 时在 `apt-get` 前加 `sudo`                                        |
| 集群      | KubeClipper 创建的 Kubernetes，集群名 **`demo`**                                             | 单节点 control-plane；`kubectl get nodes` 应为 Ready                                              |
| 构建      | Docker Engine（只用来 `docker build` / `docker pull`）                                       | 基础镜像走公开镜像站，见第 4 步                                                                   |
| 运行时    | containerd（kubelet 使用的那一个）                                                           | `ctr` 一般在 `/usr/local/bin/ctr`。镜像必须进 `k8s.io`，不是只留在 Docker 里                      |
| 应用栈    | Java **17**、Spring Boot **3.2.5**、Spring Cloud **2023.0.1**、Python **3.11**（均在镜像内） | 本机可不单独装 JDK/Maven/Python                                                                   |
| Namespace | `ms-lab`                                                                                     | NodePort：gateway `30888` · nacos `30848` · grafana `30890` · jaeger `30891` · prometheus `30892` |

IDE（可选，用于看代码）：**VS Code** 或 **IntelliJ IDEA**。打开 [`../demo/ms-lab/`](../demo/ms-lab/)
即可，不必在 IDE 里本地 Run 全套服务。

### 1. 安装 Docker

Docker 只负责构建和拉取镜像。Kubernetes 编排 Pod 时用的是另一套 containerd（Docker 底层也是
containerd，但是另外一份独立的命名和存储空间）。K8S 用的这套 containerd 不会直接读取 Docker
里的镜像，所以构建完成后还要导入 K8S Containerd 的 `k8s.io` 命名空间。

```bash
apt-get update
apt-get install -y docker.io git
systemctl enable --now docker
docker info
```

`docker info` 能打出 Server Version 即成功。

### 2. 安装 Kubernetes

为简单起见，下面用 KubeClipper 安装 Kubernetes。

```bash
curl -fsSL https://kubeclipper.oss-ap-southeast-1.aliyuncs.com/get-kubeclipper.sh | KC_REGION=cn bash -
kcctl deploy
```

然后用本机节点创建名为 `demo` 的单节点集群。`--untaint-master` 去掉 master 的 `NoSchedule`
污点，实验 Pod 才能调度上来。

```bash
NODE=$(kcctl get node -o yaml | grep ipv4DefaultIP: | sed "s/ipv4DefaultIP: //")
echo "$NODE"
kcctl create cluster --master "$NODE" --name demo --untaint-master
```

`create cluster` 是异步的。过一两分钟再看：

```bash
kubectl get nodes
kcctl get cluster
```

成功的标志：唯一节点 `Ready`，角色是 control-plane；`kcctl get cluster` 里 `demo` 为 `Running`。

### 3. 取得源码

```bash
git clone https://github.com/duicikeyihangaolou/training-python-public.git /root/training-python-public
ln -sfn /root/training-python-public/demo/ms-lab /root/ms-lab
cd /root/ms-lab
ls scripts/build-load.sh scripts/deploy.sh
```

下文的 `/root/ms-lab` 就是这个目录。两个脚本都能列出来即成功。

### 4. 从源码构建镜像并导入 containerd

`scripts/build-load.sh` 做三件事：从公开镜像站拉取基础镜像，在本机用源码 `docker build` 出
`ms-lab/*:dev`，再 `docker save | ctr -n k8s.io images import` 导入 Kubernetes 使用的
containerd。不要设置 `KIND_CLUSTER`。

镜像和依赖走这些公开地址，直连 Docker Hub 或官方 PyPI 在国内经常超时或只有百 KB/s：

| 内容                                                          | 地址                                             | 谁在用                                                                          |
| ------------------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------------------------------------- |
| Maven、JRE、Python、Redis、Nacos、Jaeger、Prometheus、Grafana | `docker.m.daocloud.io`（`DOCKER_MIRROR`）        | `build-load.sh`。Dockerfile 里的私有仓库地址会被这个变量盖掉                    |
| Maven 依赖                                                    | `https://maven.aliyun.com/repository/public`     | `maven-settings.xml`                                                            |
| pip 依赖                                                      | `https://pypi.tuna.tsinghua.edu.cn/simple`       | Python 三个服务的 Dockerfile                                                    |
| torch CPU wheel                                               | `https://mirrors.aliyun.com/pytorch-wheels/cpu/` | 脚本先下载到 `model-service/wheels/`，再 COPY 进镜像。容器内下载经常只有百 KB/s |

`eclipse-temurin:17-jre` 在 DaoCloud 上可能长时间只有数
KB/s。先换源拉好并打上脚本认识的标签，脚本发现本机已有该标签就不再拉：

```bash
docker pull --platform linux/amd64 docker.1ms.run/library/eclipse-temurin:17-jre
docker tag docker.1ms.run/library/eclipse-temurin:17-jre eclipse-temurin:17-jre
```

然后构建。Java 五个服务加 Python 三个服务，再加上基础设施镜像，常见 **30–90 分钟**。中间 CPU
会打满，不要同时再开别的重进程。

```bash
cd /root/ms-lab
export DOCKER_MIRROR=docker.m.daocloud.io
unset KIND_CLUSTER
bash scripts/build-load.sh
```

结束后确认镜像在 containerd 的 `k8s.io` 里。这是 containerd 存放镜像的命名空间，不是 Kubernetes 的
`ms-lab`。

```bash
ctr -n k8s.io images ls | grep -E 'ms-lab/|nacos|redis|jaeger|prometheus|grafana'
```

能看到这些名字即成功。只在 `docker images` 里有、`k8s.io` 里没有，Pod 会 `ImagePullBackOff`。

只重打某一个模块时（仍然不要设 `KIND_CLUSTER`）：

```bash
JAVA_MODULES="order-service" PY_MODULES=none bash scripts/build-load.sh
kubectl -n ms-lab rollout restart deploy/order-service
```

`JAVA_MODULES=none` 会跳过全部 Java 模块。

### 5. 拉起应用

集群和镜像都就绪之后，用清单把整套服务拉起来。`deploy.sh` 会创建宿主机目录
`/data/ms-lab`（order-service 的 hostPath），再依次 apply
命名空间、基础设施、RBAC、应用和观测组件，并等待滚动完成。

```bash
cd /root/ms-lab
unset KIND_CLUSTER
bash scripts/deploy.sh
kubectl -n ms-lab get pods
```

冷启动时部分 Java Pod 可能被 liveness 重启几次，以最终 Ready 为准。大约 14 个 Pod 为
`Running`。部署结束后再等约 **20–30s** 再跑冒烟。

### 6. 验收入口

NodePort 绑在**节点 IP** 上。在这台机器上验收时用内网 IP，不要用 `127.0.0.1`。

```bash
export MS_LAB_HOST=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
echo "$MS_LAB_HOST"
curl -sS -o /dev/null -w "%{http_code}\n" "http://${MS_LAB_HOST}:30888/health"
```

从自己的电脑打开页面时，用这台机器的公网 IP，并在安全组放行
`30888`、`30848`、`30890`、`30891`、`30892`。

```text
http://${MS_LAB_HOST}:30888/health     → Gateway，期望 200
http://${MS_LAB_HOST}:30848/nacos/     → Nacos
http://${MS_LAB_HOST}:30890            → Grafana（admin/admin）
http://${MS_LAB_HOST}:30891            → Jaeger
http://${MS_LAB_HOST}:30892            → Prometheus
```

```bash
cd /root/ms-lab
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/smoke-e2e.sh
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/chaos.sh
```

`smoke-e2e.sh` 里对 order-service 的 `kubectl port-forward` 仍指向 `127.0.0.1`，那段不用改。改的是
NodePort（30888 等）的主机名。

### 7. 检查清单

- [ ] `docker info` 成功
- [ ] `kubectl get nodes` 唯一节点 Ready，且可调度（master 已 untaint）
- [ ] `kcctl get cluster` 中 `demo` 为 Running
- [ ] `ctr -n k8s.io images ls` 能看到 `ms-lab/` 以及 nacos、redis、jaeger、prometheus、grafana
- [ ] `kubectl -n ms-lab get pods` 约 14 个 Ready
- [ ] `curl http://$MS_LAB_HOST:30888/health` 返回 200
- [ ] 浏览器能打开 Gateway、Grafana、Jaeger

### 8. 内存

- **16 GiB**：构建和跑全套 Pod 都比较稳。构建期间不要再开别的重进程。
- **14 GiB**：可以跑，构建时更要避免并行的重任务。
- **8 GiB**：构建或 14 个 Pod 同时跑都可能 OOM，实验不稳定。
- Namespace ResourceQuota 的 `requests.memory: 20Gi` 是上限，不是一开始就占满。

---

## 0. 阅读指南

### 0.1 状态标记

| 标记       | 含义                                          |
| ---------- | --------------------------------------------- |
| **待实跑** | 代码与脚本已完成，尚未在集群上验证            |
| **仅讲义** | 讲义讲解或白板环节，无 lab 脚本、无自动化断言 |

> 讲义里的 Seata、Kafka、Milvus、Triton、ELK、GPU 压测不在本环境。

### 0.2 一个栈的组成（14 个 Pod）

| 组件                                                   | 语言       | 作用                                                        | 大纲        |
| ------------------------------------------------------ | ---------- | ----------------------------------------------------------- | ----------- |
| `gateway`                                              | Java       | Spring Cloud Gateway、JWT、`X-Canary` / `X-Experiment`      | §4          |
| `order-service` / `inventory-service` / `user-service` | Java       | Feign、Nacos 热更新、Outbox、幂等                           | §2 §3 §6 §8 |
| `recommend-bff`                                        | Java       | 调 Python 模型服务；超时 + 非 null 降级；可选智能路由       | §11 §13     |
| `recommend` / `recommend-canary`                       | **Python** | **BentoML + PyTorch(CPU)** 排序模型 v1 / v2，热加载         | §9 §11      |
| `ai-governor`                                          | **Python** | `/route` 线性回归智能路由，`/scale` Prophet 扩缩容建议      | §10         |
| `aiops-detector`                                       | **Python** | 阈值告警、STL 残差、IsolationForest 日志、Trace 根因 `/rca` | §12         |
| `nacos` `redis` `jaeger` `prometheus` `grafana`        | —          | 基础设施                                                    | §3 §6 §7    |

Python 的 `recommend*` 不注册到 Nacos（BentoML 无 Nacos 客户端）；Java 侧用 K8s DNS 调用，Nacos
里只有 Java 服务。

### 0.3 章节 × 语言 × 落点总览

| 大纲章节 | 主题                    | 语言                    | 落点                                                                           |
| -------- | ----------------------- | ----------------------- | ------------------------------------------------------------------------------ |
| §1       | 拆分与选型讨论          | —                       | 讲义                                                                           |
| §2.1     | Feign 调库存            | Java                    | `order-service` → `inventory-service`                                          |
| §2.2     | gRPC                    | —                       | 讲义                                                                           |
| §2.3     | 异步消息                | Java                    | Outbox + Redis Streams                                                         |
| §3       | Nacos 注册 / 配置热更新 | Java                    | Nacos + `@RefreshScope`                                                        |
| §4       | Gateway / JWT / 灰度头  | Java                    | `gateway`                                                                      |
| §5       | 熔断降级                | Java                    | Feign 超时降级 + chaos                                                         |
| §6       | 事务消息                | Java                    | JDBC Outbox + Redis Stream                                                     |
| §7       | 链路 / 指标 / 日志      | Java                    | Jaeger（4 个 Java 服务 + Python 均可见）/ Prometheus / Grafana，日志聚合仅讲义 |
| §8       | 幂等 / 金丝雀           | Java                    | `inventory-service`、`recommend` / `recommend-canary`                          |
| §9       | 模型服务化              | Python                  | `model-service`（BentoML + PyTorch）、模型热加载                               |
| §10      | 智能路由 / 弹性伸缩     | Python                  | `ai-governor`：线性回归 `/route`、Prophet `/scale`                             |
| §11      | 推荐链路 + A/B          | Java 编排 + Python 排序 | `recommend-bff` → `recommend*`                                                 |
| §12      | AIOps                   | Python                  | `aiops-detector`：阈值 / STL / IsolationForest / `/rca`                        |
| §13      | 综合演示与故障注入      | 混合                    | `chaos.sh`                                                                     |

### 0.4 学员观察验收清单

在本机 `ms-lab`（或讲师演示投屏）上确认下列现象（打勾即可）。

| 时段    | 大纲    | 学员应看见 / 能说清                                                             | 入口                     |
| ------- | ------- | ------------------------------------------------------------------------------- | ------------------------ |
| D1 上午 | §2.1    | 下单返回 `CREATED`，库存 `RESERVED`                                             | Gateway `30888`          |
| D1 上午 | §3      | Nacos 里有 Java 服务实例；改连接池后**不重启**响应里 pool 变化                  | Nacos `30848` + 下单响应 |
| D1 下午 | §4      | 带 JWT 才能过网关；响应头可见 `X-Canary` / `X-Experiment`                       | Gateway                  |
| D1 下午 | §5      | chaos 后出现 `"degraded": true`（非 null）                                      | 讲师跑 `chaos.sh` 前半   |
| D1 下午 | §6      | Redis Stream / Outbox 侧有 `order.created`（讲师展示即可）                      | 讲师投屏                 |
| D1 下午 | §7      | Jaeger 中一条链路：`gateway → order → inventory/user`                           | Jaeger `30891`           |
| D2 上午 | §8      | 同一幂等键第二次为 `DUPLICATE`；金丝雀约 3–20/100                               | Gateway + 统计           |
| D2 上午 | §9–§10  | 推荐响应带 `model_sha`；reload 后 sha 变且 Pod 未重启；`/route` `/scale` 有结果 | Gateway + 讲师 exec      |
| D2 下午 | §11–§12 | A/B 分数随实验头变化；`/rca` top1 指向故障服务                                  | Gateway + AIOps          |
| D2 下午 | §13     | `chaos.sh` 跑到 `CHAOS OK`，能按顺序说出降级、根因、路由和推荐兜底              | 讲师投屏                 |

---

## 1. 环境与访问

> 按上文 [练习环境搭建](#练习环境搭建) 使用 KubeClipper 集群。NodePort 用**节点内网 IP**
> （`MS_LAB_HOST`），不要用 `127.0.0.1`。

**访问约定**：

- NodePort 走节点 IP。在虚拟机上用 InternalIP；从外面访问用公网 IP，并放行安全组。
- `127.0.0.1:<NodePort>` 在这台机器上会 connection refused。
- ClusterIP 服务（`ai-governor`、`aiops-detector`、`recommend*`）用\
  `kubectl -n ms-lab exec deploy/<name> -- ...`（`smoke-e2e.sh` / `chaos.sh` 已封装）。

| 服务       | NodePort | URL                                          |
| ---------- | -------- | -------------------------------------------- |
| gateway    | 30888    | `http://${MS_LAB_HOST}:30888`                |
| nacos      | 30848    | `http://${MS_LAB_HOST}:30848/nacos/`         |
| grafana    | 30890    | `http://${MS_LAB_HOST}:30890`（admin/admin） |
| jaeger     | 30891    | `http://${MS_LAB_HOST}:30891`                |
| prometheus | 30892    | `http://${MS_LAB_HOST}:30892`                |

---

## 2. 基线探测与部署

> 自己搭建按文首 [练习环境搭建](#练习环境搭建)：先装 Kubernetes，再从源码 `build-load.sh`，最后
> `deploy.sh`。 不要加 `KIND_CLUSTER`。本班现有学员机已经装好，不要在那些机器上重跑构建。\
> 下面的探测数字和命令是一次实录，机器规格和 Kubernetes 版本与现在的单节点 `demo`
> 不同，步骤以文首为准。

### 2.1 基线探测

在这台机器上执行：

```bash
hostname; nproc; free -h | head -2; df -h / | tail -1
kubectl get nodes -o wide
kubectl get ns | head
kubectl get ns ms-lab 2>&1 || true
```

| 项                | 值                                                                                                 |
| ----------------- | -------------------------------------------------------------------------------------------------- |
| OS                | Ubuntu 24.04.x LTS，内核 `6.8.0-100-generic`                                                       |
| CPU / 内存 / 磁盘 | **64 vCPU / 62 GiB** / 1.8T                                                                        |
| K8s               | v1.35.0，单节点 `ubuntu2404`，containerd 1.7.29                                                    |
| 镜像限制          | Docker Hub 直连可能超时；`export DOCKER_MIRROR=docker.m.daocloud.io`；本机无 JDK/Maven，用容器构建 |

### 2.2 同步 / 构建 / 部署

下面整段是一次实录。自己从零搭建时按文首做；本班现成学员机不要重跑 `rsync` 和 `build-load.sh`。

```bash
cd /root/ms-lab
export DOCKER_MIRROR=docker.m.daocloud.io
bash scripts/build-load.sh   # Java：容器内 Maven；Python：aiops-detector / ai-governor / model-service；全部 ctr import
bash scripts/deploy.sh       # apply 00 → 10 → 40-rbac → 30 → 50，等待所有 Deployment rollout
kubectl -n ms-lab get pods
```

只构建部分模块：`JAVA_MODULES="order-service" PY_MODULES=none bash scripts/build-load.sh`（`JAVA_MODULES=none`
跳过 Java）。

**实测 Pod（全部 Running；14 个）**

```text
ai-governor-...         1/1  Running  0
aiops-detector-...      1/1  Running  0
gateway-...             1/1  Running  2
grafana-...             1/1  Running  0
inventory-service-...   1/1  Running  1
jaeger-...              1/1  Running  0
nacos-...               1/1  Running  0
order-service-...       1/1  Running  4
prometheus-...          1/1  Running  0
recommend-...           1/1  Running  0
recommend-bff-...       1/1  Running  2
recommend-canary-...    1/1  Running  0
redis-...               1/1  Running  0
user-service-...        1/1  Running  2
```

Java 服务的 `RESTARTS` 1–4 次是**14 个 Pod 同时冷启动**时 liveness 在启动慢时杀过几次（节点上 Nacos
占 CPU），之后稳定；验收只要求 Ready。

**资源占用（`kubectl top` + ResourceQuota，实测）**

| 项                           | 值                                                                                                            |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------- |
| ResourceQuota `ms-lab-quota` | pods 14/40；requests.memory 4288Mi/20Gi；limits.memory 10752Mi/28Gi                                           |
| 内存实际占用                 | Nacos ≈1.07Gi；Java 服务 200–380Mi；`recommend*` 各 ≈375Mi；`ai-governor` ≈116Mi；`aiops-detector` ≈139Mi     |
| 镜像大小                     | `model-service` **≈1.32GB**（torch CPU）；`aiops-detector` ≈587MB；`ai-governor` ≈493MB；Java 服务 ≈370–420MB |

### 2.3 镜像构建注意（Python）

| 问题                                       | 处理                                                                                                                                                                                                                                                   |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `docker build` 内访问 pypi.org 慢/超时     | 三个 Python Dockerfile 已设 `PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple` + `PIP_TRUSTED_HOST`；`model-service` 钉死 `bentoml==1.3.22` 与 OTel 包，避免依赖回溯                                                                             |
| `download.pytorch.org` 在容器内只有百 KB/s | `build-load.sh` 先在**宿主机**用 `curl` 从 `mirrors.aliyun.com/pytorch-wheels/cpu` 下 `torch-2.5.1+cpu` wheel 到 `model-service/wheels/`，Dockerfile `COPY` 后用 `pip -f /wheels` 安装；没有本地 wheel 才回退网络（实测宿主机 17MB/s，容器内 160KB/s） |
| 误装 CUDA 版 torch（数 GB）                | 只装 `torch==2.5.1+cpu`，两条网络路径都失败时构建失败                                                                                                                                                                                                  |
| Python 基础镜像                            | `docker pull docker.m.daocloud.io/library/python:3.11-slim` 后 tag 为 `ms-lab/python:3.11-slim`                                                                                                                                                        |

---

## 3. Day 1 · 第 1–7 节（大纲 §1–§7）

第一天 7 节，上午 3 节、下午 4 节。命令在学员机 `/root/ms-lab` 上跑，`MS_LAB_HOST` 用节点
InternalIP。

| 时段       | 节 | PPT   | 验收                                                      | 本节      |
| ---------- | -- | ----- | --------------------------------------------------------- | --------- |
| Day 1 上午 | 1  | 1–15  | 白板：不超过 5 个上下文，订单头和订单行在同一个聚合       | §3.1      |
| Day 1 上午 | 2  | 16–20 | `code=CREATED`，`inventory.code=RESERVED`                 | §3.2      |
| Day 1 上午 | 3  | 21–23 | `/health` 的 `pool.maxSize` 变为 30，Pod `RESTARTS` 不变  | §3.3      |
| Day 1 下午 | 4  | 24–28 | 不带 token 返回 401；响应头有 `X-Canary`，`u1` 为 `false` | §3.4–§3.5 |
| Day 1 下午 | 5  | 29–31 | `"degraded": true`，`code=INVENTORY_UNAVAILABLE`          | §3.6      |
| Day 1 下午 | 6  | 32–35 | `XLEN order.created` 至少为 1                             | §3.7      |
| Day 1 下午 | 7  | 36–38 | Jaeger 里一条下单链路：gateway → order → inventory / user | §3.8      |

### Day 1 上午 · 第 1–3 节

### 3.1 第 1 节 · Day 1 上午 · 为什么拆（仅讲义）

订单 / 库存 / 用户拆分练习（§1.2.2）为讨论题，无 lab
脚本。落地到代码即服务边界：`gateway`、`order-service`、`inventory-service`、`user-service`。

投屏确认容器在跑，以及网关把容器端口 `8080` 映射到节点端口 `30888`：

```bash
kubectl -n ms-lab get pods
kubectl -n ms-lab get pod -l app=order-service \
  -o jsonpath='{.items[0].spec.containers[0].image}{"\n"}'
kubectl -n ms-lab get svc gateway
```

订单服务镜像为 `ms-lab/order-service:dev`，Service 为 `8080:30888/TCP`。白板约 10 分钟，画出不超过 5
个上下文，订单头和订单行留在同一个聚合，至少标出 2 个异步事件。

### 3.2 第 2 节 · Day 1 上午 · 怎么通信

#### 3.2.1 §2.1.2 Feign 调库存（Java）

`order-service` 通过 OpenFeign 调 `inventory-service`，Feign `readTimeout≈800ms`，超时返回 **非
null** 降级体。冷启动后第一次预留可能要数秒，先预热三次再下单。

```bash
export MS_LAB_HOST=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
for _ in 1 2 3; do
  kubectl -n ms-lab exec deploy/order-service -- sh -c \
    'curl -s -m 20 -o /dev/null -X POST -H "Content-Type: application/json" -d "{\"qty\":1}" http://inventory-service:8080/api/inventory/sku-1/reserve' || true
done
TOKEN=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u1"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -s -X POST "http://${MS_LAB_HOST}:30888/api/orders" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"userId":"u1","sku":"sku-1","qty":1}'
```

验收看 `code=CREATED`、`inventory.code=RESERVED`。`pool.maxSize` 跟着第 3 节发布的 Nacos
配置走，不必等于下面这份旧实录里的 20。库存被拖慢之后的降级留到第 5 节。

JWT 下单（Gateway → order → user / inventory）的返回形状：

```json
{
  "ok": true,
  "code": "CREATED",
  "orderId": "Of08a8ee22322",
  "amountCents": 1000,
  "pool": {"minIdle": 5, "maxSize": 20},
  "inventory": {"ok": true, "code": "RESERVED", "remaining": 497}
}
```

慢调用 / Fallback 见 §3.6（chaos）。

#### 3.2.2 §2.2 gRPC（仅讲义，仍是第 2 节）

gRPC vs REST 性能对比、ProtoBuf IDL 为讲义演示，不进默认 lab。

#### 3.2.3 §2.3 异步消息（Java，仍是第 2 节）

事件走 **Redis Streams** 作课堂等价 Kafka，真实 Kafka / RocketMQ 不在默认部署。详见 §3.7。

### 3.3 第 3 节 · Day 1 上午 · 发现与配置

#### 3.3.1 §3.1 Nacos 注册发现

Nacos standalone + `prefer-ip-address`。注册到 Nacos 的有 `order-service` / `inventory-service` /
`user-service` / `recommend-bff` / `gateway`；Python 的 `recommend*` 不注册。

> Gateway `lb://` 依赖 Nacos 时课堂不稳，故**课堂路由用 K8s DNS**，Nacos 仍注册供控制台演示。

```bash
kubectl -n ms-lab get pods
kubectl -n ms-lab logs deploy/order-service --tail=20
kubectl -n ms-lab describe pod -l app=order-service | head
curl -s "http://${MS_LAB_HOST:?先 export 节点 InternalIP}:30848/nacos/v1/ns/service/list?pageNo=1&pageSize=30"
```

注册进去的是
`gateway`、`user-service`、`recommend-bff`、`inventory-service`、`order-service`。控制台圈出订单、库存、用户、网关即可。Python
的 `recommend*` 不在这份名单里。

#### 3.3.2 §3.2.2 连接池热更新（Nacos DataId，）

`order-service` 通过 `spring.config.import: optional:nacos:order-service.yaml` 读取配置，池参数由
`OrderPoolProperties`（`@RefreshScope` + `@ConfigurationProperties("order.pool")`）持有，`/health`
返回当前 `pool.maxSize`。

```bash
# Nacos 仅在内容变化时推送，所以用 31 → 30 交替发布
# MS_LAB_HOST 用节点 InternalIP，见文首。在 /root/ms-lab 下执行
cd /root/ms-lab
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/publish-nacos-config.sh 31
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/publish-nacos-config.sh 30
kubectl -n ms-lab port-forward svc/order-service 38081:8080 >/tmp/pf-order.log 2>&1 &
PF=$!
for _ in $(seq 1 30); do
  BODY=$(curl -sf -m 2 http://127.0.0.1:38081/health || true)
  echo "$BODY"
  echo "$BODY" | grep -q '"maxSize":30' && break
  sleep 1
done
kill "$PF" 2>/dev/null || true
wait "$PF" 2>/dev/null || true
kubectl -n ms-lab get pod -l app=order-service
```

**验收**：`/health` 的 `pool.maxSize` 在 30 秒内变为
`30`，`kubectl -n ms-lab get pod -l app=order-service` 的 `RESTARTS`
不变。**兜底**：`POST /admin/reload` 只改当前 Pod 内存。

实测输出（`smoke-e2e.sh`）：

```text
published order-service.yaml max-size=31 min-idle=5
published order-service.yaml max-size=30 min-idle=5
order pool maxSize=30
restartCount unchanged: 4
```

> Nacos standalone 每次容器启动都清空 Derby，所以要先发布配置再看 `/health`。

### Day 1 下午 · 第 4–7 节

### 3.4 第 4 节 · Day 1 下午 · 网关与安全（Java）

`gateway`（Spring Cloud Gateway）完成 JWT 验签，透传用户头并注入 `X-Canary` / `X-Experiment`，按
`userId` 稳定分桶。这两个头由 gateway 写在**响应**上，`curl -D` 打 `/api/orders` 就能看到。网关在
`beforeCommit` 里把这两个头写回响应。

```bash
HOST="${MS_LAB_HOST:?先 export 节点 InternalIP}"
curl -s -D - -o /dev/null -X POST "http://${HOST}:30888/api/orders" \
  -H 'Content-Type: application/json' \
  -d '{"userId":"u1","sku":"sku-1","qty":1}'
TOKEN=$(curl -sf -X POST "http://${HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u1"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -s -D - -o /dev/null -X POST "http://${HOST}:30888/api/orders" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"userId":"u1","sku":"sku-1","qty":1}'
```

不带 token 为 `401`，响应体为空。带 token 为 `200`，响应头有 `X-Canary` 和 `X-Experiment`。`u1`
稳定为 `X-Canary: false`、`X-Experiment: ranker_v2`；再请求一次这两个头不变。

### 3.5 第 4 节 · Day 1 下午 · 灰度头

灰度头 `X-Canary` 由网关按 `userId.hashCode()` 对 100 取模决定，小于 `canary.percent`（默认 10）为
`true`。同一个人每次结果相同。第 4 节确认响应头里有它，并且 `u1` 为 `false`。一百个用户里大约 10% 为
`true` 的统计在讲义第 8 节。

### 3.6 第 5 节 · Day 1 下午 · 熔断降级与 chaos（Java）

```bash
cd /root/ms-lab
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/chaos.sh
```

脚本对 `svc/inventory-service` 注入 `latency=2000ms`，连续下单 12 笔。Feign readTimeout≈800ms，返回
**非 null** 降级体。第一天看到终端打出 `inventory chaos OK`，并且响应里有 `"degraded": true` 和
`code=INVENTORY_UNAVAILABLE`，就可以停（Ctrl+C）。脚本后半是第二天的根因分析和推荐故障注入，完整跑通在讲义第
13 节。无论停在哪里，退出时都会 `trap` 清零延迟。整段脚本退出码为 0。

库存超时这条路径的 `code` 是 `INVENTORY_UNAVAILABLE`。Sentinel 直接拦截下单时的 `code` 是
`ORDER_DEGRADED`。

实测摘录：

```json
{"code":"INVENTORY_UNAVAILABLE","ok":false,"degraded":true,
 "message":"feign.RetryableException: Read timed out executing POST http://inventory-service:8080/api/inventory/sku-2/reserve",
 "inventory":{"ok":false,"code":"INVENTORY_UNAVAILABLE","degraded":true}}
```

> Java 主路径为 Feign 超时降级；Sentinel RT 降级规则为辅。`chaos.sh` 后半段还会注入 Python
> 故障，完整跑通在讲义第 13 节。

### 3.7 第 6 节 · Day 1 下午 · 事务消息 / Outbox（Java）

采用 **JDBC Outbox + Redis Streams**（未上 Seata AT）。订单与 Outbox 事件同事务写入，事件投递到
Redis Stream `order.created`。先按第 2 节下一单，再看这条流：

```bash
kubectl -n ms-lab exec deploy/redis -- redis-cli XLEN order.created
kubectl -n ms-lab exec deploy/redis -- redis-cli XREVRANGE order.created + - COUNT 1
```

**验收**：`XLEN order.created` 至少为 1，最近一条的 `orderId`
对得上刚下的那单。杀掉进程之后事件还在。

### 3.8 第 7 节 · Day 1 下午 · 可观测性

#### 3.8.1 §7.1 / §7.3.2 链路追踪（Jaeger，）

**全部 Java 服务**（`gateway` / `order-service` / `inventory-service` / `user-service` /
`recommend-bff`）都接入 `micrometer-tracing-bridge-otel` + `opentelemetry-exporter-otlp`，经 OTLP
HTTP 发到 `jaeger:4318`；`order-service` 另加 `feign-micrometer`，Feign 调用会带
`traceparent`，所以一次下单在 Jaeger 里是 `gateway → order-service → inventory-service/user-service`
的**一条完整链路**。这是 §12.3 根因分析的数据基础。

```bash
curl -s "http://${MS_LAB_HOST:?先 export 节点 InternalIP}:30891/api/services"
```

实测输出：

```text
{"data":["order-service","recommend","jaeger-all-in-one","inventory-service","recommend-bff","user-service","gateway"],"total":7,...}
```

注意其中的 `recommend` 是 **Python 的 BentoML 服务**（OTel 服务名 `recommend`）。`/api/services`
只列出已经导出过 trace 的服务。还没打过推荐时名单里可以没有
`recommend`；打过一次之后会出现。第一天在 Jaeger
UI（`http://${MS_LAB_HOST}:30891`）里点开一次下单，服务应包含
`gateway`、`order-service`、`inventory-service`、`user-service`。下单 span 的名字是
`http post /api/orders`。健康检查 span 是 `/actuator/health`，条数很多。

#### 3.8.2 §7.2 指标与 Grafana

Grafana 与 Prometheus 同 ns，NodePort **30890**，数据源 `Prometheus`（`http://prometheus:9090`）由
ConfigMap 预置，不预置仪表盘。Prometheus 抓取：Java 服务 `/actuator/prometheus`，Python `recommend*`
的 `/metrics`（含自定义 `recommend_requests_total` / `recommend_latency_seconds`）。

```bash
curl -s "http://${MS_LAB_HOST:?先 export 节点 InternalIP}:30890/api/health"
curl -s -u admin:admin "http://${MS_LAB_HOST:?先 export 节点 InternalIP}:30890/api/datasources"
```

实测：`datasources: ['Prometheus']`。课堂在 Explore 里输入
`sum by (status) ({__name__=~"orders_total(_total)?"})`。序列会随下单增加，同一条查询能看到
`status="ok"` 和 `status="error"`。

> **踩坑**：Grafana 首次启动要做数据库迁移，在本节点约需 5–10 分钟，期间 readiness 为
> 0/1，不是故障。

#### 3.8.3 §7.3 日志聚合（仅讲义）

ELK 不在课堂默认部署；课堂用结构化 JSON 日志代替。§12.1 的日志异常检测直接读 Pod 日志。

---

## 4. 第二天的命令在讲义里

第二天第 8–14 节的实现、代码落点、课堂命令和验收写在讲义各节的「课堂 / 演示 / 实验」。

| 节                  | 讲义                                                                                                                       |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| 8 幂等与 10% 金丝雀 | [八、微服务高级模式与云原生部署](./learning-microservices-in-2-days.md#八微服务高级模式与云原生部署)                       |
| 9 模型热加载        | [九、AI 模型服务化基础（模型即服务）](./learning-microservices-in-2-days.md#九ai-模型服务化基础模型即服务)                 |
| 10 路由与伸缩       | [十、AI 辅助微服务治理（智能路由与弹性伸缩）](./learning-microservices-in-2-days.md#十ai-辅助微服务治理智能路由与弹性伸缩) |
| 11 推荐与实验       | [十一、智能推荐系统微服务实战](./learning-microservices-in-2-days.md#十一智能推荐系统微服务实战)                           |
| 12 检测与根因       | [十二、AIOps 实践：智能异常检测与根因分析](./learning-microservices-in-2-days.md#十二aiops-实践智能异常检测与根因分析)     |
| 13 综合闭环         | [十三、综合项目演示：AI 原生微服务系统](./learning-microservices-in-2-days.md#十三综合项目演示ai-原生微服务系统)           |
| 14 综合题           | [十四、课程总结与延展](./learning-microservices-in-2-days.md#十四课程总结与延展)                                           |

**修订**：实验环境为 KubeClipper 单节点 Kubernetes（集群 `demo`，containerd）。去掉 kind
安装、`kind create` 和 `KIND_CLUSTER=ms-lab`。NodePort 使用节点 InternalIP。本文 §3 是第一天第 1–7
节的验收命令。网关把 `X-Canary` / `X-Experiment` 写进响应头。库存超时降级的 `code` 是
`INVENTORY_UNAVAILABLE`。第二天第 8–14 节的实现和课堂命令在讲义对应章节的「演示」。
