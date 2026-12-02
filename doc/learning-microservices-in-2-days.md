# 基于微服务的分布式架构实现

**目标**：

1. 学员掌握从单体到微服务的“架构选型”与“服务边界划分”，能讲清并验收服务通信、注册配置、网关安全、容错弹性、分布式事务与可观测性
2. 具备将 AI 模型（推荐、异常检测）封装为微服务、理解智能路由与 AIOps 落地路径的能力。

**时长**：2 天。

**前置知识**：熟悉 HTTP/REST 概念；会用浏览器与终端（或能跟讲师操作）；了解
Docker「镜像/容器」。熟悉 Spring Boot / Redis 或消息队列 / K8s 更佳。

**主线项目**：电商订单系统微服务改造（订单 / 库存 / 用户 / 账户）。

**辅线项目**：智能推荐 + 异常检测（AI 模型服务化与 AIOps）。

**交付侧重**：架构选型、服务治理、分布式一致性、可观测性、AI 模型服务化落地。

### Demo 介绍

学员机上已经跑着唯一的一套系统，Kubernetes 命名空间 `ms-lab`，大约 14 个 Pod。代码在
[`../demo/ms-lab/`](../demo/ms-lab/)。它是一个小电商：人来下单，系统先确认用户、再占库存、再记下这笔订单；旁边有一条推荐（“你可能还想看”的商品列表），以及看着这条链路是否出问题的运维服务。

用户只接触网关。浏览器或 curl 打到节点的 `30888`，后面的服务都在集群内部互相调用。

| 服务                             | 它负责什么                                                                                                                                                                                                                                                                                |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `gateway`                        | 大门。校验登录令牌（JWT），并给请求盖上灰度头 `X-Canary`、实验头 `X-Experiment`。`canary.percent` 默认是 10：`userId.hashCode()` 对 100 取模，小于 10 就写成 `true`，否则 `false`（[`AuthHeaderFilter`](../demo/ms-lab/gateway/src/main/java/com/mslab/gateway/AuthHeaderFilter.java)）。 |
| `user-service`                   | 用户。下单前确认这个用户在。                                                                                                                                                                                                                                                              |
| `inventory-service`              | 库存。按 SKU 预留数量；同一个幂等键来第二次，不再扣。                                                                                                                                                                                                                                     |
| `order-service`                  | 订单。接住「我要买」之后，用 Feign 去问用户和库存，自己写入订单。库存太慢就返回一份明确的降级结果，不把线程一直占着。                                                                                                                                                                     |
| `recommend-bff`                  | 推荐的 Java 入口。把请求转给后面的 Python 排序服务；超时或失败时仍返回一份商品列表，并标上已降级。                                                                                                                                                                                        |
| `recommend` / `recommend-canary` | 两套排序模型，v1 和 v2。网关按用户把大约一成流量分到 canary。                                                                                                                                                                                                                             |
| `ai-governor`                    | 看着两个排序实例谁更快，并按流量预测该起几个副本。默认只给建议。                                                                                                                                                                                                                          |
| `aiops-detector`                 | 看着订单成功率、日志和调用链，判断是不是出了故障、故障更像出在哪一个服务。                                                                                                                                                                                                                |

一次下单是：`gateway` → `order-service` → `user-service` 与
`inventory-service`。一次推荐是：`gateway` → `recommend-bff` → `recommend` 或 `recommend-canary`。

旁边还有基础设施：`nacos` 存 Java 服务的名单和可热更新的配置；`redis`
存幂等键，以及「订单已创建」这条事件；`jaeger` 看一条请求走过哪些服务；`prometheus` 与 `grafana`
看指标。Python 的推荐服务不注册到 Nacos，Java 用 Kubernetes 里的服务名调用它们。

Python 排序服务先按热度召回 12 个候选，再给每个打分、按分数从高到低排，越靠前越推荐，最后取前 8
个。v1 和 v2 权重不同，同一用户两边的顺序可以不同。超时或失败时 `recommend-bff` 不再用这个分数，返回
`sku-1` 到 `sku-8`（分数为
0）并标上已降级（[`service.py`](../demo/ms-lab/model-service/service.py)）。

账户管余额、冻结、扣款；流水是账户上的一笔记账，例如「这笔订单冻结了多少」。讲义单体在下单时顺手记下这笔流水。拆开后账户是单独的服务，订单成功要用消息通知它记账，避免订单有了、流水丢了。这套正在跑的
demo 没有账户 Pod，Redis 里的 `order.created` 只是代替那条通知。

各服务怎么配合、主要接口和目录见 [`../demo/ms-lab/README.md`](../demo/ms-lab/README.md)。

### 文档怎么用

| 资产                                                                                   | 角色                                                                                                                    |
| -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| 本讲义                                                                                 | **教什么**：原理 → 选型 → 配置/代码 → 踩坑 → 实操验收                                                                   |
| 大纲源文件                                                                             | 日程与模块清单（东方瑞通 2 天大纲）                                                                                     |
| [`../demo/ms-lab/`](../demo/ms-lab/)                                                   | **练什么（唯一教学栈）**：K8s `ms-lab`，Java Spring Cloud（§1–§8）+ Python 模型服务 / 智能路由 / AIOps（§9–§12）        |
| [`learning-microservices-in-2-days-lab.md`](./learning-microservices-in-2-days-lab.md) | **环境与第一天实录**：练习环境搭建，以及 §1–§7 的命令和实测。第二天 §8–§14 的实现、代码和课堂命令在本讲义各节的「演示」 |

> **课堂运行时**：**Kubernetes**。上机命令在各节「演示」。 **Day 1 与 Day 2 §8 用 Java，Day 2 §9–§12
> 用 Python**，§13 混合串联，全部在同一个命名空间 `ms-lab` 里（14 个 Pod）。环境搭建和第一天 §1–§7
> 的实录在 [`learning-microservices-in-2-days-lab.md`](./learning-microservices-in-2-days-lab.md)。

```mermaid
flowchart TB
  subgraph day1 [Day1_微服务核心]
    Split[拆分与选型]
    Comm[REST_gRPC_消息]
    Disc[Nacos配置]
    GW[Gateway安全]
    Res[Sentinel韧性]
    Tx[分布式事务]
    Obs[可观测性]
  end
  subgraph day2 [Day2_AI进阶]
    Adv[幂等蓝绿]
    Model[模型服务化]
    AIGov[智能路由伸缩]
    Rec[推荐链路]
    AIOps[异常检测根因]
    Capstone[综合演示]
  end
  Split --> Comm --> Disc --> GW --> Res --> Tx --> Obs
  Obs --> Adv --> Model --> AIGov --> Rec --> AIOps --> Capstone
```

双主线在系统中的落点：

| 主线     | 核心服务                           | 关键能力                                  |
| -------- | ---------------------------------- | ----------------------------------------- |
| 电商订单 | order / inventory / user / account | Feign、Gateway、Sentinel、Seata、事务消息 |
| 智能推荐 | recall / rank / rearrange          | Milvus、ONNX、BentoML/Triton、A/B         |
| 智能运维 | detector / scaler / router         | 隔离森林、Prophet、Trace 根因             |

---

## 总览

### 原理主线（七层）

| 层                   | 讲授核心                         | 对应章节                                                                                                       |
| -------------------- | -------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| **① 为什么拆**       | 单体瓶颈、演进代价、过度拆分反例 | [§1](#一架构演进与微服务设计哲学)                                                                              |
| **② 怎么通信**       | REST / gRPC / 异步事件           | [§2](#二服务通信restgrpc-与异步消息)                                                                           |
| **③ 怎么找到与配置** | 注册发现、健康检查、配置热更新   | [§3](#三服务发现与配置管理)                                                                                    |
| **④ 怎么守门**       | 网关、限流、JWT/OAuth2、灰度标识 | [§4](#四网关与安全防线)                                                                                        |
| **⑤ 怎么扛住**       | 雪崩、熔断、降级、幂等、发布策略 | [§5](#五容错与弹性resilience4j-与-sentinel) [§8](#八微服务高级模式与云原生部署)                                |
| **⑥ 怎么一致**       | 强一致 AT vs 最终一致事务消息    | [§6](#六分布式事务强一致性与最终一致性)                                                                        |
| **⑦ 怎么看见 + AI**  | 三支柱观测；模型服务化；AIOps    | [§7](#七可观测性指标链路与日志) [§9](#九ai-模型服务化基础模型即服务)–[§13](#十三综合项目演示ai-原生微服务系统) |

### 章节与 2 天路线

| 半天 · 章节                                                                                     | 学完能做到                                                                                                                                                                              | 全员看到                                                                                                                             | 选做跟做                                            |
| ----------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------- |
| **D1 上午** · [§1](#一架构演进与微服务设计哲学)–[§3](#三服务发现与配置管理)                     | 能画出订单域如何拆成订单、库存、用户、账户，并说明这样拆的理由。能说清 Feign 负责服务之间怎么调用，Nacos 负责服务如何被发现、配置如何热更新。能分清 REST、gRPC 和消息各自适合什么场景。 | 一起讨论拆分方案。看到订单通过 Feign 调通下游，并看到 Nacos 上改完配置后，连接池参数热更新生效。                                     | 自己跟做一遍 Feign 调用和连接池热更新命令。         |
| **D1 下午** · [§4](#四网关与安全防线)–[§7](#七可观测性指标链路与日志)                           | 能讲清网关如何做统一入口和 JWT 校验，熔断与降级如何挡住下游故障，以及 Seata AT 和事务消息各自解决什么一致性问题。能在 Jaeger 里指出一次下单经过了哪些服务。                             | 看到带灰度头的请求打到对应实例。库存被拖慢后，下单返回带错误码的降级结果。Outbox 表里能看到待发送事件。Jaeger 上能点开这条下单链路。 | 自己跟做灰度请求头，或运行 chaos 脚本触发一次降级。 |
| **D2 上午** · [§8](#八微服务高级模式与云原生部署)–[§10](#十ai-辅助微服务治理智能路由与弹性伸缩) | 能说明幂等键怎样避免重复下单，金丝雀为什么只放一小部分流量，模型怎样热加载而不重启进程，以及预测扩容比「CPU 已经很高再扩」早在哪里。也能说出这些做法各自容易踩的坑。                    | 同一请求重复提交时不会重复落单。大约 10% 的流量进入金丝雀实例。模型 reload 之后版本号变了，Pod 没有重启。                            | 自己统计金丝雀流量比例，并跟做一次模型 reload。     |
| **D2 下午** · [§11](#十一智能推荐系统微服务实战)–[§14](#十四课程总结与延展)                     | 能把推荐的召回、排序、重排串起来，并说明 A/B 如何分流量。能解释智能告警在看什么，以及 `/rca` 给出的根因入口是什么。能按一次用户访问，复述从下单、推荐、告警到扩容的整条路径。           | 看到 A/B 两组返回的差异，看到告警被触发，并在故障注入之后复盘熔断、路由切换和告警是否一起发生。                                      | 自己查看 A/B 日志，并调用 `/rca` 做一次验收。       |

### 软硬件预装环境

整个实验跑在一套 Kubernetes 集群上。每个微服务是一个独立进程，各自占一个 Pod；Nacos、Redis、Jaeger
这些配套组件也是单独的 Pod。搭建步骤见
[`learning-microservices-in-2-days-lab.md` · 练习环境搭建](./learning-microservices-in-2-days-lab.md#练习环境搭建)。

| 角色            | 要求（摘要）                                                                                                | 说明                                                                            |
| --------------- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| **学员机**      | Ubuntu 24.04；内存 **≥ 16 GiB**（14 GiB 可跑，8 GiB 不稳）                                                  | KubeClipper 集群 `demo`；Namespace `ms-lab`                                     |
| **软件**        | 一套 Kubernetes 即可：可以是 Kind 这种在本机 Docker 里启动的实验集群，或者也可以是一台完整安装的 Kubernetes | 本班用 KubeClipper 安装单节点 K8S，运行时是 containerd；Docker 只用来构建镜像。 |
| **IDE（可选）** | VS Code 等                                                                                                  | 打开 `demo/ms-lab` 看代码，不必本地 Run 全套                                    |
| **验收**        | `MS_LAB_HOST` = 节点 InternalIP                                                                             | gateway `30888` · grafana `30890` · jaeger `30891`                              |

**学员一键自检**（把 `MS_LAB_HOST` 换成节点内网 IP）：

```text
http://${MS_LAB_HOST}:30888/health     → 期望 200 / ok
http://${MS_LAB_HOST}:30890            → Grafana 登录页（admin/admin）
http://${MS_LAB_HOST}:30891            → Jaeger UI
```

### 不覆盖内容

- Istio / Linkerd 完整生产落地（仅讲选型边界与中小团队教训）
- 多活 / 异地容灾详细设计
- 训练大模型本身（只讲推理服务化与治理）
- 商业 APM（Dynatrace / New Relic）深度对比
- 完整 CI/CD 平台搭建（仅给流水线清单思路）
- 学员本机不用 Docker Compose，而是用 Kubernetes；应用都放在命名空间 `ms-lab` 里

### 参考

1. [Docker 快速入门](https://gitee.com/dev-99cloud/lab-openstack/tree/master/src/docker-quickstart)
2. [K8S 知识整理](https://gitee.com/dev-99cloud/training-kubernetes/blob/master/doc/class-01-Kubernetes-Administration.md)，[最佳实践](https://gitee.com/duicikeyihangaolou/lab-kubernetes/blob/master/doc/kubernetes-best-practices.md)
3. [云原生和 Istio 实践](https://gitee.com/duicikeyihangaolou/lab-istio/blob/master/doc/istio-best-practices.md)
4. [机器学习](https://blog.wuwenxiang.net/Machine-Learning)
5. [神经网络原理](https://www.3blue1brown.com/lessons/neural-networks)，[PyTorch 小网络](https://docs.pytorch.org/tutorials/beginner/blitz/neural_networks_tutorial.html)，[BentoML 封装](https://docs.bentoml.com/en/latest/get-started/hello-world.html)
6. [AI 运维](https://gitee.com/duicikeyihangaolou/lab-ai/blob/master/docs/aiops.md)
7. [SRE 黄金信号](https://gitee.com/duicikeyihangaolou/training-python/blob/master/doc/we-know-sre-golden-signals.md)

[返回总览](#总览)

---

## 第一天 · 上午：微服务基础与通信治理

**上午目标**：建立「为何拆、怎么拆、怎么连、怎么配」的完整认知；全员完成拆分讨论与 Feign/Nacos
**验收**（看见调用成功、热更新生效即可）。配置跟做列为选做。

---

## 一、架构演进与微服务设计哲学

![微服务逻辑架构：客户端经 API 网关访问领域服务，服务拥有独立数据并经消息中间件解耦](./images/microservices/azure-microservices-logical.png)

> **图 1.**
> 本课要落地的目标形态：入口在网关，领域服务各自拥有数据库，跨域协作走消息，观测与编排作为横切能力。
>
> Reference:
> [Microservices architecture style](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/microservices)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `images/microservices-logical.svg`。

示例：OpenStack 的分布式架构：<https://www.openstack.org/software/>

### 1.1 从单体到微服务：演进代价与误判案例

#### 为什么单体会「突然」扛不住

典型电商订单单体（单一 Spring Boot 进程）在早期很香：一个仓库、一次部署、本地事务
`ACID`。压力上来后，瓶颈往往不是「开发业务逻辑的程序员不够」，而是：

| 瓶颈类型      | 表现                               | 单体里为什么难解                                                                   |
| ------------- | ---------------------------------- | ---------------------------------------------------------------------------------- |
| 连接池/线程池 | 下单接口 P99 飙升，Tomcat 线程打满 | 库存、支付、积分逻辑耦合在同一进程，无法按热点独立扩容                             |
| 数据库锁      | `inventory` 行锁等待、死锁         | 所有域共享一张库甚至一张大表，热点业务对象状态变更时会反复加锁，后面的请求只能排队 |
| 发布耦合      | 改积分规则也要全量发版             | 回归面大，变更窗口会很长                                                           |
| 故障半径      | 推荐模块 OOM → 下单全挂            | 无隔离边界                                                                         |

**判断口诀**：先问「哪个资源先到瓶颈、哪个变更最频繁、哪个故障最不能连带核心业务一起宕机？」。

三问落到不同模块，就按模块拆：库存服务需要单独扩容，积分服务需要单独发布，推荐服务与下单服务隔开。订单头和明细是同一笔事务，留在订单服务里。

![单体一次失败的发布会挡住所有团队，微服务中单个服务的失败不阻断其它服务上线](./images/microservices/azure-cicd-monolith-vs-microservices.png)

> **图 2.**
> 对应上文「发布耦合」：单体共享一个发布候选，任一团队失败则整包不能上线；拆开后各服务有自己的发布路径。
>
> Reference:
> [CI/CD for microservices architectures](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `images/cicd-monolith.png`。

#### 1.1.1 方案：单体订单系统（Spring Boot）的并发瓶颈分析

**场景**：`POST /api/orders` 同步完成：校验用户 → 扣库存 → 写订单 → 记账户流水。

```java
@Transactional
public Order createOrder(CreateOrderRequest req) {
    User user = userRepo.findById(req.userId());          // DB
    inventoryService.deduct(req.skuId(), req.qty());      // 同行锁
    Order order = orderRepo.save(Order.from(req, user));  // DB
    accountService.freeze(user.getId(), order.getAmount()); // DB
    return order;
}
```

**压测观察点**（课堂用 wrk / JMeter）：

```bash
# 示例：对单体下单接口加压
wrk -t4 -c100 -d30s -s create_order.lua http://localhost:8080
```

这个压测是单体下单：对 `http://localhost:8080` 打 4 个线程、100 个并发、持续 30 秒，脚本是
`create_order.lua`。

关注：

1. **应用线程**：`tomcat.threads.busy` 是否逼近 max。
2. **DB**：`Innodb_row_lock_waits`、慢查询是否集中在 `inventory`。
3. **火焰图**：CPU 是否耗在 JSON 序列化 / 远程调用假同步（若单体已暗含 HTTP
   调用）。这个不一定出现。行锁等待时线程是堵住的，CPU
   往往不高。只有序列化很重，或者单体里面还同步调了别的 HTTP，火焰图才会耗在 JSON 或那次调用上。

**课堂结论板**：把「能垂直扩容的」与「必须拆开才能扩的」分开写——例如静态资源与只读商品详情可先缓存；扣库存与下单写路径才是拆分候选。

#### 1.1.2 经验分享：过度拆分导致分布式事务爆炸

> **踩坑 Callout · 过度拆分**
>
> - **背景**：某零售中台把「订单」拆成 OrderHeader、OrderItem、OrderPrice、OrderPromo、OrderLog
>   五个独立服务，每个服务独立库。
> - **现象**：创建一个订单要跨 5 个服务 + 2PC/TCC；下单 P99 从 80ms 涨到
>   900ms+；大促时事务协调器成为单点。
> - **根因**：按「表」拆而不是按「业务能力 /
>   限界上下文」拆；把本可同聚合内强一致的数据拆到分布式事务里。
> - **补救**：合并回 Order
>   聚合（头+行+价税同库同事务）；促销计价改为领域服务同进程调用；跨上下文（库存、账户）才用最终一致。
> - **原则**：微服务个数 ∝ 独立演进速度与团队边界，**不是** ∝ 表的张数。判断标准见 §1.2。

**演进代价清单**（拆之前必须签字确认）：

| 代价       | 说明                       | 缓解                               |
| ---------- | -------------------------- | ---------------------------------- |
| 运维复杂度 | 部署单元、配置、密钥暴涨   | 平台化（K8s + GitOps）、统一可观测 |
| 分布式事务 | 本地 `@Transactional` 失效 | 先尽量同库；再 Saga / 事务消息     |
| 联调成本   | 契约、版本、环境一致性     | 契约测试、消费方驱动（CDC）        |
| 延迟叠加   | 一次用户请求多跳 RPC       | 并行调用、异步化、BFF 聚合         |

![绞杀者模式四步：门面分流、逐步搬迁、下线遗留系统、最后去掉门面](./images/microservices/azure-strangler-fig.png)

> **图 3.**
> 从单体迁到微服务时，用门面把流量在遗留系统与新服务之间切分，按能力逐块搬，而不是一次重写。
>
> Reference:
> [Strangler Fig pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/strangler-fig-pattern.svg`。

---

### 1.2 微服务拆分方法论

**基本原则**：模块内部高内聚，模块之间低耦合。落到变更上就是：因同一原因、在同一时间修改的放进同一个服务；因不同原因修改的分开。

Chris Richardson 在 _Microservices Patterns_ 第 2 章把下面三条用作拆分指导：

- **单一职责（SRP）**：一个服务只含一小簇强相关功能，内聚、可测、一个小团队拿得下。
- **共同闭包（CCP）**：一次需求变化只改一个服务。必须锁步发布的一组服务是分布式单体。
- **低耦合**：只通过 API 暴露能力，实现可以换，调用方不用跟着改。

找边界有两条路，结果常常重合：

- **按业务能力**：企业为了产生价值而做的事，如订单管理、库存管理。能力比「怎么做」稳定，切出来的架构也更稳。
- **按子域**：一个模型生效的范围叫限界上下文（见 §1.2.1）。同一个词出了边界可以是另一个意思。

拆成独立进程之后还要守住四条：强一致的数据留在同一聚合，不共享库表；依赖不要成环；一次变更不强迫别的服务一起发布；两个服务必须互相活着才能工作，就合成一个。服务要能独立发布、部署、运行和测试，并至少含一项完整业务。个数跟着独立演进速度和团队边界走，不跟着表的张数走。

> Reference:
>
> - 高内聚、低耦合：W. P. Stevens, G. J. Myers, L. L. Constantine, “Structured Design,” _IBM Systems
>   Journal_ 13(2), 1974, pp.
>   115–139。[doi:10.1147/sj.132.0115](https://doi.org/10.1147/sj.132.0115)。教材本：E. Yourdon, L.
>   L. Constantine, _Structured Design_, Prentice-Hall, 1979。
> - 按变更理由放在一起（单一职责、共同闭包）：Robert C. Martin, _Clean Architecture_, Prentice Hall,
>   2017, ch.
>   13。作者对单一职责的说明：[The Single Responsibility Principle](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html)。
> - 上面三条指导原则，以及按业务能力 / 按子域：Chris Richardson, _Microservices Patterns_, Manning,
>   2018, ch.
>   2。[Decompose by business capability](https://microservices.io/patterns/decomposition/decompose-by-business-capability)、[Decompose by subdomain](https://microservices.io/patterns/decomposition/decompose-by-subdomain)。
> - 限界上下文；聚合是一致性边界：Eric Evans, _Domain-Driven Design_, Addison-Wesley, 2003。
> - 数据归服务所有：Martin Fowler, James Lewis,
>   [“Microservices”](https://martinfowler.com/articles/microservices.html), 2014，其中
>   Decentralized Data Management、Organized around Business Capabilities。
> - 依赖无环：Robert C. Martin, _Clean Architecture_, 2017, ch. 14，Acyclic Dependencies Principle。
> - 独立部署、藏住实现：Sam Newman, _Building Microservices_, 2nd ed., O’Reilly, 2021。
> - 粒度下界（独立、内聚、完备），以及必须互相可用就合并：周志明，《凤凰架构》，[边界：微服务的粒度](https://icyfenix.cn/methodology/forward-msa/granularity.html)。上界对齐团队：Melvin
>   E. Conway, [“How Do Committees Invent?”](http://www.melconway.com/Home/Committees_Paper.html),
>   _Datamation_, April 1968。

#### 1.2.1 领域驱动设计（DDD）的轻量落地：限界上下文与聚合根

课堂只取 DDD 的「能落地的 20%」：

| 概念                          | 一句话                               | 订单场景例子                                                                     |
| ----------------------------- | ------------------------------------ | -------------------------------------------------------------------------------- |
| 限界上下文（Bounded Context） | 同一套术语只在边界内成立             | 「订单」上下文里的 User 只是下单人快照，不是 HR 的员工                           |
| 聚合根（Aggregate Root）      | 一致性边界入口，外部只能通过它改内部 | `Order` 根；OrderLine（订单里的一行商品明细）不对外暴露写接口                    |
| 领域事件                      | 事实已发生，供其他上下文订阅         | `OrderPaid`（这张订单已经付过款）、`InventoryReserved`（这件商品的库存已经预留） |
| 防腐层（ACL）                 | 翻译外部模型，避免污染本域           | 对接支付渠道的状态码映射                                                         |

补充：「防腐层」是 Domain-Driven Design 里 Anti-Corruption Layer 的通行译法。支付渠道说
`TRADE_SUCCESS`，老系统说
00。这些词若直接写进订单代码，订单就得跟着别人的状态码和字段走，自己的「已支付」反而不干净。中间加一层，只负责把外部说法翻译成本域的说法，外面的模型就腐化不到里面。中文把这层隔离叫做防腐层。

**推荐拆分结果（本课主线）**：

```text
[User Context]     用户注册、登录、收货地址
[Order Context]    下单、取消、状态机（聚合根 Order）
[Inventory Context] SKU 库存、预留、释放
[Account Context]  余额、冻结、扣款
[Rec Context]      推荐召回/排序（辅线，可晚于主线引入）
```

**上下文映射**：

```mermaid
flowchart LR
  UserSvc[UserService] -->|用户校验_同步| OrderSvc[OrderService]
  OrderSvc -->|预留库存_同步或消息| InvSvc[InventoryService]
  OrderSvc -->|冻结金额_消息优先| AccSvc[AccountService]
  OrderSvc -->|OrderCreated事件| RecSvc[RecommendService]
```

![微服务模式地图：绞杀者、网关卸载与路由聚合、BFF、边车、事件总线、防腐层](./images/microservices/azure-microservices-patterns.png)

> **图 4.**
> 和上文限界上下文配套：对外用网关，对接遗留系统用防腐层，跨上下文用事件总线，而不是共享库表。
>
> Reference:
> [Design patterns for microservices](https://learn.microsoft.com/en-us/azure/architecture/microservices/design/patterns)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `images/microservices-patterns.png`。

**同步 vs 异步选择**：

| 调用             | 建议                | 理由                             |
| ---------------- | ------------------- | -------------------------------- |
| 下单前读用户状态 | 同步（短超时）      | 需要立即失败                     |
| 扣减库存         | 同步或「预留+确认」 | 强业务约束，但可用预留降低长事务 |
| 积分、推荐刷新   | 异步事件            | 可最终一致                       |
| 账单流水         | 事务消息 / Outbox   | 避免「订单成功、流水丢失」       |

#### 1.2.2 方案：基于订单/库存/用户场景的拆分练习（10 分钟）

**目标**：小组产出一张上下文图 + 「同步/异步」标注。

**步骤**：

1. 列出用户故事：注册、浏览、加购、下单、支付回调、缺货取消。
2. 把名词圈成候选实体，合并同生命周期的实体到同一聚合。
3. 标出跨聚合的每次交互：同步 RPC 或领域事件。
4. 指出至少一处「若拆开会引入分布式事务」的边界，并给出合并或最终一致方案。

**验收标准**：

- [ ] 不超过 5 个上下文（本课约束）
- [ ] Order 聚合边界清晰（头+行同上下文）
- [ ] 至少 2 个异步事件，且写明消费失败怎么办（重试 / 死信 / 人工）

**点评清单**：有没有按层拆（Controller/Service 各一服务）？有没有把查询模型强行拆成写服务？

---

### 1.3 微服务技术选型对比（Spring Cloud / Kubernetes / Service Mesh）

| 能力           | Spring Cloud                        | Kubernetes 原生            | Service Mesh（Istio 等）         |
| -------------- | ----------------------------------- | -------------------------- | -------------------------------- |
| 服务发现       | Nacos / Eureka 等                   | Service + Endpoints        | 与 K8s 集成，边车感知            |
| 负载均衡       | 客户端（Spring Cloud LoadBalancer） | Service kube-proxy / IPVS  | 边车 L7                          |
| 熔断限流       | Sentinel / Resilience4j             | 需应用或网关               | 边车策略 + 可选 Wasm             |
| 配置           | Nacos / Apollo                      | ConfigMap/Secret（偏静态） | 与配置中心配合                   |
| 可观测         | 应用埋点 + Micrometer               | metrics-server 等          | 自动指标/部分追踪                |
| 学习与运维成本 | 中（偏开发）                        | 中（偏平台）               | 高（平台+网络）                  |
| 适合团队       | 中小 Java 团队快速治理              | 已上 K8s、多语言           | 多语言、强统一流量治理、有平台组 |

![本课 Spring Cloud 栈：组件演进与 Gateway、Nacos、OpenFeign、Sentinel 关系](./images/microservices/spring-cloud-course-stack.png)

> **图 5.** 上半是治理能力的实现更迭；下半是本课默认栈。Gateway / OpenFeign / LoadBalancer 走 Spring
> Cloud 编程模型，Nacos / Sentinel 是对应能力的开源实现，**不是**云厂商产品课。

![Spring Cloud 进程内 SDK 与 Istio 边车架构对照](./images/microservices/spring-cloud-vs-istio.png)

> **图 6.** 同一类治理问题，落点不同：本课把发现、调用、熔断放在**应用进程内**；Istio 把流量治理放到
> **Envoy 边车 + istiod**。对照 §1.3 选型表与 §1.3.1。

![Kubernetes 集群：控制面与工作节点上的 kubelet、kube-proxy 和 Pod](./images/microservices/k8s-components.png)

> **图 7.** 课堂运行时落在这张图的工作节点上：控制面调度，节点上的 kubelet 拉起 Pod，kube-proxy 提供
> Service 负载均衡。
>
> Reference: [Cluster Architecture](https://kubernetes.io/docs/concepts/architecture/)，Kubernetes
> Documentation。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> [components-of-kubernetes.svg](https://kubernetes.io/images/docs/components-of-kubernetes.svg)。

![Istio 边车模式：数据面 Envoy 代理服务流量，控制面 istiod 下发发现、配置与证书](./images/microservices/istio-architecture.png)

> **图 8.** Istio 官方架构细图（控制面 / 数据面）。先看图 6 的对比结论，需要细节时再展开本图。
>
> Reference: [Istio Architecture](https://istio.io/latest/docs/ops/deployment/architecture/)，Istio
> authors。许可
> [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)（[istio.io 仓库](https://github.com/istio/istio.io)）。原图
> [arch.svg](https://istio.io/latest/docs/ops/deployment/architecture/arch.svg)。

**本课默认选型**：

- **开发态治理**：Spring Cloud 编程模型 + Gateway + OpenFeign/LoadBalancer + Nacos + Sentinel（见图
  5）
- **课堂运行态**：**Kubernetes `ms-lab`**（Java 主干落实上述治理；Day2 模型/AIOps 用 Python；见
  [`demo/ms-lab`](../demo/ms-lab/)）
- **Mesh**：不作为默认；用图 6 讲清与进程内 SDK 的差异，再决定何时值得上

#### 1.3.1 经验分享：中小团队盲目上 Service Mesh 的教训

> **踩坑 Callout · 盲目上 Mesh**
>
> - **背景**：20 人研发团队，业务 Java 为主，已有 Spring Cloud Gateway + Sentinel，为了「云原生」上
>   Istio。
> - **现象**：边车吃掉显著 CPU/内存；证书轮换与升级导致间歇 503；排障要从业务日志切到 envoy
>   日志，MTTR 变长。
> - **根因**：Mesh 解决的是**多语言统一流量治理与复杂发布**；团队痛点其实是「业务超时与慢
>   SQL」，Mesh 帮不上忙却增加平面。
> - **补救**：回退到 Gateway + 应用内 Sentinel；把精力投入可观测与数据库治理；待出现 3+
>   语言栈且平台组编制到位再评估 Mesh。
> - **选型检查表**：是否有专职平台？是否多语言？是否已有网关/限流不够用？三项两否 → 先不上 Mesh。

**§1 小结**：拆分先看高内聚、低耦合，边界用限界上下文；技术栈匹配团队能力；Mesh
是能力放大器也是复杂度放大器。

**第 1 节课堂**（PPT 第 1–15 页。验收：白板上下文图）

- 镜像是打好的程序和依赖，只读。容器是它跑起来的一个进程。本课一个微服务就是一个容器。容器里听
  8080，外面用节点上的 `30888` 访问网关。
- 单体先扛不住的是资源：连接池和线程池、库存行锁、发布耦合、故障半径。三问：哪个资源先到瓶颈，哪个变更最频繁，哪个故障不能把下单一起拖死。
- 基本原则见上文
  §1.2：模块内部高内聚，模块之间低耦合。一次变更只打一个服务；强一致的数据留在同一个聚合。按表拆成五个订单服务，一次下单就变成分布式事务。
- 绞杀者：门面分流，按能力逐块搬。本课边界是用户、订单、库存、账户。查用户用同步；积分和推荐用事件；账单流水用事务消息。
- Spring Cloud 管进程内治理，Kubernetes 管这些容器怎么跑。Mesh
  先问三件：有没有专职平台、是不是多语言、现有网关和限流是不是已经不够。有两项不满足，就先不上。

### 演示

投屏一个正在跑的订单服务：

```bash
kubectl -n ms-lab get pods
kubectl -n ms-lab get pod -l app=order-service -o jsonpath='{.items[0].spec.containers[0].image}{"\n"}'
kubectl -n ms-lab get svc gateway
```

第一行是容器在跑，第二行是它用的镜像。Service 上能看到容器端口 `8080` 映射到节点端口 `30888`。

### 实验

白板约 10 分钟，没有脚本。画出不超过 5 个上下文，订单头和订单行留在同一个聚合，至少标出 2
个异步事件。

**白板参考**：

```mermaid
flowchart LR
  subgraph orderCtx ["订单上下文"]
    direction TB
    subgraph agg ["聚合 Order"]
      direction LR
      head["订单头"]
      line["订单行"]
    end
  end

  user["用户上下文<br/>注册、登录、地址"]
  inv["库存上下文<br/>SKU、预留、释放"]
  acc["账户上下文<br/>余额、冻结、扣款"]
  rec["推荐"]
  points["积分"]

  orderCtx -->|"同步 · 查用户"| user
  orderCtx -->|"同步 · 预留库存"| inv
  orderCtx -->|"事务消息 · 账单流水"| acc
  orderCtx -->|OrderCreated| rec
  orderCtx -->|OrderPaid| points
```

推荐和积分放在事件订阅一侧。消费失败先重试，再进死信，最后人工处理。

[返回总览](#总览)

---

## 二、服务通信：REST、gRPC 与异步消息

### 通信选型总表

| 模式      | 典型技术                  | 延迟 | 耦合          | 适用                     |
| --------- | ------------------------- | ---- | ------------- | ------------------------ |
| 同步 REST | OpenFeign + JSON          | 中   | 契约 URL/字段 | 查询、简单命令、对外 API |
| 同步 gRPC | ProtoBuf + HTTP/2         | 低   | IDL 强契约    | 内网高频、流式、多语言   |
| 异步消息  | RabbitMQ / Kafka + Stream | 可变 | 事件 schema   | 最终一致、削峰、扇出     |

---

### 2.1 同步通信：Feign + 负载均衡

#### 声明式客户端在做什么

Feign 把「HTTP 调用」收成接口方法；配合 Spring Cloud LoadBalancer，按服务名从注册中心解析实例。

```java
@FeignClient(name = "inventory-service", path = "/api/inventory",
             fallbackFactory = InventoryFallbackFactory.class)
public interface InventoryClient {
    @PostMapping("/{skuId}/reserve")
    ReserveResult reserve(@PathVariable("skuId") String skuId,
                          @RequestBody ReserveRequest req);
}
```

#### 2.1.1 方案：声明式 HTTP 客户端的最佳实践（异常处理、超时重试）

**必须显式配置的三项**：

```yaml
spring:
  cloud:
    openfeign:
      client:
        config:
          inventory-service:
            connectTimeout: 200
            readTimeout: 800
            loggerLevel: BASIC
          default:
            connectTimeout: 300
            readTimeout: 1000
```

**重试原则**（避免重试风暴，详见 §8）：

| 请求类型                        | 可否自动重试          | 说明                   |
| ------------------------------- | --------------------- | ---------------------- |
| GET 查询                        | 可以（限次数 + 退避） | 需保证幂等             |
| POST 扣库存                     | 默认不要              | 除非有幂等键           |
| 幂等 POST（带 Idempotency-Key） | 可以                  | 与 §8 Redis 幂等表配合 |

**异常处理推荐结构**：

```java
@Component
public class InventoryFallbackFactory implements FallbackFactory<InventoryClient> {
    @Override
    public InventoryClient create(Throwable cause) {
        return (skuId, req) -> {
            log.warn("inventory reserve fallback, sku={}, cause={}", skuId, cause.toString());
            // 返回明确业务结果，禁止返回 null（见 §5.2.2）
            return ReserveResult.rejected("INVENTORY_UNAVAILABLE");
        };
    }
}
```

**最佳实践清单**：

1. 每个下游独立超时，禁止全局 10s「一刀切」。
2. Fallback 返回**可编译的业务对象**，并带错误码。
3. 透传 `X-Request-Id` / `traceparent`，便于 §7 串联。
4. 对 4xx 与 5xx 分开度量：4xx 多半是契约/参数，不应熔断成「下游挂了」。

#### 2.1.2 方案：配置 Feign 客户端调用库存服务（10 分钟）

**目标**：订单服务通过 Feign 调用库存 `reserve`，超时 800ms，失败走 Fallback。

**步骤**：

1. 在 order-service 引入 `spring-cloud-starter-openfeign`，启动类加 `@EnableFeignClients`。
2. 编写 `InventoryClient` 与 `ReserveRequest` / `ReserveResult` DTO（字段与库存 API 对齐）。
3. 按上文 YAML 配置 `inventory-service` 的 connect/readTimeout。
4. 实现 `InventoryFallbackFactory`，失败返回 `rejected`。
5. 用 Postman/curl 调下单；再按 §3.1.1 用 `ctr -n k8s.io tasks pause` 冻住库存容器，确认走 Fallback
   而非线程挂死。

**验收标准**：

- [ ] 正常路径返回 200 且库存减少
- [ ] 暂停库存后，订单接口在 ~1s 内返回明确错误码，线程池不耗尽
- [ ] 日志中有 `inventory reserve fallback`

**ms-lab 等价验收**（gateway → order → inventory）：

```bash
# MS_LAB_HOST 为节点 InternalIP
TOKEN=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u1"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -sf -X POST "http://${MS_LAB_HOST}:30888/api/orders" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"userId":"u1","sku":"sku-1","qty":1}' | python3 -m json.tool
# 期望 ok=true, inventory.code=RESERVED
```

---

### 2.2 高性能 gRPC：IDL 定义与协议选型

![gRPC：客户端 stub 与服务端通过 Protobuf 请求和响应通信](./images/microservices/grpc-concept.png)

> **图 9.** IDL 生成的 stub 把远程方法伪装成本地调用。课堂里 Java 订单服务与 Python
> 推荐服务可以用同一份 proto 对接。
>
> Reference: [Introduction to gRPC](https://grpc.io/docs/what-is-grpc/introduction/)，gRPC
> authors。许可
> [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)（[grpc.io 仓库](https://github.com/grpc/grpc.io)）。原图
> [landing-2.svg](https://grpc.io/img/landing-2.svg)。

#### 何时用 gRPC

- 内网服务间、QPS 高、payload 中等偏大（列表、特征向量）。
- 需要双向流 / 服务端流（推送推理进度）。
- 多语言客户端（Java 订单 + Python 推荐）。

对外公网 API、浏览器直连，仍优先 REST/JSON（或 gRPC-Web，成本更高）。

#### 2.2.1 方案：基于 ProtoBuf 的订单查询服务改造

```protobuf
syntax = "proto3";
package order.v1;

service OrderQuery {
  rpc GetOrder (GetOrderRequest) returns (Order);
  rpc ListOrdersByUser (ListOrdersRequest) returns (stream Order);
}

message GetOrderRequest { string order_id = 1; }
message ListOrdersRequest { string user_id = 1; int32 page_size = 2; }
message Order {
  string order_id = 1;
  string user_id = 2;
  string status = 3;
  int64 amount_cents = 4;
}
```

服务端骨架（概念）：

```java
@GrpcService
public class OrderQueryService extends OrderQueryGrpc.OrderQueryImplBase {
    @Override
    public void getOrder(GetOrderRequest req, StreamObserver<Order> obs) {
        var entity = repo.findById(req.getOrderId())
            .orElseThrow(() -> Status.NOT_FOUND.asRuntimeException());
        obs.onNext(toProto(entity));
        obs.onCompleted();
    }
}
```

**契约演进规则**：字段只增不改语义；用 `reserved` 冻结删除号；重大不兼容升 `order.v2`。

#### 2.2.2 性能对比：gRPC vs REST（带实测数据）

课堂同机实测参考量级（具体数字随环境变化，讲清**相对关系**）：

| 场景            | REST/JSON    | gRPC/Protobuf         | 观察                         |
| --------------- | ------------ | --------------------- | ---------------------------- |
| 小对象查询 ~1KB | QPS 基准 1.0 | QPS ~1.3–1.8          | 序列化与 HTTP/2 多路复用占优 |
| 中等列表 ~50KB  | 基准 1.0     | QPS ~1.5–2.5          | JSON 解析 CPU 明显           |
| 高并发短连接    | 连接开销大   | 复用连接更稳          | 注意 LB 对 HTTP/2 支持       |
| 浏览器调试      | 友好         | 需 grpcurl / BloomRPC | 运维工具链要补齐             |

```bash
# REST
wrk -t4 -c100 -d20s http://localhost:8080/api/orders/O1001
# gRPC（示例）
ghz --insecure --proto order.proto --call order.v1.OrderQuery/GetOrder \
  -d '{"order_id":"O1001"}' -c 100 -z 20s localhost:9090
```

**选型口诀**：对外 REST；对内热点与多语言 gRPC；已经 REST 且 QPS 够用 → 别为微优化强迁。

---

### 2.3 异步消息：RabbitMQ / Kafka 事件驱动

| 维度     | RabbitMQ             | Kafka              |
| -------- | -------------------- | ------------------ |
| 模型     | 队列 / 交换器        | 日志型分区 Topic   |
| 吞吐     | 中高                 | 很高               |
| 回溯消费 | 弱                   | 强（按 offset）    |
| 顺序     | 单队列内可           | 分区内有序         |
| 典型     | 任务、通知、复杂路由 | 事件流、削峰、分析 |

订单场景建议：

- **订单状态变更、通知**：RabbitMQ 或 Kafka 均可。
- **双 11 特征流、推荐异步推理**：Kafka（见 §9.3）。
- **事务消息**：RocketMQ 事务消息或 Kafka + Outbox（见 §6）。

![事件驱动：生产者把事件送入摄取层，再扇出到多个消费者](./images/microservices/azure-event-driven.png)

> **图 10.**
> 订单状态变更走这条路：订单服务是生产者，积分、推荐、通知是互相独立的消费者，中间不互相调用。
>
> Reference:
> [Event-driven architecture style](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/event-driven)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `images/event-driven.svg`。

#### 2.3.1 经验分享：订单状态同步因消息堆积导致的线上事故

> **踩坑 Callout · 消息堆积**
>
> - **背景**：支付成功发 `OrderPaid`，下游 5
>   个消费者（积分、推荐、发票、短信、数据分析）共用一个慢消费者逻辑混在热点组。
> - **现象**：大促支付洪峰后，订单中心显示已支付，用户 App「我的订单」仍显示待支付长达 30+
>   分钟；客服工单暴涨。
> - **根因**：① 消费端同步调用外部短信网关，拖慢整组；② 分区数/并发不足；③ 无滞后告警（lag）。
> - **补救**：拆消费组职责；慢 IO 改为异步再投递；监控 `consumer lag`
>   与死信队列；对查询侧提供「以订单库状态为准」的短缓存失效。
> - **预防**：每个事件定义 SLA（如支付状态可见 ≤ 5s）；压测消费速率 ≥ 生产峰值 × 1.5。

#### 2.3.2 方案：Spring Cloud Stream 实现事件驱动架构

```yaml
spring:
  cloud:
    stream:
      bindings:
        orderPaid-out-0:
          destination: order.paid
          content-type: application/json
        orderPaid-in-0:
          destination: order.paid
          group: inventory-compensator
      kafka:
        binder:
          brokers: localhost:9092
```

```java
@Bean
public Consumer<OrderPaidEvent> orderPaid() {
    return event -> inventoryService.confirmReserve(event.orderId(), event.items());
}

// 发送侧
streamBridge.send("orderPaid-out-0", OrderPaidEvent.from(order));
```

**至少要有的配套**：

1. **幂等消费**（§8.1）：同一 `eventId` 只处理一次。
2. **死信**：重试耗尽进 DLQ，人工/自动回放。
3. **Outbox（推荐）**：先写业务库 Outbox 表，再异步发消息，避免「库成功、消息丢」。

**§2 小结**：同步要管超时与 Fallback；gRPC 赢在内网热点；异步要管 lag、幂等与死信。

**第 2 节课堂**（PPT 第 16–20 页。验收：`code=CREATED`，`inventory.code=RESERVED`）

- [`@PostMapping`](../demo/ms-lab/order-service/src/main/java/com/mslab/order/InventoryClient.java)
  是对外的
  URL。[`readTimeout: 800`](../demo/ms-lab/order-service/src/main/resources/application.yml)
  是最多等 800 毫秒。Feign 接口按这个形状去调库存。响应 JSON 里的 `code`、`ok`
  就是要看的字段（[`InventoryApplication`](../demo/ms-lab/inventory-service/src/main/java/com/mslab/inventory/InventoryApplication.java)）。
- REST 适合查询和对外 API，gRPC 适合内网高频和多语言，消息适合削峰和最终一致。gRPC
  本节只停在这一句。
- 库存单独设连接超时 200 毫秒、读超时 800 毫秒。失败返回带错误码的对象。查询可以有限重试；扣库存的
  POST 默认不重试，除非带幂等键。幂等放在第二天 §8.1。
- 消息传的是已经发生的事实。真正发出去的事件放在第 6 节。

### 演示

参考
[`InventoryClient`](../demo/ms-lab/order-service/src/main/java/com/mslab/order/InventoryClient.java)
和那段[超时配置](../demo/ms-lab/order-service/src/main/resources/application.yml)。系统冷启动时，第一次预留大约要
5 秒，会超过读超时。预热三次再验收。

```bash
export MS_LAB_HOST=<节点IP>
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

验收时看下单返回的 JSON。`InventoryClient` 看
`@PostMapping("/api/inventory/{sku}/reserve")`、路径里的 `sku`、请求体里的 `orderId` 和
`qty`、请求头 `X-Idempotency-Key`（同一个键来第二次不再扣）。

超时配置看 `connectTimeout: 200` 和 `readTimeout: 800`。

下单成功后看 `ok=true`、`code=CREATED`，以及嵌套的 `inventory.ok=true`、`inventory.code=RESERVED`。

### 实验

学员跑同一条下单。画面上应是 `code=CREATED`，`inventory.code=RESERVED`。库存被拖慢之后的降级留到第 5
节。

[返回总览](#总览)

---

## 三、服务发现与配置管理

### 3.1 服务注册与健康检查

#### 注册中心在链路中的位置

```mermaid
sequenceDiagram
  participant Order as OrderService
  participant Nacos as Nacos
  participant Inv as InventoryService
  Order->>Nacos: 注册与心跳
  Inv->>Nacos: 注册与心跳
  Order->>Nacos: 订阅 inventory-service
  Nacos-->>Order: 实例列表
  Order->>Inv: Feign 调用
```

![Nacos 架构：Provider 与 Consumer 经 Naming/Config 服务注册和发现，服务器以一致性协议组成多机房集群](./images/microservices/nacos-architecture.jpeg)

> **图 11.** 注册与配置在同一集群：Naming Service 管实例，Config Service 管配置，客户端通过 OpenAPI
> 接入。
>
> Reference: [Nacos Architecture](https://nacos.io/en/docs/architecture/)，Alibaba Nacos。许可
> [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)。原图文档中的 `nacos_arch.jpg`。

#### 3.1.1 方案：Nacos 服务注册及心跳机制排查（模拟服务假死）

**健康检查分层**：

| 层级     | 机制                                   | 假死能否发现                   |
| -------- | -------------------------------------- | ------------------------------ |
| 进程存活 | Nacos 心跳 / 临时实例                  | 进程杀了能发现；死锁假活不一定 |
| 应用就绪 | Spring `readiness`（K8s）              | 可拒绝流量                     |
| 业务探针 | 自定义 `/actuator/health` 检查 DB/依赖 | 可把「连不上库」标 DOWN        |

![健康检查：外部探针访问应用的健康端点，端点再检查存储、数据库和依赖服务](./images/microservices/azure-health-endpoint.png)

> **图 12.** 对应表中的「业务探针」：只看进程还活着不够，健康端点要能反映数据库和下游是否真的可用。
>
> Reference:
> [Health Endpoint Monitoring pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/health-endpoint-monitoring)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/health-endpoint-monitoring-pattern.png`。

**模拟假死**：

```bash
# pause 冻住容器内全部线程。心跳发不出去，但 Nacos 要等心跳超时才摘除，短时间内仍可能是 UP
CID=$(crictl ps -q --name inventory-service)
ctr -n k8s.io tasks pause "$CID"
# 观察：Nacos 实例是否仍为 UP；Feign 调用是否超时
ctr -n k8s.io tasks resume "$CID"
```

**排查清单**：

1. Nacos 控制台实例是否健康、权重是否为 0。
2. 客户端订阅是否拿到过期列表（本地缓存）。
3. 是否只做了 liveness、没有 readiness，导致 K8s 仍转发。
4. 优雅下线：先从注册中心摘流，再等 in-flight 请求结束。

#### 3.1.2 经验分享：Eureka 自我保护机制引发的惨痛调用失败

> **踩坑 Callout · Eureka 自我保护**
>
> - **背景**：网络抖动导致大量实例心跳短暂失败；Eureka 进入自我保护，**不剔除**过期实例。
> - **现象**：真实已下线的节点仍留在列表；客户端负载均衡打到僵尸实例，错误率升高；运维以为「自我保护是安全的」而忽略了。
> - **根因**：自我保护假设「是网络问题不是实例挂了」；在实例真实缩容/发布场景会误判。
> - **补救**：生产谨慎评估自我保护；配合更准确的健康检查与网关重试预算；迁移 Nacos
>   等并理清「临时实例」语义。
> - **课堂态度**：任何注册中心都有「保护 vs 及时摘除」的权衡，要配监控而不是盲信默认值。

---

### 3.2 动态配置中心

![Nacos 逻辑架构：服务管理、配置管理、元数据管理，以及控制台、SDK 和一致性存储](./images/microservices/nacos-logical.png)

> **图 13.** 配置热更新看中间的「配置管理」：配置
> CRUD、版本、灰度、监听和推送。左侧服务管理同时负责负载和健康检查。
>
> Reference: [Nacos Architecture](https://nacos.io/en/docs/architecture/)（Logical
> architecture），Alibaba Nacos。许可
> [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)。原图文档中的
> `nacos-logic.jpg`。

#### 3.2.1 配置热更新：Nacos / Apollo 对比

| 维度         | Nacos           | Apollo                 |
| ------------ | --------------- | ---------------------- |
| 定位         | 注册 + 配置一体 | 专注配置治理           |
| 灰度发布配置 | 支持            | 强（多环境/集群/灰度） |
| 权限审计     | 有              | 企业特性成熟           |
| 运维         | 一套组件搞定    | 需额外注册发现方案     |
| 本课选择     | **默认 Nacos**  | 对比演示 UI 与灰度能力 |

**Spring Cloud 监听刷新**：

```yaml
spring:
  application:
    name: order-service
  cloud:
    nacos:
      config:
        server-addr: 127.0.0.1:8848
        file-extension: yaml
        refresh-enabled: true
```

```java
@RefreshScope
@ConfigurationProperties(prefix = "order.datasource-pool")
public class PoolProps {
    private int maxSize = 20;
    private int minIdle = 5;
    // getters/setters
}
```

**热更新安全边界**：

| 可热更新                                 | 不建议热更新                               |
| ---------------------------------------- | ------------------------------------------ |
| 限流阈值、开关、超时、线程池参数（谨慎） | 数据库 URL、账号密码（需重建连接池并验证） |
| 降级开关、实验流量比例                   | 服务端口、序列化协议                       |

#### 3.2.2 方案：动态切换订单服务的数据库连接池参数（10 分钟）

**目标**：在 Nacos 修改 `order.datasource-pool.maxSize`，应用不重启生效，并观察连接数变化。

**步骤**：

1. 将连接池参数外置到 Nacos DataId：`order-service.yaml`。
2. Bean 使用 `@RefreshScope` 或 `@NacosValue(autoRefreshed = true)`。
3. 在 Nacos 控制台把 `maxSize` 从 20 改为 30，发布。
4. 打日志或 Actuator 端点确认新值；用压测看活跃连接是否按新上限增长。
5. **回滚演练**：改回 20，确认再刷新成功。

**验收标准**：

- [ ] 无需重启进程即看到新配置日志
- [ ] 有配置变更审计（谁在何时改了什么）意识——课堂用账号区分讲师/学员
- [ ] 故意发一条非法值（如 maxSize=0），有校验拒绝或快速回滚方案

**§3 小结**：发现要能摘除假活；配置热更新要有白名单与校验。

**第 3 节课堂**（PPT 第 21–23 页。验收：`pool.maxSize` 变为 30，Pod 的 `RESTARTS` 不变）

- Namespace `ms-lab` 是 demo 所处的空间。Pod 是一个正在跑的容器。Deployment
  负责它挂了再拉起来，`RESTARTS` 就是被拉起来的次数。Service 是稳定名字，Pod 地址会变。
- 查看就三条：`kubectl get pods -n ms-lab`、`kubectl logs`、`kubectl describe pod`。服务挂了，先看是不是
  `Running`、`RESTARTS` 有没有涨。
- Nacos 做两件事：实例名单（心跳）和配置热更新（`@RefreshScope`）。心跳只说明进程还在。注册进去的是
  Java 服务，Python 推荐服务不注册。课堂转发用 Kubernetes 的 Service 名字，用 Nacos
  控制台看谁在线、改配置。
- Eureka 自我保护会留下僵尸实例。Apollo 是另一套配置中心。本课用 Nacos。

### 演示

```bash
kubectl -n ms-lab get pods
kubectl -n ms-lab logs deploy/order-service --tail=20
kubectl -n ms-lab describe pod -l app=order-service | head
```

然后打开 `http://${MS_LAB_HOST}:30848/nacos/`，圈出
`order-service`、`inventory-service`、`user-service`、`gateway`。

### 实验

在 `/root/ms-lab` 把连接池从 31 改到 30。内容不变时 Nacos 不推送，所以要先发 31 再发 30。

```bash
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

约 30 秒内 `/health` 的 `pool.maxSize` 变成 30，这个 Pod 的 `RESTARTS` 不变。本节到这里结束。

[返回总览](#总览)

---

## 第一天 · 下午：分布式韧性、数据一致性与可观测性

**下午目标**：守住入口（网关+安全），扛住依赖故障（熔断限流），选对一致性方案，并让系统「可看见」。全员以
Jaeger/降级体/Outbox **现象验收**为主；配置跟做选做。

---

## 四、网关与安全防线

### 4.1 统一入口：Spring Cloud Gateway

#### 网关职责边界

| 该做                                     | 不该做                                 |
| ---------------------------------------- | -------------------------------------- |
| 路由、鉴权、全局限流、灰度标识、TLS 终止 | 复杂业务编排、长事务、重业务校验       |
| 请求日志（采样）、跨域、协议转换         | 聚合过多下游变成新单体（「上帝网关」） |

![API 网关把一个客户端入口路由到搜索、结算、订单历史、购物车和评价等后端服务](./images/microservices/azure-gateway-routing.png)

> **图 14.** 网关只做路由和横切，不把多个后端的业务编排吃进自己。
>
> Reference:
> [Gateway Routing pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-routing)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/gateway-multiple-services.png`。

```yaml
spring:
  cloud:
    gateway:
      routes:
        - id: order-route
          uri: lb://order-service
          predicates:
            - Path=/api/orders/**
          filters:
            - name: RequestRateLimiter
              args:
                redis-rate-limiter.replenishRate: 100
                redis-rate-limiter.burstCapacity: 200
                key-resolver: "#{@userKeyResolver}"
            - StripPrefix=0
        - id: inventory-route
          uri: lb://inventory-service
          predicates:
            - Path=/api/inventory/**
```

#### 4.1.1 方案：路由断言、过滤器链与限流（令牌桶）

**断言（Predicate）常用**：`Path`、`Method`、`Header`、`Query`、`After`/`Before`（时间窗发布）。

**过滤器链顺序直觉**：

```text
全局 Pre Filter → 路由 Predicate 匹配 → 局部 Filter → 代理下游
                 ↑                              ↓
            鉴权失败直接 401              Post Filter 改写响应
```

**令牌桶参数**：

| 参数          | 含义               | 调参提示                     |
| ------------- | ------------------ | ---------------------------- |
| replenishRate | 每秒放入令牌数     | ≈ 稳态 QPS                   |
| burstCapacity | 桶容量             | 允许短时突发；过大等于没限流 |
| key-resolver  | 按用户/IP/API 维度 | 登录用户按 userId；匿名按 IP |

```java
@Bean
KeyResolver userKeyResolver() {
    return exchange -> Mono.just(
        Optional.ofNullable(exchange.getRequest().getHeaders().getFirst("X-User-Id"))
            .orElse(exchange.getRequest().getRemoteAddress().getAddress().getHostAddress())
    );
}
```

#### 4.1.2 经验分享：网关成为性能瓶颈后的重构方案（水平扩展 + 异步）

> **踩坑 Callout · 网关瓶颈**
>
> - **背景**：所有流量经单机 Gateway；过滤器内同步调用鉴权服务 + 同步写审计日志到 DB。
> - **现象**：大促时网关 CPU 打满，后端订单服务还很空；扩容订单副本无效。
> - **根因**：① 网关无水平扩展（会话粘滞或单点部署）；② 过滤器做了重 IO；③
>   阻塞式编程模型在高并发下线程耗尽。
> - **补救**：Gateway 无状态化后多副本 + LB；鉴权改 JWT 本地验签（见
>   4.2）；审计日志改为异步消息；保持 WebFlux 链不阻塞。
> - **容量口诀**：先压网关再压业务；网关 CPU > 70% 且下游空闲 → 网关是瓶颈。

---

### 4.2 安全设计（JWT + OAuth2）

#### 推荐模式：网关验签 + 下游信任内网头

```mermaid
sequenceDiagram
  participant App as Client
  participant GW as Gateway
  participant Auth as AuthServer
  participant Order as OrderService
  App->>Auth: 登录获取 JWT
  App->>GW: API + Authorization Bearer
  GW->>GW: 验签与过期检查
  GW->>Order: 转发 + X-User-Id
  Note over Order: 内网仍可二次校验关键操作
```

![OAuth 2.0 授权码流程：原生应用先换授权码，再换 access token，并用该 token 调用 Web API](./images/microservices/azure-oauth2-auth-code.png)

> **图 15.** 登录拿令牌、API 带 Bearer、令牌过期后用 refresh token
> 续期。课堂网关做的是图中右侧「校验 token」，而不是在每个请求里再走一遍授权码。
>
> Reference:
> [Microsoft identity platform and OAuth 2.0 authorization code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow)，Microsoft
> Entra。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `media/v2-oauth2-auth-code-flow/convergence-scenarios-native.svg`。

#### 4.2.1 方案：网关层 JWT 全局校验与透传

```java
@Component
public class JwtAuthFilter implements GlobalFilter, Ordered {
    private final JwtDecoder jwtDecoder;

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        String path = exchange.getRequest().getURI().getPath();
        if (path.startsWith("/public/") || path.equals("/actuator/health")) {
            return chain.filter(exchange);
        }
        String auth = exchange.getRequest().getHeaders().getFirst(HttpHeaders.AUTHORIZATION);
        if (auth == null || !auth.startsWith("Bearer ")) {
            exchange.getResponse().setStatusCode(HttpStatus.UNAUTHORIZED);
            return exchange.getResponse().setComplete();
        }
        return Mono.fromCallable(() -> jwtDecoder.decode(auth.substring(7)))
            .flatMap(jwt -> {
                String userId = jwt.getSubject();
                ServerHttpRequest req = exchange.getRequest().mutate()
                    .header("X-User-Id", userId)
                    .header("X-Roles", String.join(",", jwt.getClaimAsStringList("roles")))
                    .build();
                return chain.filter(exchange.mutate().request(req).build());
            })
            .onErrorResume(e -> {
                exchange.getResponse().setStatusCode(HttpStatus.UNAUTHORIZED);
                return exchange.getResponse().setComplete();
            });
    }

    @Override
    public int getOrder() { return -100; }
}
```

**安全注意**：

1. 下游**不要**信任客户端直接传入的
   `X-User-Id`（仅信任网关剥离后重写的头；网络层限制只允许网关访问下游）。
2. Access Token 短过期 + Refresh Token；密钥轮换有计划。
3. OAuth2 授权码模式给第三方；纯一代 App 可用简化流程，但要防 Token 落盘泄露。

#### 4.2.2 方案：编写自定义过滤器实现灰度发布标识注入（10 分钟）

**目标**：按用户 ID 哈希，将约 10% 流量打上 `X-Canary=true`，供下游或路由使用。

**步骤**：

1. 实现 `CanaryHeaderFilter`（`GlobalFilter`）：从 JWT/`X-User-Id` 取用户，`hash % 100 < 10`
   则注入头。
2. 增加路由谓词或下游逻辑：`Header=X-Canary, true` → `lb://order-service-canary`。
3. 用两个测试用户 ID 验证：一个进金丝雀，一个进稳定版。
4. 打日志：`userId=..., canary=true/false`。

**验收标准**：

- [ ] 约 10% 用户稳定进入 canary（可用 100 个连续 ID 统计）
- [ ] 未登录流量有明确策略（全部稳定版或按 IP）
- [ ] 过滤器失败时**默认走稳定版**，不 500

**§4 小结**：网关做薄做扩；JWT 本地验签；灰度标识在边缘注入。

**第 4 节课堂**（PPT 第 24–28 页。验收：不带 token 被拒；响应头有 `X-Canary`）

- 网关做路由、验签、全局限流、灰度头。业务编排留在订单服务里。
- 令牌桶看三个数：每秒补多少、桶有多大、突发怎么放行。
- 网关验 JWT。下游只信网关写下的用户头。
- `X-Canary` 是灰度，`X-Experiment` 是实验。按 `userId`
  做稳定哈希，同一个人每次进同一边。今天验收灰度头。

### 演示

不带 token 调 `/api/orders`，请求停在网关。再用第 2 节的方式拿 token，带上 `Authorization: Bearer`
下单。响应头里有 `X-Canary` 和 `X-Experiment`。`u1` 的灰度头应稳定为 `false`。

```bash
curl -s -D - -o /dev/null -X POST "http://${MS_LAB_HOST}:30888/api/orders" \
  -H 'Content-Type: application/json' \
  -d '{"userId":"u1","sku":"sku-1","qty":1}'
curl -s -D - -o /dev/null -X POST "http://${MS_LAB_HOST}:30888/api/orders" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"userId":"u1","sku":"sku-1","qty":1}'
```

### 实验

学员自己拿 token 再请求一次，指出这两个头。

[返回总览](#总览)

---

## 五、容错与弹性：Resilience4j 与 Sentinel

### 5.1 服务雪崩的常见模式

```mermaid
flowchart TD
  A[库存变慢] --> B[订单线程阻塞]
  B --> C[Tomcat线程池满]
  C --> D[新请求排队超时]
  D --> E[重试加大压力]
  E --> A
```

常见模式：

| 模式           | 描述                            |
| -------------- | ------------------------------- |
| 慢依赖占满线程 | 下游 P99 升高 → 调用方线程耗尽  |
| 重试放大       | 无退避的重试把 2x 变成 10x 流量 |
| 缓存击穿连击   | 热点 key 失效，全部打到模型/DB  |
| 连接池耗尽     | DB/HTTP 连接借不出，全链路失败  |

![舱壁：不同工作负载使用各自的连接池，一个下游耗尽连接不会占满其它调用](./images/microservices/azure-bulkhead-pool.png)

> **图 16.** 对应上文「连接池耗尽」和后面的 Resilience4j bulkhead：库存调用的并发槽和其它接口分开。
>
> Reference:
> [Bulkhead pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/bulkhead-connection-pool.png`。

#### 5.1.1 方案：模拟依赖服务超时导致的线程池耗尽

```java
// 库存服务：故意 sleep 模拟变慢
@GetMapping("/api/inventory/{sku}/slow")
public Stock slow(@PathVariable String sku) throws InterruptedException {
    Thread.sleep(3000);
    return stockService.get(sku);
}
```

观察订单侧：

1. 不设超时：线程数上升，最终报无法创建线程 / 请求排队。
2. 设 800ms 超时 + 舱壁（bulkhead）：失败局部化，其它接口仍可用。

```yaml
resilience4j:
  timelimiter:
    instances:
      inventory:
        timeoutDuration: 800ms
  bulkhead:
    instances:
      inventory:
        maxConcurrentCalls: 20
```

---

### 5.2 熔断、限流、降级实战

#### Sentinel vs Resilience4j

| 维度     | Sentinel            | Resilience4j              |
| -------- | ------------------- | ------------------------- |
| 动态规则 | 控制台/配置中心强   | 偏代码/配置，可自建动态   |
| 生态     | 阿里系、国内资料多  | 与 Spring Boot 微内核友好 |
| 本课     | **主演示 Sentinel** | 对照舱壁与注解风格        |

#### 5.2.1 方案：Sentinel 动态限流规则与熔断器状态转换

熔断器状态：

```text
CLOSED --失败率/慢调用达阈值--> OPEN --休眠窗结束--> HALF_OPEN
  ^                                                    |
  +---------------- 探测成功 --------------------------+
  +---------------- 探测失败 --> 回 OPEN --------------+
```

![熔断器状态机：Closed、Open、Half-Open 以及失败阈值和探测成功之间的转换](./images/microservices/azure-circuit-breaker-states.png)

> **图 17.**
> 和上面的文字状态机同一套：关闭时计数，失败到阈值则打开并快速失败，休眠后半开探测，成功再关闭。
>
> Reference:
> [Circuit Breaker pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/circuit-breaker-diagram.png`。

```java
@SentinelResource(value = "queryOrder",
    blockHandler = "queryOrderBlock",
    fallback = "queryOrderFallback")
public Order queryOrder(String id) { ... }

public Order queryOrderBlock(String id, BlockException ex) {
    return Order.degraded("RATE_LIMITED");
}
public Order queryOrderFallback(String id, Throwable t) {
    return Order.degraded("DEPENDENCY_ERROR");
}
```

慢调用比例熔断示例规则（控制台或 JSON）：

```json
{
  "resource": "queryOrder",
  "grade": 1,
  "count": 0.5,
  "timeWindow": 10,
  "minRequestAmount": 20,
  "statIntervalMs": 1000,
  "slowRatioThreshold": 0.5
}
```

含义直觉：1s 内请求 ≥ 20，且慢调用（超 RT 阈值）比例 ≥ 50% → 熔断 10s。

#### 5.2.2 经验分享：降级策略设计失误（返回 null 导致空指针贯穿业务）

> **踩坑 Callout · 降级返回 null**
>
> - **背景**：库存 Feign Fallback 直接 `return null`；订单代码 `result.isOk()` 未判空。
> - **现象**：下游一熔断，订单服务 NPE 刷屏，错误从「库存不可用」变成「订单
>   500」，监控误判为订单故障。
> - **根因**：降级契约不明确；null 不是合法领域结果。
> - **补救**：Fallback 必须返回空对象/明确错误码；静态检查禁止 Fallback 返回
>   null；契约测试覆盖降级路径。
> - **口诀**：**降级是业务结果，不是「没有结果」。**

#### 5.2.3 方案：为订单查询接口配置慢调用比例熔断（15 分钟）

**目标**：`queryOrder` 在慢调用比例过高时进入 OPEN，返回降级结果；恢复后自动 HALF_OPEN → CLOSED。

**步骤**：

1. 引入 Sentinel，接入控制台或本地规则文件。
2. 给查询接口加 `@SentinelResource` 与 block/fallback。
3. 配置慢调用比例规则（先用宽松阈值验证链路）。
4. 用库存慢接口或 `Thread.sleep` 制造慢调用；观察控制台状态。
5. 恢复正常延迟，确认熔断解除。

**验收标准**：

- [ ] OPEN 期间接口快速返回降级体，无 NPE
- [ ] 指标上能区分 block（限流/熔断）与业务异常
- [ ] 记录规则参数，便于课后在自己环境复现

**ms-lab 等价验收**：

```bash
cd /root/ms-lab
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/chaos.sh
# 出现 {"ok":false,"code":"INVENTORY_UNAVAILABLE","degraded":true} 即降级生效
```

**§5 小结**：超时 + 舱壁 + 熔断 + 合法降级体，四件套缺一不可。

**第 5 节课堂**（PPT 第 29–31 页。验收：`"degraded": true`）

- 雪崩链：库存变慢，订单线程堵住，Tomcat 打满，调用方超时后再重试，压力被放大。等了 800
  毫秒还没回来，就是读超时。
- 熔断器三态：关闭时计数，打开时快速失败，半开时放少量请求探测。这条链路的主路径是 Feign
  超时后返回降级体。Sentinel 放在旁边对照。
- 降级体带 `degraded: true` 和明确错误码。返回 null 会让监控把库存故障看成订单故障。

### 演示

给库存注入 2000 毫秒延迟，连续下单。看到 `"degraded": true` 和 `INVENTORY_UNAVAILABLE`，并且终端打出
`inventory chaos OK`，就 Ctrl+C。`scripts/chaos.sh`
后面还有根因分析和推荐服务，那是第二天的内容。退出时脚本会把延迟清掉。

```bash
cd /root/ms-lab
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/chaos.sh
```

### 实验

学员在响应里指出 `degraded` 和 `code`，说明这是库存慢，订单服务还在。跟做的人看投屏上的这 12 笔。

[返回总览](#总览)

---

## 六、分布式事务（强一致性与最终一致性）

### 6.1 问题场景：跨服务订单创建（订单 + 库存 + 账户）

业务不变式（希望同时成立）：

1. 订单状态 = `CREATED` 或 `PAID`
2. 库存已预留对应数量
3. 账户已冻结对应金额

本地事务做不到跨库原子提交。

![Saga：每个服务完成自己的本地事务，再用消息或事件触发下一步](./images/microservices/azure-saga-overview.png)

> **图 18.** 订单、库存、账户各自提交本地事务，用事件把下一步串起来，而不是一个跨库的
> `@Transactional`。
>
> Reference:
> [Saga design pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/saga-overview.png`。

#### 6.1.1 方案：无事务下数据不一致的复现

```text
1) 写订单成功
2) 调库存成功
3) 调账户超时（实际已冻结 or 未冻结不确定）
→ 用户看到下单失败，但库存被占 / 或账户已冻订单不存在
```

课堂脚本：在账户服务随机 50% 抛超时；重复下单，查三库对账，展示「脏」数据行。

---

### 6.2 可靠方案对比与陷阱

| 方案                           | 一致性   | 延迟  | 复杂度 | 适合                       |
| ------------------------------ | -------- | ----- | ------ | -------------------------- |
| 同库聚合（优先）               | 强       | 低    | 低     | 能合并的边界               |
| Seata AT                       | 近似强   | 中高  | 中     | 短事务、低冲突             |
| TCC                            | 强业务感 | 中    | 高     | 资金等需显式 Try/Confirm   |
| 事务消息 / Outbox + 本地消息表 | 最终     | 低-中 | 中     | 主路径写本地，下游最终对齐 |
| 最大努力通知                   | 弱       | —     | 低     | 通知类                     |

![协同式 Saga：客户端把请求交给消息代理，各服务自行订阅并推进下一步](./images/microservices/azure-saga-choreography.png)

> **图 19.** 没有中心协调器。服务通过消息代理互相驱动，耦合更低，补偿路径要在事件契约里写清。
>
> Reference:
> [Saga design pattern — Choreography](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/choreography-pattern.png`。

![编排式 Saga：编排器接收客户端请求，再依次调用各个服务](./images/microservices/azure-saga-orchestrator.png)

> **图 20.** 订单服务或独立编排器决定下一步调库存还是账户。Seata AT 更接近这种集中协调，而不是图 19
> 的纯事件协同。
>
> Reference:
> [Saga design pattern — Orchestration](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/orchestrator.png`。

![补偿事务：正向步骤成功则完成，任一步失败则按相反顺序执行补偿](./images/microservices/azure-compensating-transaction.png)

> **图 21.** Saga 失败时不能简单回滚别人的库，只能对已完成的步骤做反向操作，例如释放库存、解冻金额。
>
> Reference:
> [Compensating Transaction pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/compensating-transaction.svg`。

#### 6.2.1 Seata AT 模式方案：自动回滚的实现与锁竞争问题

AT 直觉：业务 SQL 自动记 undo；协调器决定提交或回滚补偿。

```java
@GlobalTransactional
public Order createOrder(CreateOrderRequest req) {
    orderRepo.insert(...);
    inventoryClient.reserve(...); // 参与 Seata
    accountClient.freeze(...);
    return order;
}
```

**锁竞争问题**：

- 全局锁与 DB 行锁叠加，热点 SKU 下吞吐下降明显。
- 长事务（RPC 慢）放大持锁时间。

**课堂态度**：AT 适合演示与部分后台任务；**下单热点路径**更常落到「库存预留状态机 + 事务消息」。

#### 6.2.2 事务消息（RocketMQ）：最终一致性方案

```mermaid
sequenceDiagram
  participant Order as OrderService
  participant MQ as RocketMQ
  participant Inv as InventoryService
  Order->>Order: 本地事务写订单Prepared
  Order->>MQ: 半消息
  MQ-->>Order: 询问本地事务状态
  Order->>Order: 提交订单
  MQ->>Inv: 投递 OrderCreated
  Inv->>Inv: 预留库存幂等处理
```

伪代码：

```java
transactionMQProducer.send(halfMsg, (msg, arg) -> {
    try {
        orderRepo.insertPrepared(arg);
        return COMMIT;
    } catch (Exception e) {
        return ROLLBACK;
    }
});
```

Kafka 阵营等价物：**Outbox 表** + Debezium/轮询发布，语义同类。

#### 6.2.3 经验分享：补偿事务设计中「悬挂」与「空回滚」线上案例

> **踩坑 Callout · TCC 悬挂与空回滚**
>
> - **空回滚**：Cancel 先于 Try 到达（超时重试乱序）→ Cancel 以为没业务，直接成功；随后 Try
>   到达留下「脏预留」。
> - **悬挂**：Try 被延迟，Cancel 已执行；之后 Try 成功却无人 Confirm/Cancel。
> - **补救**：事务状态机表（xid → 状态）；Try 前检查是否已
>   Cancel；空回滚要落「已取消」标记拒绝迟到的 Try。
> - **课堂口诀**：分布式补偿不是对称的 try/catch，是**带状态的协议**。

#### 6.2.4 方案：修改订单流程，增加事务消息发送（10 分钟）

**目标**：订单本地提交与 `OrderCreated` 消息要么都成功，要么都失败（半消息或 Outbox）。

**步骤**：

1. 选实现：RocketMQ 事务消息 **或** 本地 Outbox 表（二选一，课堂统一用 Outbox 亦可）。
2. Outbox 方案：同一本地事务写入 `orders` + `outbox(event_id, payload, status=NEW)`。
3. 后台轮询/CDC 发送到 Kafka，成功标记 `SENT`。
4. 库存服务消费并幂等预留。
5. 故意在写 Outbox 后杀进程，重启后确认消息仍会发出。

**验收标准**：

- [ ] 杀进程演练无「有订单无消息」
- [ ] 重复消费不重复扣库存（依赖 event_id）
- [ ] 对账 SQL：订单数 ≈ 库存预留成功数（允许短暂延迟）

**§6 小结**：能不分布式事务就不；AT 慎用于热点；事务消息/Outbox 是主路径常客；TCC
必须防悬挂/空回滚。

**第 6 节课堂**（PPT 第 32–35 页。验收：`XLEN order.created` 至少为 1）

- Redis 是内存里的一张表。今天把它当成消息管道，明天用它登记这张单处理过没有。
- 消息传的是「订单已经创建」。HTTP 失败时调用方马上知道；消息这边可能是订单已经写下，下游还没听到。
- 订单和待发送事件写在同一个本地事务里，再投到 Redis Stream `order.created`。
- 方案对照停在一张表：能同库就同库；Seata AT 是短事务自动回滚；TCC
  要处理悬挂和空回滚；本课走事务消息。Saga 失败后做补偿。

### 演示

先按第 2 节下一单，再看这条流里有没有事件：

```bash
kubectl -n ms-lab exec deploy/redis -- redis-cli XLEN order.created
kubectl -n ms-lab exec deploy/redis -- redis-cli XREVRANGE order.created + - COUNT 1
```

### 实验

学员确认 `XLEN` 至少是 1，并能说出这条消息是下单时写进去的。杀掉进程之后事件还在。

[返回总览](#总览)

---

## 七、可观测性：指标、链路与日志

### 三支柱对照

| 支柱    | 工具（本课）         | 回答的问题                     |
| ------- | -------------------- | ------------------------------ |
| Metrics | Prometheus + Grafana | 系统现在健康吗？速率/错误/饱和 |
| Traces  | SkyWalking / Jaeger  | 慢在哪一跳？                   |
| Logs    | ELK                  | 这个请求发生了什么细节？       |

---

### 7.1 分布式链路追踪（SkyWalking / Jaeger）

#### 7.1.1 方案：跨服务调用链的慢节点定位

期望看到的调用链：

```text
Gateway → order-service → inventory-service
                       ↘ account-service
```

慢节点特征：某 Span `duration` 显著大于同级；或等待时间长于执行时间（排队）。

![OpenTelemetry 采集 Trace 并交给 Jaeger：边车 Collector 或中心 Collector 两种部署](./images/microservices/jaeger-otel-architecture.png)

> **图 22.** 应用埋点进 OpenTelemetry SDK，Collector 再把 Trace 交给扮演 Collector 角色的
> Jaeger。课堂 Jaeger UI 看的就是这条链路的结果。
>
> Reference:
> [Jaeger Architecture — With OpenTelemetry Collector](https://www.jaegertracing.io/docs/latest/architecture/#with-opentelemetry-collector)，Jaeger
> authors。许可 [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)。原图
> [architecture-v2-otel.png](https://www.jaegertracing.io/img/architecture-v2-otel.png)。

**OpenTelemetry / Jaeger 概念片段**：

```java
Span span = tracer.spanBuilder("order.create")
    .setSpanKind(SpanKind.SERVER)
    .startSpan();
try (Scope scope = span.makeCurrent()) {
    span.setAttribute("order.id", orderId);
    inventoryClient.reserve(...);
} catch (Exception e) {
    span.recordException(e);
    span.setStatus(StatusCode.ERROR);
    throw e;
} finally {
    span.end();
}
```

SkyWalking：常通过 Java Agent 自动埋点，课堂对比「零侵入 vs 显式 Span」。

---

### 7.2 指标聚合（Prometheus + Grafana）

![Prometheus 架构：拉取 exporter，经 Pushgateway 接收短生命周期作业，存入 TSDB，并由 Grafana 与 Alertmanager 消费](./images/microservices/prometheus-architecture.png)

> **图 23.** 服务暴露指标，Prometheus 主动拉取；Grafana 用 PromQL 做大盘，Alertmanager
> 负责告警。短生命周期作业才走 Pushgateway。
>
> Reference: [Prometheus overview](https://prometheus.io/docs/introduction/overview/)，Prometheus
> authors。许可 [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)。原图
> [architecture.svg](https://prometheus.io/assets/docs/architecture.svg)；因原 SVG 用 HTML
> `foreignObject` 标注，Markdown 以图片引用时标签会丢失，此处为同一张图的 PNG 渲染。

#### 7.2.1 方案：自定义业务指标（订单成功率、QPS）大盘监控

```java
Counter ordersTotal = Counter.builder("orders_total")
    .tag("status", "ok") // 或在 inc 时指定
    .register(registry);

Counter ordersError = Counter.builder("orders_total")
    .tag("status", "error")
    .register(registry);

// 业务里
ordersTotal.increment();
```

Grafana 面板建议：

| 面板       | PromQL 思路                                                                            |
| ---------- | -------------------------------------------------------------------------------------- |
| 下单 QPS   | `sum(rate(orders_total[1m]))`                                                          |
| 成功率     | `ok / (ok+error)`                                                                      |
| P95 延迟   | `histogram_quantile(0.95, sum(rate(http_server_requests_seconds_bucket[5m])) by (le))` |
| Feign 错误 | 按 client 名拆分                                                                       |

与 SRE 黄金信号对齐：Latency / Traffic / Errors / Saturation。

---

### 7.3 日志聚合与告警（ELK + 告警规则）

#### 7.3.1 经验分享：全量日志采集导致磁盘爆满的优化方案

> **踩坑 Callout · 全量日志打满磁盘**
>
> - **背景**：DEBUG 全开 + 每个请求打印完整 body + 无采样；Filebeat 全量进 ES。
> - **现象**：日志盘 100%；ES 写入拒绝；连锁导致节点假死。
> - **补救**：① 生产默认 INFO；② 大字段脱敏截断；③ 按比例采样 debug；④ 热点接口单独 logger；⑤
>   磁盘水位告警与日志轮转强制配置。
> - **与 Trace 分工**：细节用 TraceId 关联到日志，而不是把一切打进日志。

#### 7.3.2 方案：为订单服务添加一个 Span 并导出到 Jaeger（10 分钟）

**目标**：在 Jaeger UI 看到 `order.create` 及子调用 Span。

**步骤**：

1. 引入 OTel SDK 或 Spring Observability 与 Jaeger exporter。
2. 在下单方法手动加 Span（或确认自动埋点已覆盖）。
3. 设置 `traceId` 注入 MDC，日志带同一 ID。
4. 发起一次下单，在 Jaeger 按 service=`order-service` 查找。
5. 人为让库存变慢，确认慢 Span 落在 inventory。

**验收标准**：

- [ ] UI 可见完整链路
- [ ] 日志中的 TraceId 与 Jaeger 一致
- [ ] 至少 1 个业务 attribute（如 `order.id`）

**§7 小结**：指标看态势，链路看定位，日志看细节；三者用 TraceId/OrderId 关联。

**第 7 节课堂**（PPT 第 36–38 页。验收：Jaeger 里一条下单链路）

- 三块屏幕：服务打出来的是日志，Grafana 看指标，Jaeger
  看这一次请求经过谁。指标回答现在健康不健康，链路回答这一次慢在哪，日志回答当时发生了什么。TraceId
  把三者串起来。
- 全量日志会把磁盘打满。日志聚合这套环境里不部署，看服务自己的 JSON 日志。
- 收束：容器里的服务、一次成功下单、配置热更新、网关、降级体、Outbox、一条链路。

### 演示

打开 Jaeger `http://${MS_LAB_HOST}:30891`，点开刚才那次下单，圈出
`gateway → order-service → inventory-service / user-service`。

再打开 Grafana `http://${MS_LAB_HOST}:30890`（admin / admin）。数据源选 Prometheus，在 Explore
里看：

```text
sum by (status) ({__name__=~"orders_total(_total)?"})
```

### 实验

学员在 Jaeger 里指出这四段。能打开 Grafana 的人确认数据源是 Prometheus。这里没有 ELK。

**第一天收束检查单**：

- [ ] 能画订单上下文拆分图
- [ ] Feign 超时 + Fallback 非 null
- [ ] Gateway JWT + 灰度头
- [ ] Sentinel 慢调用熔断
- [ ] Outbox/事务消息与对账思路清晰
- [ ] Jaeger 看到 Span

[返回总览](#总览)

---

## 第二天 · 上午：微服务高级韧性 + AI 准备工作

**上午目标**：补齐幂等与发布策略；把 AI
模型变成可版本化、可灰度的微服务；用预测做路由与伸缩。从「模型当服务」讲起，reload /
金丝雀以演示+验收为主。

---

## 八、微服务高级模式与云原生部署

### 8.1 重试、幂等与去重

#### 为什么「重试」与「幂等」必须成对出现

网络超时的语义是**不确定**的：请求可能未到、已执行完、或执行中。重试会把「不确定」变成「至少一次」；业务必须能承受「至少一次」→
**幂等**。

![重试：调用失败后等待更长间隔再试，直到下游返回成功](./images/microservices/azure-retry.png)

> **图 24.** 只重试幂等操作，并且拉大间隔。多层同时重试会变成 §8.1.2 的重试风暴。
>
> Reference:
> [Retry pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/retry)，Microsoft
> Azure Architecture Center。许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原图
> `_images/retry-pattern.png`。

| 操作     | 幂等做法                                |
| -------- | --------------------------------------- |
| 创建订单 | 客户端 `Idempotency-Key` / 业务唯一单号 |
| 扣库存   | 预留单号状态机：同一 reserveId 不重复扣 |
| 消息消费 | `eventId` 去重表                        |
| 支付回调 | 支付流水号唯一约束                      |

#### 8.1.1 方案：Redis 挡短时重复，数据库唯一键兜底

```java
public boolean tryConsume(String eventId, Duration ttl) {
    // SET key value NX EX。写入时带上 TTL，到期 Redis 删掉这把键。
    Boolean ok = stringRedisTemplate.opsForValue()
        .setIfAbsent("idem:evt:" + eventId, "1", ttl);
    return Boolean.TRUE.equals(ok);
}

@KafkaListener(topics = "order.paid")
public void onOrderPaid(OrderPaidEvent evt) {
    if (!tryConsume(evt.eventId(), Duration.ofHours(1))) {
        log.info("duplicate event {}", evt.eventId());
        return;
    }
    try {
        // event_id 有唯一约束。键过期后同一条再来，插入失败，confirm 不会做第二遍。
        eventLogRepository.insert(evt.eventId());
        inventoryService.confirm(evt);
    } catch (DuplicateKeyException ex) {
        log.info("duplicate event {}", evt.eventId());
    }
}
```

**设计要点**：

1. **先占坑再做事**。写入 Redis 时主动带上 TTL，示例是 1
   小时，只挡住刚到的重投，少打一次数据库。到期键被删掉。业务失败时删掉这把键，下一次重试才能再写。
2. 去重记录放在库里：`event_id` 唯一约束。同一条消息无论何时再来，写到这一行都会被拒绝。
3. Redis 键过期、Redis 本身不可用，结果仍然只发生一次，因为第二道门在数据库。

更稳的状态机：

```text
NEW → PROCESSING → DONE
              ↘ FAILED（可回放）
```

#### 8.1.2 经验分享：重试风暴压垮下游的惨剧（带重试退避策略修正）

> **踩坑 Callout · 重试风暴**
>
> - **背景**：库存抖动；订单 Feign 默认重试 3 次；网关再重试 2 次；客户端再刷。
> - **现象**：真实负载 × 乘子；库存从「慢」变「雪崩」；熔断器一直 OPEN。
> - **根因**：多层重试无预算；无抖动退避；对非幂等 POST 也重试。
> - **补救**：
>   - **重试预算**：整条链路最多重试 N 次（只在一层做）。
>   - **指数退避 + 抖动**：`sleep = min(cap, base * 2^attempt) * random(0.5, 1.5)`。
>   - **只对幂等读 / 带幂等键的写重试**。
>   - 与熔断联动：OPEN 时停止重试。

```yaml
# 概念示例：只在客户端一层有限重试
resilience4j.retry:
  instances:
    inventoryRead:
      maxAttempts: 3
      waitDuration: 200ms
      enableExponentialBackoff: true
      exponentialBackoffMultiplier: 2
      ignoreExceptions:
        - BusinessException
```

---

### 8.2 蓝绿部署与金丝雀发布

| 策略   | 做法                                                                                  | 回滚                 | 风险                |
| ------ | ------------------------------------------------------------------------------------- | -------------------- | ------------------- |
| 蓝绿   | 两个 Deployment，一个 Service。改 Service 的 `selector`，同一服务名整批指向另一组 Pod | 把 `selector` 切回去 | 两套 Pod 同时占资源 |
| 滚动   | 逐步替换 Pod                                                                          | 向前/向后滚动        | 混合版本时间长      |
| 金丝雀 | 小比例用户先吃新版本                                                                  | 切回 0%              | 需指标对比          |

![网关把同一服务的两个版本 V1 与 V1.1 同时暴露给调用方](./images/microservices/azure-gateway-versions.png)

> **图 25.** 蓝绿在 Kubernetes 里改同一个 Service 的
> `selector`。金丝雀若要按请求比例分，得另有一层路由；本课用的是网关里的用户哈希，不是 Ingress。
>
> Reference:
> [Service](https://kubernetes.io/docs/concepts/services-networking/service/#defining-a-service)，Kubernetes
> 文档。Service 的 `selector` 决定流量进哪些 Pod。许可
> [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。 图本身仍来自
> [Gateway Routing pattern — multiple versions](https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-routing)，Microsoft
> Azure Architecture Center。

#### 8.2.1 方案一：两个 Deployment 共用一个 Service 做蓝绿

两套 Pod 各由一个 Deployment 管，标签不同，例如 `version=blue` 和 `version=green`。集群里只有一个
Service。它的 `selector` 带上 `version=blue` 时，只有蓝组 Pod 进 Endpoints；改成
`version=green`，同一服务名整批切到绿组。回滚就是把 `selector` 改回去。两组 Pod
同时在跑，所以占两份资源。

按副本数把新旧 Pod 放进同一个 Service（`selector` 不区分版本），流量大约跟着 Pod 个数走。

#### 8.2.2 方案二：Ingress 按权重切

两套 Deployment 各带自己的 Service。稳定版一份 Ingress，金丝雀再一份，加上
`nginx.ingress.kubernetes.io/canary: "true"` 和 `canary-weight`。`canary-weight: "10"` 大约把 10%
的请求随机送进金丝雀。文档见
[Canary 注解](https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/annotations/#canary)
和 [示例](https://kubernetes.github.io/ingress-nginx/examples/canary/)。Ingress NGINX 已于 2026 年 3
月停止维护（[退役说明](https://kubernetes.io/blog/2026/01/29/ingress-nginx-statement/)）。

#### 8.2.3 方案三：网关按用户哈希切 10%

[`AuthHeaderFilter`](../demo/ms-lab/gateway/src/main/java/com/mslab/gateway/AuthHeaderFilter.java)
按 `userId` 哈希写
`X-Canary`，[`recommend-bff`](../demo/ms-lab/recommend-bff/src/main/java/com/mslab/recommend/RecommendBffApplication.java)
据此选择 `recommend` 或 `recommend-canary`。`u1` 到 `u100` 的一次结果是 `canary=13/100`。命令在第 8
节课堂演示里。

**§8 小结**：重试有预算；幂等有状态；发布有比例与回滚。

**第 8 节课堂**（PPT 第 39–42 页。验收：同一键第二次 `DUPLICATE`；推荐响应头 `X-Canary=true` 在
3–20/100）

- 超时以后请求可能没到、已经做完，或还在做。重试把不确定变成至少一次，所以写操作要能再执行一次，效果只发生一次。
- 库存用 Redis
  [`setIfAbsent`](../demo/ms-lab/inventory-service/src/main/java/com/mslab/inventory/InventoryApplication.java)（`SETNX`），键是
  `idem:evt:` 加上 `X-Idempotency-Key`，代码里 TTL 写成
  `Duration.ofDays(7)`。当场第二次请求时键还在，所以是 `DUPLICATE`，`remaining` 不变；演示本身用 1
  小时也够。消息消费的写法见 §8.1.1：写入时 TTL 用 1
  小时，长期去重靠数据库唯一键。每次演示换一把新键。不要从网关连续下两单：[`OrderController`](../demo/ms-lab/order-service/src/main/java/com/mslab/order/OrderController.java)
  每次生成新订单号，并拿它当预留键，会扣两次。
- 重试只放在一层，间隔要拉大。熔断打开时停止重试。没有幂等键的 POST 不重试。第 41
  页只讲，没有对应代码。
- 蓝绿是两个 Deployment 共用一个 Service，改 `selector` 整批切换。滚动是逐个换
  Pod。金丝雀是先放一小部分。第 42 页的 Ingress 权重是方案，本课不部署。
- 本课约 10% 由
  [`AuthHeaderFilter`](../demo/ms-lab/gateway/src/main/java/com/mslab/gateway/AuthHeaderFilter.java)
  按 `userId` 哈希决定，并在 `beforeCommit` 里把 `X-Canary`、`X-Experiment` 写回响应。`curl -D` 打
  `/api/orders` 和 `/api/recommend` 都能看到这两个头，它们排在 `Content-Type` 和 `Date`
  后面。订单服务不读它们。按 `X-Canary` 选实例的是
  [`recommend-bff`](../demo/ms-lab/recommend-bff/src/main/java/com/mslab/recommend/RecommendBffApplication.java)：`true`
  调 `recommend-canary`，响应头 `X-Version` 为 `v2`；`false` 调稳定版，`X-Version` 为 `v1`。`u1` 是
  `false`，`u10` 是 `true`。

### 演示

先对库存打两次同一键。从 `order-service` 里直接打 `inventory-service`，SKU 用
`sku-3`，`qty=1`。外层双引号让操作机先把 `${KEY}` 代进去。

```bash
export MS_LAB_HOST=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
echo "$MS_LAB_HOST"
KEY="demo-$(date +%s)"
echo "$KEY"
echo first
kubectl -n ms-lab exec deploy/order-service -- sh -c \
  "curl -s -m 20 -X POST -H 'Content-Type: application/json' -H 'X-Idempotency-Key: ${KEY}' -d '{\"orderId\":\"O-demo\",\"qty\":1}' http://inventory-service:8080/api/inventory/sku-3/reserve" \
| python3 -m json.tool
echo second
kubectl -n ms-lab exec deploy/order-service -- sh -c \
  "curl -s -m 20 -X POST -H 'Content-Type: application/json' -H 'X-Idempotency-Key: ${KEY}' -d '{\"orderId\":\"O-demo\",\"qty\":1}' http://inventory-service:8080/api/inventory/sku-3/reserve" \
| python3 -m json.tool
```

第二次是 `DUPLICATE`，两次 `remaining` 相同。`remaining` 从当时的库存减 1。一次实测：

```text
first
{
    "remaining": 97,
    "message": "",
    "ok": true,
    "code": "RESERVED"
}
second
{
    "ok": true,
    "code": "DUPLICATE",
    "remaining": 97
}
```

后面几节用这三下做基线。`u10` 的 token 要单独拿，JWT 的 subject 是 `u10`。

| 用户 | 路径                 | 请求                                    | 响应头                                                        | 正文里和金丝雀有关的字段                                         |
| ---- | -------------------- | --------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------------------------- |
| u1   | `POST /api/orders`   | `{"userId":"u1","sku":"sku-1","qty":1}` | `X-Canary: false`，`X-Experiment: ranker_v2`                  | 无。`code=CREATED`，`inventory.code=RESERVED`，`pool.maxSize=30` |
| u1   | `GET /api/recommend` | 只带 `Authorization`                    | `X-Canary: false`，`X-Experiment: ranker_v2`，`X-Version: v1` | `canary=false`，`model_version=v1`，首位 `sku-2` / `0.887`       |
| u10  | `GET /api/recommend` | 只带 `Authorization`                    | `X-Canary: true`，`X-Experiment: ranker_v2`，`X-Version: v2`  | `canary=true`，`model_version=v2`，首位 `sku-2` / `0.9029`       |

先拿 `u1` 的 token，用 `curl -D` 看下单响应头。`X-Canary` 和 `X-Experiment` 在响应头的后半段，正文看
`code`、`inventory`、`pool`。

```bash
TOKEN=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u1"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -sS -D - -o /tmp/u1-order.json -X POST "http://${MS_LAB_HOST}:30888/api/orders" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"userId":"u1","sku":"sku-1","qty":1}'
python3 -m json.tool /tmp/u1-order.json
```

```text
HTTP/1.1 200 OK
transfer-encoding: chunked
Content-Type: application/json
Date: <响应生成时间>
X-Canary: false
X-Experiment: ranker_v2
```

```json
{
    "orderId": "Od4fed8ec7694",
    "ok": true,
    "code": "CREATED",
    "inventory": {
        "remaining": 487,
        "message": "",
        "ok": true,
        "code": "RESERVED"
    },
    "amountCents": 1000,
    "pool": {
        "minIdle": 5,
        "maxSize": 30
    }
}
```

`orderId` 和 `remaining` 每次不同。再看 `u1`、`u10` 的推荐。

```bash
curl -sS -D - -o /tmp/u1-rec.json "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $TOKEN"
python3 -m json.tool /tmp/u1-rec.json
T10=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u10"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -sS -D - -o /tmp/u10-rec.json "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $T10"
python3 -m json.tool /tmp/u10-rec.json
```

`u1` 的响应头里，`X-Version: v1` 在前，`X-Canary: false` 和 `X-Experiment: ranker_v2` 在 `Date`
后面。正文：

```json
{
    "user_id": "u1",
    "experiment": "ranker_v2",
    "model_version": "v1",
    "model_sha": "96a667538d2c",
    "canary": false,
    "items": [
        { "sku": "sku-2", "score": 0.887 },
        { "sku": "sku-4", "score": 0.8427 },
        { "sku": "sku-1", "score": 0.8388 },
        { "sku": "sku-3", "score": 0.8017 },
        { "sku": "sku-6", "score": 0.794 },
        { "sku": "sku-5", "score": 0.7933 },
        { "sku": "sku-7", "score": 0.7187 },
        { "sku": "sku-10", "score": 0.655 }
    ]
}
```

`u10` 的响应头里，`X-Version: v2` 在前，`X-Canary: true` 和 `X-Experiment: ranker_v2` 在 `Date`
后面。正文：

```json
{
    "user_id": "u10",
    "experiment": "ranker_v2",
    "model_version": "v2",
    "model_sha": "96a667538d2c",
    "canary": true,
    "items": [
        { "sku": "sku-2", "score": 0.9029 },
        { "sku": "sku-1", "score": 0.8988 },
        { "sku": "sku-4", "score": 0.8181 },
        { "sku": "sku-3", "score": 0.7806 },
        { "sku": "sku-5", "score": 0.7424 },
        { "sku": "sku-6", "score": 0.717 },
        { "sku": "sku-8", "score": 0.7043 },
        { "sku": "sku-7", "score": 0.6951 }
    ]
}
```

最后数 `u1` 到 `u100`。每个人先 `POST /public/token`，正文 `{"userId":"uN"}`，再
`GET /api/recommend`，只统计响应头。

```bash
MS_LAB_HOST="$MS_LAB_HOST" python3 - <<'PY'
import json, os, urllib.request
gw = f"http://{os.environ['MS_LAB_HOST']}:30888"
canary = 0
counts = {}
versions = {}
for i in range(1, 101):
    tok = json.load(urllib.request.urlopen(urllib.request.Request(
        gw + "/public/token",
        data=json.dumps({"userId": f"u{i}"}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    ), timeout=15))["access_token"]
    req = urllib.request.Request(gw + "/api/recommend", headers={"Authorization": f"Bearer {tok}"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        if resp.headers.get("X-Canary") == "true":
            canary += 1
        exp = resp.headers.get("X-Experiment", "unknown")
        counts[exp] = counts.get(exp, 0) + 1
        ver = resp.headers.get("X-Version", "unknown")
        versions[ver] = versions.get(ver, 0) + 1
print(f"canary={canary}/100 experiments={counts} versions={versions}")
PY
```

一次实测：

```text
canary=13/100 experiments={'ranker_v2': 51, 'ranker_v1': 49} versions={'v1': 87, 'v2': 13}
```

验收看第二次 `code=DUPLICATE`，并且两次 `remaining` 一样。`X-Canary=true` 在 3–20 之间，两桶
`X-Experiment` 各不少于 35。`versions` 里的 v2 个数等于 `canary`。两桶各是哪些人，留到第 11 节。

### 实验

学员指出第二次响应里的 `DUPLICATE`，并说出两次 `remaining` 相同。再指出 `u1` 的 `X-Version` 是
`v1`、`u10` 的是 `v2`。跟做的人在自己的云主机上跑同一条预留，并各打一次这两个人的推荐。金丝雀那 100
次看投屏。

[返回总览](#总览)

---

## 九、AI 模型服务化基础（模型即服务）

### 9.0 基础补全

#### 9.0.1 机器学习

参考：[机器学习](https://blog.wuwenxiang.net/Machine-Learning)，
[数据处理](https://gitee.com/duicikeyihangaolou/training-python/blob/master/doc/we-know-python.md#54-%E6%95%B0%E6%8D%AE%E5%88%86%E6%9E%90)

#### 9.0.2 神经网络原理

参考：[神经网络快速入门](https://gitee.com/duicikeyihangaolou/training-python/blob/master/doc/we-know-python.md#7-%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BD)，[神经网络原理](https://www.3blue1brown.com/lessons/neural-networks)。本课的排序网络就是这一讲里的小网络：3
个特征进 8 个神经元，再汇成 1 个分数。

![Ranker：3 个输入神经元连到 8 个 Tanh 神经元，再汇成 1 个分数](./images/microservices/ranker-network.png)

> **图 26.** 左列 `x1`–`x3` 是 3 个特征，中间 `h1`–`h8` 是隐藏层，右列 `y`
> 是分数。每一条线是一个权重：3×8 再加 8 条。

`x1`、`x2`、`x3` 是一件商品的三个数，都落在 0 到 1
附近。[`features_for`](../demo/ms-lab/model-service/service.py) 里：`x1` 是热度，`x2` 是「这个用户 +
这件商品」的稳定哈希，`x3` 是它在候选名单里的位置。`u1` 看 `sku-2` 时，三个数是
`1.0`、`0.707`、`0.0833`。热度最高的一档是 `1.0`；`0.707` 是哈希落在 0 和 1 之间的那个位置；`0.0833`
是 12 个候选里的第 2 个，`1/12`。

每个隐藏神经元先做加权和，再过 Tanh：

```text
z_j = b_j + w_j1·x1 + w_j2·x2 + w_j3·x3
h_j = tanh(z_j)
```

`w` 是图上从 `x` 连到这个 `h` 的三条线，`b` 是这个神经元自己的偏移。`h1` 到 `h8` 用各自的 `w` 和
`b`，所以同一个 `x` 会得到 8 个不同的数，每个都在 −1 和 1 之间。以现在这份 `ranker_v2` 的 `h1`
为例，`w = (0.1615, −0.0824, −0.1591)`，`b = 0.2448`：

```text
z1 = 0.2448 + 0.1615×1.0 + (−0.0824)×0.707 + (−0.1591)×0.0833 = 0.3348
h1 = tanh(0.3348) = 0.3228
```

同一件商品的八个隐藏值是 `0.3228, 0.4232, 0.8209, 0.4358, −0.5993, −0.4379, 0.5636, −0.3976`。

`y` 是这件商品的排序分数，把八个 `h` 再加权求和：

```text
y = b + w1·h1 + w2·h2 + … + w8·h8
```

这份权重算出 `y = 0.887`，就是推荐结果里 `sku-2` 的分数。分数更高的排在前面。

每个输入先乘自己的权重，加进同一个神经元。Tanh 把这个和压到 −1 和 1 之间，这是激活：

```text
tanh(x) = (eˣ − e⁻ˣ) / (eˣ + e⁻ˣ)
```

常用的还有三个。Sigmoid 把加权和收进 0 到 1：

```text
sigmoid(x) = 1 / (1 + e⁻ˣ)
```

ReLU 只保留正的部分，负数变成 0。现在隐藏层最常见，正数那边梯度不会越传越小：

```text
ReLU(x) = max(0, x)
```

Softmax 放在最后一层，把一组分数收成加起来等于 1
的比例，多分类时用来当各类的概率。本课只要一个分数，隐藏层用的是 Tanh。

下一层再用同样的办法汇成一个分数。训练看分数和目标差多少，这个差叫损失；沿损失变小的方向改权重。

#### 9.0.3 神经网络构建、训练和推理

参考：[PyTorch 小网络](https://docs.pytorch.org/tutorials/beginner/blitz/neural_networks_tutorial.html)。课堂上的网络就是
[`Ranker`](../demo/ms-lab/model-service/ranker.py)。`forward` 就是推理：吃进形状 `(N, 3)`
的特征，吐出 N 个分数。

```python
class Ranker(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        # Sequential：按书写顺序串成一条管道，上一层的输出整份交给下一层
        # Linear(3, 8)：3 个特征到 8 个神经元，每条连线一个权重，每个神经元一个偏移
        # Tanh()：8 个加权和各自压进 −1 到 1
        # Linear(8, 1)：8 个隐藏值再汇成 1 个分数
        self.net = nn.Sequential(nn.Linear(3, 8), nn.Tanh(), nn.Linear(8, 1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x 形状 (N, 3)：N 件商品，每件 3 个特征。返回 N 个分数
        # self.net(x) 按上面三层算出 (N, 1)；squeeze(-1) 收成 (N,)
        return self.net(x).squeeze(-1)
```

[`train`](../demo/ms-lab/model-service/train.py) 先随机抽出 512 条特征 `x`，每条是图里的
`x1`、`x2`、`x3`。`0.8/0.15/0.05` 不是网络那 24 条线上的权重，而是造标准答案的配方：

```text
y = 0.8·x1 + 0.15·x2 + 0.05·x3
```

`y` 才是这条样本该得的分数。`ranker_v2` 更看重第一个特征：热度占 0.8，哈希占 0.15，名单位置占
0.05。`ranker_v1` 是另一套配方，`0.5/0.3/0.2`。`Ranker` 要学的是自己的权重和偏移，让 `forward`
算出来的分数接近这个 `y`。训完后线上只用学到的 `Ranker`，不再用这组配方。两套配方各存一个
`.pt`，所以换 `X-Experiment`
时首位分数会变。每一轮四步对上图里的环：清掉旧梯度，算损失，把梯度传回每个权重和偏移，再用 Adam
改它们。

Adam 是改这些数的算法，写在 `torch.optim.Adam` 里。`loss.backward()`
只算出每个权重和偏移该往哪边动；`opt.step()` 才按这个方向改数值。`lr=0.02`
是每一步迈多远。它会记住最近几步的梯度有多大：梯度又大又稳，步子就收着走；梯度很小或左右摇摆，就按这个参数自己的尺度来。

```python
def train(name: str, seed: int, steps: int) -> Ranker:
    torch.manual_seed(seed)  # 固定随机起点，同一种子得到同一份权重
    w = torch.tensor(TARGETS[name], dtype=torch.float32)  # 造 y 的配方；ranker_v2 是 0.8/0.15/0.05
    x = torch.rand(512, FEATURES)  # 512 条样本，每条 3 个特征
    y = x @ w  # 目标分数：特征按这组权重加权求和
    model = Ranker()
    opt = torch.optim.Adam(model.parameters(), lr=0.02)  # 要改的就是全部权重和偏移
    loss_fn = nn.MSELoss()
    for _ in range(steps):
        opt.zero_grad()
        loss = loss_fn(model(x), y)  # 模型分数和目标差多少
        loss.backward()
        opt.step()
    model.eval()
    return model
```

```mermaid
flowchart LR
  fwd["forward 算出分数"] --> mse["MSELoss"]
  mse --> back["backward"]
  back --> adam["Adam.step 改权重"]
  adam --> fwd
```

训练是在改权重和偏移，让输出靠近样本、损失变小。改的方向不是随机抽的。每一轮先用当前权重算出分数，再和样本里的目标比，得到损失。`backward`
算出每个权重、每个偏移该往哪边动、动多少，损失才会下降。`Adam.step`
就按这个方向改一小步。随机的是起点和样本：权重一开始是随机的，课堂里的输入特征 `x` 也是 `torch.rand`
抽的。种子固定之后，同一次训练可以重现。真正改权重的那一步跟着梯度走。

损失函数把模型分数 `ŷ` 和目标 `y` 收成一个数，这个数越大，这批评分离标准答案越远。本课的 `MSELoss`
是均方误差：512 条样本各自算
`(ŷ − y)²`，再取平均。平方让正负偏差都变成正数，差得越多这一项涨得越快；平均是把整批合成一个数。

在 `recommend` 容器里用这份 `Ranker` 做 40 步，只留在内存里：

```bash
kubectl -n ms-lab exec -i deploy/recommend -c recommend -- python - << 'PY'
import torch
from torch import nn
from ranker import FEATURES, Ranker

torch.manual_seed(42)
w = torch.tensor([0.8, 0.15, 0.05])
x = torch.rand(512, FEATURES)
y = x @ w
model = Ranker()
opt = torch.optim.Adam(model.parameters(), lr=0.02)
loss_fn = nn.MSELoss()
first = None
for _ in range(40):
    opt.zero_grad()
    pred = model(x)
    loss = loss_fn(pred, y)
    if first is None:
        first = float(loss.item())
    loss.backward()
    opt.step()
model.eval()
with torch.no_grad():
    score = float(model(x[:1]).item())
print(f"steps=40 first_mse={first:.6f} final_mse={loss.item():.6f} one_score={score:.4f}")
PY
```

一次实测：`first_mse=0.329841`，`final_mse=0.004812`，一条样本的分数 `one_score=0.7385`。损失从 0.33
降到 0.005，就是上面那个环转了 40 圈。

`one_score` 只是第一条的 `ŷ`，`final_mse` 才是当时这 512 条的损失。`loss.backward()`
对的就是这个平均数。

#### 9.0.4 神经网络的服务封装

参考
[BentoML 封装](https://docs.bentoml.com/en/latest/get-started/hello-world.html)。[`service.py`](../demo/ms-lab/model-service/service.py)
用 `@bentoml.service` 管进程，业务路由挂在 FastAPI 上。请求来了，已经载进内存的 `Ranker` 做一次
`forward`。

```mermaid
flowchart LR
  pt["ranker_v2.pt"] --> load["load_ranker"]
  load --> mem["进程里的 Ranker"]
  http["GET /api/recommend"] --> mem
  mem --> items["items 里的分数"]
```

```python
@bentoml.service(name="model_service", traffic={"timeout": 30})
@bentoml.asgi_app(api, path="/")
class ModelService:
    """BentoML 负责进程管理、/metrics、/healthz、/readyz；业务路由由挂载的 FastAPI 提供。"""
```

```python
with torch.no_grad():
    scores = entry["model"](feats).tolist()
```

`entry["model"]` 就是 `load_ranker` 从 `/models/ranker_v2.pt` 读出来的那个对象。`feats` 仍是 3
列，和 §9.0.2 的三个特征是同一件事。

```bash
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.get('http://recommend:8080/api/recommend', headers={'X-User-Id':'u1','X-Experiment':'ranker_v2'}, timeout=10).json(), indent=2))"
```

一次实测：`model_sha=96a667538d2c`，首位 `sku-2` / `0.887`。这是进程里那份训过 400
步的权重，不是上一节内存里只训了 40 步的那一份。

### 9.1 AI 模型集成面临的挑战

把「notebook 里的 .pt 文件」变成「微服务」会撞上：

| 挑战         | 说明                         | 工程对策                                           |
| ------------ | ---------------------------- | -------------------------------------------------- |
| 版本管理     | 特征、预处理、权重必须同版本 | 模型包 = 代码 + 权重 + 配置；语义化版本            |
| GPU 调度     | 卡少且贵；碎片化             | Triton 模型仓库、Hami 切片、按优先级队列、CPU 回退 |
| 延迟 vs 吞吐 | 单条延迟 vs batch 吞吐       | 动态 batching；在线/近线拆分                       |
| 依赖漂移     | CUDA、tokenizer、数值库      | 冻结镜像；训练推理同镜像族                         |
| 隔离         | 模型 OOM 不影响订单          | 独立 Deployment；独立限流                          |

#### 9.1.1 版本管理、GPU 资源调度、推理延迟 vs 吞吐取舍

```text
在线推荐排序：SLA P99 < 50ms → 小 batch 或 batch=1，GPU 利用率可能不高
近线召回刷新：可等 100–500ms → 大 batch，抬高吞吐、降低单价
离线评测：吞吐优先
```

**资源配额示例（K8s）**：

```yaml
resources:
  limits:
    nvidia.com/gpu: 1
  requests:
    cpu: "2"
    memory: 8Gi
```

#### 9.1.2 经验分享：训练与推理环境不一致导致的线上精度崩塌

> **踩坑 Callout · 训练推理不一致**
>
> - **背景**：训练用 PyTorch 2.1 + 某版 tokenizer；推理镜像是旧 CUDA 与不同预处理（漏了
>   normalize）。
> - **现象**：离线 AUC 很高，线上 CTR 暴跌；长期无人发现，直到业务投诉。
> - **根因**：无「模型包」原子性；无线上影子评测；预处理代码两份实现。
> - **补救**：一份预处理代码进模型包；镜像 digest 钉死；上线前影子流量对比分数分布；监控 CTR/业务
>   KPI 与模型版本标签联动告警。

**Tokenizer**
把文本切成模型认识的编号。训练用的切法和推理用的不是同一版，同一个句子会变成另一串编号，后面的权重就算对，分数也是另一个。

**normalize** 在进网络之前缩放特征，常见是
`(x − 训练集均值) / 训练集标准差`。推理必须用训练时记下的那组均值和标准差。它改的是
`x1`、`x2`、`x3`。Tanh 在网络里面，作用在加权和上。漏了 normalize，是特征尺度变了，不是少了一层
Tanh。本课的热度、哈希和名单位置在 `features_for` 里已经落在 0 到 1 附近。

**AUC**
是离线排序指标。随机抽一个「该排前面的」和一个「该排后面的」，模型给前者打分更高的比例。越接近 1
越好，0.5 等于瞎猜。它只说明在那份离线数据上排序看起来不错。

**CTR** 是线上点击率：点击次数除以曝光次数。用户真的点了才算。分数分布一变，点击会掉，AUC
仍可以很高。

---

### 9.2 模型热加载与灰度发布

#### 9.2.1 方案：使用 BentoML / Triton 封装 PyTorch 推荐模型为 gRPC 服务

**BentoML 概念示例**：

```python
import bentoml
import torch

@bentoml.service(traffic={"timeout": 50})
class RankService:
    def __init__(self):
        self.model = bentoml.models.get("ranker:1.0.0").to_runner()
        self.model.init_local()

    @bentoml.api(batchable=True)
    def rank(self, user_features: list[dict]) -> list[list[float]]:
        with torch.inference_mode():
            return self.model.run(user_features)
```

**Triton**：多框架模型仓库、动态 batch、HTTP/gRPC
齐备；适合多模型共卡。课堂可用其一做主演示，另一做对比。

#### 9.2.2 方案：模型版本切换（v1→v2）且无中断

策略：

1. **双载**：进程内同时加载 v1/v2，用路由键切换（内存成本高）。
2. **金丝雀 Deployment**：新 Pod 带 v2，流量 10% → 50% → 100%（与 §8.2 一致）。
3. **Triton model control API**：load/unload 版本，客户端指定 `model_version`。

```bash
# 概念：加载新版本后改默认版本
curl -X POST localhost:8000/v2/repository/models/ranker/load
# 客户端：
# model_name=ranker, model_version=2
```

**无中断检查单**：旧请求仍在旧版本完成；就绪探针在模型 load 完后再 Ready；失败自动摘流。

---

### 9.3 异步推理模式

#### 9.3.1 方案：Kafka + 推理 Worker 处理批量特征（双 11 场景仿真）

适用：特征预计算、候选集打分、非用户同步等待的路径。

```mermaid
flowchart LR
  OrderEvt[OrderPaid事件] --> Kafka[Kafka_features]
  Kafka --> Worker[InferenceWorker]
  Worker --> Model[RankModel]
  Worker --> Store[Redis特征/分数缓存]
  Store --> Online[在线推荐读取]
```

```python
# Worker 伪代码。本课没有这段实现。
# poll：最多取 64 条；不满就再等 50 毫秒，到点用已经取到的去算
for batch in consumer.poll_batches(max_records=64, timeout_ms=50):
    scores = model.rank([f.payload for f in batch])  # 这一批特征一起打分
    # user_id → 分数一次写入 Redis。在线推荐之后只读这里
    redis.mset({f.user_id: s for f, s in zip(batch, scores)})
    consumer.commit()  # 写完缓存再提交位置。还没写进 Redis 就提交，这批分数会丢
```

Worker 从 Kafka 攒一批，算完分数写入 Redis，再告诉 Kafka 这批已经处理过。在线接口只读这份缓存。

**双 11 仿真要点**：

1. 用历史峰值 × 系数灌 Kafka。
2. 观察 lag；Worker HPA 按 lag/CPU 扩容。
3. 在线 API 只读缓存，miss 时降级到默认热榜（合法降级体）。

**§9 小结**：模型包原子化；热加载/金丝雀保无中断；能异步就别占在线 SLA。

**第 9 节课堂**（PPT 第 43–45 页。验收：reload 后 `model_sha` 变了，Pod 的 `RESTARTS` 不变）

- `.pt` 是权重。推理服务是把它载进内存、听着端口的进程。本课是 CPU 上的小网络，没有 GPU。
- [`Ranker`](../demo/ms-lab/model-service/ranker.py) 是 3 个特征到 8 再到 1 个分数，`load_ranker` 用
  `weights_only=True`。[`train.py`](../demo/ms-lab/model-service/train.py) 里 `ranker_v1` 拟合
  `0.5/0.3/0.2`，`ranker_v2` 拟合 `0.8/0.15/0.05`；先写临时文件再 `replace`。`--seed`
  用来做出另一版权重。[`ModelRegistry.load`](../demo/ms-lab/model-service/service.py) 算出 `sha`
  后换掉内存里的对象，`/admin/reload-model` 不重启进程。`generation` 每次成功加载加 1。
- [`k8s/30-apps.yaml`](../demo/ms-lab/k8s/30-apps.yaml) 里，`recommend` 和 `recommend-canary`
  用同一镜像，`MODEL_VERSION` 分别是 `v1` 和 `v2`。initContainer 把镜像里的 `/app/models/*.pt` 拷到
  emptyDir `/models`，进程从 `/models` 读。热加载只换这个目录里的文件，容器继续跑。金丝雀是另起一套
  Pod，热加载是同一进程换权重。
- 和 Java 之间的契约是 `GET /api/recommend`。请求头 `X-User-Id`、`X-Canary`、`X-Experiment`。正文有
  `user_id`、`experiment`、`model_version`、`model_sha`、`canary`、`items`。响应头有
  `X-Version`、`X-Experiment`。
- 训练和推理各写一套预处理，离线指标好看，线上效果会掉。本课预处理写在 `model-service` 里。
- 用户正在等的推荐要短延迟。第 45 页的 Kafka Worker 和 Triton 不部署，不打开代码。`service.py`
  同时还挂着 `/health`、`/chaos/latency`。

### 演示

参考
[`ranker.py`](../demo/ms-lab/model-service/ranker.py)、[`train.py`](../demo/ms-lab/model-service/train.py)、[`service.py`](../demo/ms-lab/model-service/service.py)。先看两个
Pod 都是 `Running`，记下 `recommend` 的 `restartCount`。请求打到稳定版 `recommend:8080`，头是
`X-User-Id: u1`、`X-Experiment: ranker_v2`。`model_version` 仍是这套 Deployment 的 `v1`，变的是
`ranker_v2.pt` 的 `model_sha` 和分数。

```bash
kubectl -n ms-lab get pod -l 'app in (recommend,recommend-canary)'
kubectl -n ms-lab get pod -l app=recommend \
  -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}{"\n"}'
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.get('http://recommend:8080/api/recommend', headers={'X-User-Id':'u1','X-Experiment':'ranker_v2'}, timeout=10).json(), indent=4))"
```

加载前 `restartCount=0`。正文与上一节 `u1` 的推荐相同：`model_sha=96a667538d2c`，首位 `sku-2` /
`0.887`。

用种子 7 重训再加载。`train.py` 的参数是 `--out /models --names ranker_v2 --seed 7`，默认
`--steps 400`。

```bash
kubectl -n ms-lab exec deploy/recommend -c recommend -- \
  python /app/train.py --out /models --names ranker_v2 --seed 7
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.post('http://recommend:8080/admin/reload-model', json={'name':'ranker_v2'}, timeout=10).json(), indent=4))"
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.get('http://recommend:8080/api/recommend', headers={'X-User-Id':'u1','X-Experiment':'ranker_v2'}, timeout=10).json(), indent=4))"
```

一次实测：`final_mse=0.000143`，reload 返回 `sha=fb0c684a30e9`、`generation=6`。推荐正文里
`model_sha` 变成这个值，首位仍是 `sku-2`，分数变为 `0.8956`。`generation` 随已经加载过的次数加 1。

演示完用种子 42 训回去并加载，后面的 `ranker_v2` 分数才回到 `0.887`。然后再查一次
`restartCount`，并再打一次推荐。

```bash
kubectl -n ms-lab exec deploy/recommend -c recommend -- \
  python /app/train.py --out /models --names ranker_v2 --seed 42
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.post('http://recommend:8080/admin/reload-model', json={'name':'ranker_v2'}, timeout=10).json(), indent=4))"
kubectl -n ms-lab get pod -l app=recommend \
  -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}{"\n"}'
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.get('http://recommend:8080/api/recommend', headers={'X-User-Id':'u1','X-Experiment':'ranker_v2'}, timeout=10).json(), indent=4))"
```

一次实测：`final_mse=0.000093`，`sha` 回到 `96a667538d2c`，`generation` 变成 `7`，首位分数回到
`0.887`，`restartCount` 仍是 `0`。

验收：reload 后 `model_sha` 和分数都变，恢复种子 42 后回到原来的 `sha` 和分数，Pod 的 `RESTARTS`
不变。

### 实验

学员指出 reload 前后的 `model_sha`，并确认这个 Pod 的 `RESTARTS` 没有增加。种子改回 42
之后，首位分数回到 `0.887`。

[返回总览](#总览)

---

## 十、AI 辅助微服务治理（智能路由与弹性伸缩）

### 10.1 基于实时预测的智能路由

#### 10.1.1 方案：使用简单线性模型预测下游服务延迟，动态路由到最优实例

思路：对每个实例维护近期特征 → 预测下一窗口 RT → 网关/客户端选 RT 更优且健康的实例。

特征示例：

| 特征         | 来源                |
| ------------ | ------------------- |
| 过去 30s P95 | 本地滑动窗口 / 指标 |
| 进行中请求数 | 舱壁计数            |
| 是否同 AZ    | 元数据              |
| 最近错误率   | 熔断统计            |

```python
# 极简示意：线性打分，越小越好
def score(inst):
    return 0.7 * inst.p95_ms + 0.2 * inst.inflight + 0.1 * inst.error_rate * 1000

def pick(instances):
    healthy = [i for i in instances if i.state != "OPEN"]
    return min(healthy, key=score)
```

生产中可把模型换成梯度提升树；**课堂强调闭环**：预测错了要有探活与熔断兜底，AI 不能替代熔断。

#### 10.1.2 经验分享：模型特征漂移导致路由失效的监控方案

> **踩坑 Callout · 路由模型特征漂移**
>
> - **背景**：路由模型用「小时级平均 CPU」作特征；大促形态变为短脉冲，特征分布偏移。
> - **现象**：流量被导向实际更慢的实例；整体 P99 变差，却显示「模型置信度高」。
> - **补救**：监控特征分布 PSI/KL；监控「预测 RT vs 真实
>   RT」误差；误差超阈回退到轮询/加权；定期重训。
> - **原则**：**AI 路由是优化层，熔断与健康检查是安全层。**

---

### 10.2 AI 驱动的弹性伸缩

#### 10.2.1 方案：Prometheus 指标 + 时序预测（Prophet）提前扩缩容 Pod

反应式 HPA：CPU 高了再扩 → 总是慢半拍。

预测式：用历史 QPS/lag 预测下一高峰，提前扩容。

```python
from prophet import Prophet
import pandas as pd

df = pd.DataFrame({"ds": timestamps, "y": qps_series})
m = Prophet(daily_seasonality=True)
m.fit(df)
future = m.make_future_dataframe(periods=30, freq="min")
forecast = m.predict(future)
next_peak = forecast.tail(30)["yhat"].max()
desired_replicas = math.ceil(next_peak / qps_per_pod * safety_factor)
# 调用 K8s API 调整 Deployment replicas 或写 CRD
```

`fit` 是用历史数据确定这条曲线的参数，广义上就是训练。这里没有神经网络，也没有 `backward`。Prophet
把 QPS 看成一条缓慢变化的趋势，加上每天重复的起伏。

- `DataFrame` 把时间和 QPS 排成 Prophet 规定的两列。`ds` 是时间，`y` 是那一刻的每秒请求数。
- `Prophet(daily_seasonality=True)` 拟合时带上「一天之内的周期」，早高峰、晚高峰会按这个周期重复。
- `m.fit(df)` 用已经拿到的历史点把这条曲线定下来。
- `make_future_dataframe(periods=30, freq="min")` 在历史时间后面再加 30 个分钟点，往后看 30 分钟。
- `predict` 对历史和这 30 分钟都给出预测。`yhat` 是预测的 QPS。
- `tail(30)["yhat"].max()` 只看未来这 30 分钟里最高的预测值，当作下一阵高峰。
- `ceil(next_peak / qps_per_pod * safety_factor)` 用高峰除以每个副本能扛的
  QPS，再乘余量，向上取整，得到副本数。

课堂上的 `/scale` 是同一套做法。历史只有十几分钟，凑不齐「每天一个周期」，所以
[`app.py`](../demo/ms-lab/ai-governor/app.py) 里把 `daily_seasonality`
关了，只拟合这段短历史的趋势。

`qps_series` 不是 Prometheus 里的指标名。课堂上喂给 Prophet
的，是网关请求计数器算出来的每秒请求数，查询写在
[`ai-governor/app.py`](../demo/ms-lab/ai-governor/app.py)：

```text
sum(rate(http_server_requests_seconds_count{job="gateway"}[1m]))
```

`http_server_requests_seconds_count` 是累计次数。`rate(...[1m])` 取最近 1 分钟的每秒增量，`sum`
把网关各接口加在一起。这一个数是某一时刻的 QPS；把过去一段时间的这些点排起来，就是上面的
`timestamps` 和 `qps_series`。

Prometheus 页面是 `http://${MS_LAB_HOST}:30892/graph`。把这行贴进查询框，Table 看当前值，Graph
看曲线。同一条查询：

```bash
curl -G "http://${MS_LAB_HOST}:30892/api/v1/query" \
  --data-urlencode 'query=sum(rate(http_server_requests_seconds_count{job="gateway"}[1m]))'
```

要看一段历史，和 `/scale` 一样走 `query_range`。下面是最近 15 分钟、每 15 秒一个点：

```bash
END=$(date +%s)
START=$((END - 15 * 60))
curl -G "http://${MS_LAB_HOST}:30892/api/v1/query_range" \
  --data-urlencode 'query=sum(rate(http_server_requests_seconds_count{job="gateway"}[1m]))' \
  --data-urlencode "start=${START}" \
  --data-urlencode "end=${END}" \
  --data-urlencode 'step=15'
```

返回的 `values` 里，每个元素是 `[时间戳, QPS]`。Prophet 把时间戳放进 `ds`，把 QPS 放进 `y`。

**注意**：

1. 预测失败时回退到 CPU/QPS HPA。
2. 缩容要保守（冷却时间），扩容可激进。
3. GPU 池与 CPU 池分开预测（见 §13.3.2）。

**§10 小结**：智能路由/伸缩是「增强」，不是「替代」经典治理。

**第 10 节课堂**（PPT 第 46–47 页。验收：canary 变慢后 `best` 为 `recommend`；`engine` 为
`prophet`）

- [`route`](../demo/ms-lab/ai-governor/app.py) 的候选是
  `ROUTE_CANDIDATES=recommend:8080,recommend-canary:8080`。每个实例取
  `rate(recommend_latency_seconds_sum)/rate(..._count)`，用直线外推
  `horizon_s=30`，在有预测值的实例里选 `predicted_ms`
  更小的那个。一个预测值都没有时，用名单里的第一个。
- 这是优化。熔断和超时仍负责挡住故障。预测可以很自信却选到更慢的实例，这时退回按请求头路由。`recommend-bff`
  的 `SMART_ROUTING` 默认关着，这一节保持关闭。
- [`scale`](../demo/ms-lab/ai-governor/app.py) 调 `prophet_forecast`。查询是
  `sum(rate(http_server_requests_seconds_count{job="gateway"}[1m]))`。`QPS_PER_REPLICA=5`，`HEADROOM=1.2`。`APPLY`
  默认 false，`apply_replicas` 不会被调用，响应里 `applied` 为 false。样本少于 3 个时 `engine` 是
  `no-data`。Prophet 抛错时 `engine` 是 `linear-fallback`。
- 缩容要慢，扩容可以快。本课没有 GPU 池。

### 演示

`SMART_ROUTING` 与 `APPLY` 保持关闭。先给 `recommend-canary` 加 300 毫秒，向两个实例打 45 秒，再看
`/route`。`best` 应为 `recommend`，金丝雀的 `predicted_ms` 更高。看完立刻把延迟清成
0，后面的金丝雀用户才不会变慢。然后再看 `/scale`。第一次调用 Prophet 可能要几十秒。

```bash
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.post('http://recommend-canary:8080/chaos/latency', json={'ms': 300}, timeout=5).json(), indent=4))"
kubectl -n ms-lab exec -i deploy/ai-governor -- python - 45 <<'PY'
import sys, time, httpx
end = time.time() + float(sys.argv[1])
n = 0
with httpx.Client(timeout=5.0) as c:
    while time.time() < end:
        for base in ("http://recommend:8080", "http://recommend-canary:8080"):
            try:
                c.get(base + "/api/recommend", headers={"X-User-Id": f"u{n % 50}", "X-Experiment": "ranker_v1"})
            except Exception:
                pass
        n += 1
        time.sleep(0.1)
print("driven", n)
PY
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.get('http://127.0.0.1:8080/route', timeout=10).json(), indent=4))"
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.post('http://recommend-canary:8080/chaos/latency', json={'ms': 0}, timeout=5).json(), indent=4))"
```

一次实测：`driven 111`，`best` 为 `recommend`。`samples` 和斜率每次不同。金丝雀的 `last_ms` 约
301，`predicted_ms` 明显高于稳定版。

```json
{
    "service": "recommend",
    "best": "recommend",
    "reason": "min predicted latency",
    "candidates": [
        {
            "instance": "recommend:8080",
            "name": "recommend",
            "samples": 8,
            "last_ms": 0.53,
            "slope_ms_per_min": 0.059,
            "predicted_ms": 0.59
        },
        {
            "instance": "recommend-canary:8080",
            "name": "recommend-canary",
            "samples": 7,
            "last_ms": 301.48,
            "slope_ms_per_min": 294.451,
            "predicted_ms": 523.95
        }
    ],
    "horizon_s": 30
}
```

延迟清掉之后，先对网关打 6 次 `GET /api/recommend`（带 `u1` 的 token），再问副本建议。查询参数
`minutes=15`、`step_s=15`。

```bash
TOKEN=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u1"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
for _ in 1 2 3 4 5 6; do
  curl -s -o /dev/null "http://${MS_LAB_HOST}:30888/api/recommend" -H "Authorization: Bearer $TOKEN"
done
kubectl -n ms-lab exec deploy/ai-governor -- python -c \
  "import httpx,json; print(json.dumps(httpx.get('http://127.0.0.1:8080/scale', params={'minutes':15,'step_s':15}, timeout=120).json(), indent=4))"
```

一次实测：

```json
{
    "target": "recommend",
    "engine": "prophet",
    "history_points": 61,
    "query": "sum(rate(http_server_requests_seconds_count{job="gateway"}[1m]))",
    "last_qps": 0.4,
    "forecast_peak_qps": 2.281,
    "qps_per_replica": 5.0,
    "headroom": 1.2,
    "recommended_replicas": 1,
    "current_replicas": 1,
    "applied": false
}
```

验收：`best` 为 `recommend`，且金丝雀的 `predicted_ms` 更高；`engine` 为 `prophet`，`applied` 为
false，建议副本不少于 1。`last_qps` 和 `forecast_peak_qps` 每次不同。若 `engine` 是
`no-data`，再打几下推荐，等十几秒重试。

> **踩坑**：`prophet==1.1.6` 搭配 `cmdstanpy` 1.3.x 会报
> `'Prophet' object has no attribute 'stan_backend'`。[`ai-governor/requirements.txt`](../demo/ms-lab/ai-governor/requirements.txt)
> 把 `cmdstanpy` 固定为 `1.2.5`。

### 实验

学员在 `/route` 的两个候选里指出谁更慢，并说出这只是建议：`applied` 为 false，副本数没有被改掉。

[返回总览](#总览)

---

## 第二天 · 下午：AI 核心应用落地实战

**下午目标**：跑通推荐三阶段与 A/B；落地 AIOps
检测与根因；用综合演示把两天能力串成闭环。运维/测试学员侧重告警与 `/rca`；有开发基础者可选跟看 A/B
日志。

---

## 十一、智能推荐系统微服务实战

### 11.1 构建推荐服务链路

#### 11.1.1 架构：召回（协同过滤）→ 排序（DNN）→ 重排（规则）

```mermaid
flowchart LR
  Req[推荐请求] --> Recall[召回服务]
  Recall --> Rank[排序服务]
  Rank --> Rearrange[重排服务]
  Rearrange --> Resp[TopN结果]
  Recall -.候选数百.-> Rank
  Rank -.精排数十.-> Rearrange
```

| 阶段 | 目标             | 典型技术                        | SLA               |
| ---- | ---------------- | ------------------------------- | ----------------- |
| 召回 | 从海量物品拉候选 | 协同过滤、向量检索 Milvus、倒排 | 可并行多路召回    |
| 排序 | 精排打分         | DNN / ONNX Runtime              | 紧（P99 几十 ms） |
| 重排 | 业务规则         | 去已购、多样性、保量、合规      | 规则可热配        |

**多路召回合并**：热榜 + 向量相似 + 个性化 CF；每路配额，合并去重。

召回是从全部商品里先捞回一小批可能值得排的候选，不是随机抽。名字来自检索里的
recall：这一步宁可多捞，也不要把后面会排到前面的漏掉。本课只有热度这一路，代码是
[`recall`](../demo/ms-lab/model-service/service.py)：按 `POP` 从高到低取前 12 个，也就是 `sku-1` 到
`sku-12`。这 12 个才进入 [`features_for`](../demo/ms-lab/model-service/service.py) 和
[`Ranker`](../demo/ms-lab/model-service/ranker.py)。[`rearrange`](../demo/ms-lab/model-service/service.py)
再按分数留下 8 个。全场 20 个商品，没有全部送进网络。

#### 11.1.2 方案：召回服务（Milvus 向量检索）与排序服务（ONNX 模型）调用链

下面两段是示例，本仓库没有 Milvus，也没有 ONNX Runtime。

向量召回把每件商品变成一串数，叫向量。用户也有一串数。`milvus.search` 在 `item_emb` 里找和
`user_vector` 点积（`IP`）最大的 200 个，当作「和这个人最像」的候选。`nprobe`
是检索时看多少个分桶，越大越准，也越慢。

ONNX 是把已经训好的网络存成与框架无关的文件。`InferenceSession` 加载 `ranker_v1.onnx`，`sess.run`
对这一批特征打分，再按分数从高到低排。本课排序不用这条路径，用的是 PyTorch 的
[`Ranker.forward`](../demo/ms-lab/model-service/ranker.py)。

```python
# 召回：向量近邻。示例，本课不运行。
results = milvus.search(
    collection_name="item_emb",
    data=[user_vector],
    anns_field="embedding",
    param={"metric_type": "IP", "params": {"nprobe": 16}},
    limit=200,
)
candidate_ids = [h.id for h in results[0]]
```

```python
# 排序：ONNX。示例，本课不运行。
import onnxruntime as ort
sess = ort.InferenceSession("ranker_v1.onnx", providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
scores = sess.run(None, {"features": batch_features})[0]
ranked = sorted(zip(candidate_ids, scores), key=lambda x: -x[1])
```

订单主线如何接推荐：消费 `OrderPaid` / `ItemViewed`
更新用户向量（异步，§9.3）；下单页同步只读缓存结果。

---

### 11.2 性能与缓存优化

#### 11.2.1 方案：Redis 缓存特征向量 + Caffeine 本地热点缓存

本课没有这层缓存。每次推荐都在 [`features_for`](../demo/ms-lab/model-service/service.py)
里用热度、`crc32` 和名单位置现算 3 个特征，再交给
[`Ranker`](../demo/ms-lab/model-service/ranker.py)。

仓库里的 Redis 用于库存幂等键和订单
Outbox，不存特征向量。下面是商品量上来之后的一种做法，示例代码，本课不运行。

先查本进程里的 Caffeine。最多留 1 万条，写入 30 秒后过期。没有再查 Redis。Redis 也没有，才去 Milvus
或模型。本地缓存挡掉反复出现的热点用户，Redis 让多台机器共用同一份特征和召回结果。

键要带模型版本：`emb:user:{id}:v{modelVer}`。`v2` 不会读到 `v1` 算出来的向量。

```text
请求 → Caffeine（进程内热点用户/物品）→ Redis（特征向量、召回结果）→ Milvus/Model
```

```java
LoadingCache<String, float[]> localEmb = Caffeine.newBuilder()
    .maximumSize(10_000)                 // 进程内最多 1 万条
    .expireAfterWrite(Duration.ofSeconds(30))  // 写入 30 秒后作废
    .build(key -> redisEmbeddingStore.get(key)); // 本地没有则读 Redis
```

#### 11.2.2 经验分享：缓存穿透导致模型服务崩溃的限流方案

大量随机或已下线的 id 在 Caffeine 和 Redis 里都没有，请求会直接打到模型。缓存挡不住它们，GPU
会被打满。本课没有这层缓存，也没有 GPU。下面是这种打法出现之后的挡法，示例，本课不运行。

布隆过滤器或合法 id 名单先挡住不存在的
id。空结果也短时间放进缓存，同一次不存在的查询不会反复打到模型。模型入口单独限流，超限就返回热榜。

> **踩坑 Callout · 缓存穿透打爆模型**
>
> - **背景**：大量随机 userId / 已下线 itemId 查询；缓存全 miss；请求直打 GPU 推理。
> - **现象**：模型服务 GPU 打满、排队暴涨；正常用户 RT 恶化；可能 OOM。
> - **补救**：① 布隆过滤器 / 合法 ID 校验；② 空结果短 TTL 缓存；③ 模型入口独立 Sentinel
>   限流与隔离舱；④ 超限返回热榜降级。
> - **联动**：缓存命中率、模型排队长度、GPU util 进同一告警仪表盘。

---

### 11.3 A/B 测试框架集成

#### 11.3.1 方案：在网关层基于用户 ID 分流，对比推荐模型 v1/v2 的 CTR

分流要稳定：同一个 `userId` 每次算出同一个桶。人如果这次进 v1、下次进
v2，两边的点击就混在一起，实验就脏了。

本课把这件事拆开。网关只负责把人分进桶，推荐服务按桶名取对应的 `.pt`。金丝雀决定进哪套
Deployment，实验决定用哪套权重。

[`AuthHeaderFilter`](../demo/ms-lab/gateway/src/main/java/com/mslab/gateway/AuthHeaderFilter.java)
从 JWT 里取出 `userId`。请求已经带了 `X-Experiment` 就沿用；没带才分桶。实验桶是
`(userId + ":exp").hashCode()` 对 100 取模，小于 50 写成 `ranker_v1`，否则写成 `ranker_v2`。后面的
`:exp` 是盐，让这串哈希和金丝雀的哈希错开。金丝雀用的是不带盐的 `userId.hashCode()`，小于
`canary.percent`（默认 10）才写成 `true`。两个头都写进继续往下的请求，并在 `beforeCommit`
里写回响应，所以 `curl -D` 看得到。

[`RecommendBffApplication`](../demo/ms-lab/recommend-bff/src/main/java/com/mslab/recommend/RecommendBffApplication.java)
只看 `X-Canary` 选择 `recommend` 或 `recommend-canary`，把 `X-Experiment` 原样转给 Python。

[`service.py` 的 `recommend`](../demo/ms-lab/model-service/service.py) 在头是 `ranker_v1` 或
`ranker_v2` 时用它取对应的 `.pt`。别的值退回这套 Deployment 的默认实验：`MODEL_VERSION` 以 `2`
结尾时是 `ranker_v2`，否则是 `ranker_v1`。打完分打一行 JSON，`type` 为 `ab_split`，里面有
`user_id`、`experiment`、`model_version`、`items`。Prometheus 计数器 `recommend_requests_total`
的标签是 `experiment`。本课记下的是推荐请求次数，点击和 GMV 要另接埋点。

[`smoke-e2e.sh`](../demo/ms-lab/scripts/smoke-e2e.sh) 对 `u1` 到 `u100` 不带实验头打推荐。一次结果是
`canary=13/100`，`ranker_v2` 51 人、`ranker_v1` 49 人。固定
`X-Canary: false`、只改实验头时，首位分数不同，`model_version` 仍是
`v1`。课堂命令和两份正文在本节后面的演示里。

下面三行是同一思路的缩写，示例，本课不运行。`hashCode()` 对 100 取模得到 0 到
99。同一用户每次哈希一样，所以桶不变。小于 50 进 `ranker_v1`，大约一半人。本课在用户名后面加了
`:exp`，避免和 10% 金丝雀共用同一个哈希。`mutate().header(...)` 把实验名写进继续往下的请求。

```java
int bucket = Math.floorMod(userId.hashCode(), 100); // 0..99，同一 userId 每次相同
String exp = bucket < 50 ? "ranker_v1" : "ranker_v2"; // 约 50/50
exchange.getRequest().mutate().header("X-Experiment", exp).build();
```

曝光次数做分母、点击次数做分子，就是这个实验的点击率。按 `X-Experiment` 把两边的数分开，才能比 v1 和
v2。本课没有点击日志，这条公式是指标定义。

```text
ctr = clicks{exp="ranker_v2"} / impressions{exp="ranker_v2"}
```

#### 11.3.2 方案：为推荐服务增加一个实验层并输出分流日志（20 分钟）

**目标**：推荐链路打印 `userId, experiment, modelVersion, itemIds`；有点击埋点之后，可以用日志算粗
CTR。

前三步的代码已经在仓库里。第 4 步脚本打的是 100 个用户。第 5 步把 v2
改成固定的差结果，本课没有做；两套训练目标本来就不同，分数差在本节演示里能看见。

**步骤**：

1. 网关按 `userId` 做稳定哈希，写入 `X-Experiment`。见
   [`AuthHeaderFilter`](../demo/ms-lab/gateway/src/main/java/com/mslab/gateway/AuthHeaderFilter.java)。
2. 推荐服务读这个头，选择 `ranker_v1` 或 `ranker_v2` 的权重。进哪套 Deployment 仍由 `X-Canary`
   决定。见 [`service.py`](../demo/ms-lab/model-service/service.py) 的 `recommend`。
3. 打分后打一行 JSON，`type` 为 `ab_split`，带上实验名和物品列表。
4. [`smoke-e2e.sh`](../demo/ms-lab/scripts/smoke-e2e.sh) 打 `u1` 到 `u100`。验收是两桶都不少于 35
   人。一次结果是 51 和 49。
5. 把 v2 换成固定的差结果，看指标差是否看得出来。这一步本课不运行。

**验收标准**：

- [ ] 同 userId 多次请求实验号不变
- [ ] 日志可被 jq/统计脚本聚合
- [ ] 与金丝雀发布的关系说得清（实验 ≠ 发布，但可共用切流技术）

**§11 小结**：三阶段解耦；缓存带版本；实验要稳定分桶。

**第 11 节课堂**（PPT 第 48–51 页。验收：两个实验的首位分数不同；同一用户的实验号不变）

- 第 48 页是下午的章节页，本节一起翻过去。这一节只讲一件事：`X-Canary` 选 Deployment，`X-Experiment`
  选权重。

| 维度     | 头                           | 决定什么                                                                                     |
| -------- | ---------------------------- | -------------------------------------------------------------------------------------------- |
| 金丝雀   | `X-Canary` / `MODEL_VERSION` | 请求进入哪套 Deployment。`true` 进 `recommend-canary`，响应头 `X-Version` 为 `v2`            |
| A/B 实验 | `X-Experiment`               | 排序配方 `ranker_v1` 或 `ranker_v2`，对应两个 `.pt`。分数跟着变，请求仍进原来那套 Deployment |

- [`recall`](../demo/ms-lab/model-service/service.py) 按热度取 12
  个，[`features_for`](../demo/ms-lab/model-service/service.py) 用 `crc32`
  做特征，[`rearrange`](../demo/ms-lab/model-service/service.py) 留下 8 个。三行日志共用
  `request_id`，结束再打一行 `ab_split`。`kubectl logs` 里看到的是 BentoML
  访问日志：`GET /api/recommend` 返回 200。三阶段是否跑通，看响应里的 `experiment`、`model_sha` 和
  `items[0]`。
- 第 49–50 页的 Milvus、ONNX、Caffeine 和 Redis 特征缓存不部署。缓存键要带模型版本。大量不存在的 id
  会打到模型上，空结果短时间缓存，超限退回热榜。
- 分桶哈希第 8 节已经在
  [`AuthHeaderFilter`](../demo/ms-lab/gateway/src/main/java/com/mslab/gateway/AuthHeaderFilter.java)
  里看过。同一个 `userId` 每次进同一边。实验和发布可以共用切流办法，两者解决的问题不同。
- [`recommend-bff`](../demo/ms-lab/recommend-bff/src/main/java/com/mslab/recommend/RecommendBffApplication.java)
  把请求转发给 Python：连接超时 300 毫秒、读超时 1000 毫秒。超时或异常时
  [`fallbackBody`](../demo/ms-lab/recommend-bff/src/main/java/com/mslab/recommend/RecommendBffApplication.java)
  返回 `sku-1` 到 `sku-8`、`score` 为 0、`degraded:true`、`model_version:"fallback"`，响应头
  `X-Degraded: true`。降级体的验收留到第 13 节。

### 演示

新开终端，先再 export 一次节点地址，再拿 `u1` 的 token。两次都固定 `X-Canary: false`，只改
`X-Experiment`。两次的 `items[0].score` 应不同，`model_version` 都仍是 `v1`。第 9 节若没把种子改回
42，`ranker_v2` 的 `model_sha` 和分数会对不上。

```bash
export MS_LAB_HOST=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
TOKEN=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u1"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -s "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $TOKEN" -H 'X-Canary: false' -H 'X-Experiment: ranker_v1' \
| python3 -m json.tool
curl -s "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $TOKEN" -H 'X-Canary: false' -H 'X-Experiment: ranker_v2' \
| python3 -m json.tool
```

`ranker_v1`：`model_sha=adeedd926a3f`，首位 `sku-6` / `0.7515`。

```json
{
    "user_id": "u1",
    "experiment": "ranker_v1",
    "model_version": "v1",
    "model_sha": "adeedd926a3f",
    "canary": false,
    "items": [
        { "sku": "sku-6", "score": 0.7515 },
        { "sku": "sku-4", "score": 0.7348 },
        { "sku": "sku-2", "score": 0.7157 },
        { "sku": "sku-10", "score": 0.7155 },
        { "sku": "sku-5", "score": 0.6889 },
        { "sku": "sku-11", "score": 0.6777 },
        { "sku": "sku-7", "score": 0.6556 },
        { "sku": "sku-3", "score": 0.5895 }
    ]
}
```

`ranker_v2`：`model_sha=96a667538d2c`，首位 `sku-2` / `0.887`。这就是第 8 节 `u1` 不带头时的那一份。

```json
{
    "user_id": "u1",
    "experiment": "ranker_v2",
    "model_version": "v1",
    "model_sha": "96a667538d2c",
    "canary": false,
    "items": [
        { "sku": "sku-2", "score": 0.887 },
        { "sku": "sku-4", "score": 0.8427 },
        { "sku": "sku-1", "score": 0.8388 },
        { "sku": "sku-3", "score": 0.8017 },
        { "sku": "sku-6", "score": 0.794 },
        { "sku": "sku-5", "score": 0.7933 },
        { "sku": "sku-7", "score": 0.7187 },
        { "sku": "sku-10", "score": 0.655 }
    ]
}
```

再去掉实验头，连打两次。两次响应头相同：

```bash
curl -s -D - -o /dev/null "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $TOKEN" | grep -i -E 'X-Canary|X-Experiment|X-Version'
curl -s -D - -o /dev/null "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $TOKEN" | grep -i -E 'X-Canary|X-Experiment|X-Version'
```

```text
X-Version: v1
X-Canary: false
X-Experiment: ranker_v2
```

验收：两次 `items[0].score` 不同。`u1` 不带实验头时，两次的 `X-Experiment` 都是 `ranker_v2`。第 8 节
`u1..u100` 的两桶各不少于 35。

### 实验

学员指出两个首位分数，并说出这是实验头换了权重，人仍停在稳定版。再指出去掉实验头之后，两次实验号相同。

[返回总览](#总览)

---

## 十二、AIOps 实践：智能异常检测与根因分析

### 12.1 基于日志的异常检测

#### 12.1.1 方案：使用 Fluentd + 隔离森林算法实时检测异常日志模式

流水线：

```text
App 日志 → Fluentd → 特征化（模板化、计数）→ IsolationForest → 异常事件 → 告警/工单
```

```python
from sklearn.ensemble import IsolationForest
import numpy as np

# X: 每分钟窗口的模板计数向量
clf = IsolationForest(contamination=0.02, random_state=42)
clf.fit(X_train)
pred = clf.predict(X_live)  # -1 异常
```

日志模板化：把数字/ID 变量替换成占位，避免「每条都唯一」导致统计失效。

#### 12.1.2 经验分享：误报率过高如何调整（监督学习 + 标注反馈）

> **踩坑 Callout · AIOps 误报**
>
> - **背景**：隔离森林 contamination 设太大；发布窗口、定时任务被当异常。
> - **现象**：夜间告警风暴；oncall 关闭通知 → 真正故障漏报。
> - **补救**：标注反馈闭环（告警 →
>   有用/无用）；引入简单监督模型；维护「已知变更窗口」抑制；按业务时段自适应阈值（见 12.2）。
> - **指标**：跟踪精确率/召回率，而不是只看「检出了多少」。

---

### 12.2 指标异常检测与告警收敛

#### 12.2.1 方案：Prometheus 指标 + 时序异常检测（3-sigma 自适应、STL 分解）

**3-sigma 自适应**：对滑动窗口算 μ、σ，超出 μ±kσ 告警；夜间 σ 更小，阈值应随窗口变。

**STL 分解**：拆出趋势 / 季节 / 残差，对残差做检测，减少「每天早晚高峰」误报。

```python
# 伪代码
seasonal, trend, resid = stl_decompose(success_rate_series)
if abs(resid[-1]) > threshold_adaptive:
    emit_alert("order_success_rate_anomaly")
```

告警收敛：同一根因窗口合并；抑制 flapping；相关告警归并到「变更/依赖」故事线。

#### 12.2.2 方案：为订单成功率指标配置智能告警（减少夜间误报）（15 分钟）

**目标**：白天/夜间使用不同基线或 STL 残差阈值；人为注入成功率下降时仍能告警。

**步骤**：

1. 导出 `orders_total{status=...}` 成功率序列。
2. 实现简易检测脚本（3-sigma 分时段 **或** STL 残差）。
3. 用历史正常夜间数据验证：误报接近 0。
4. 注入故障（提高库存错误率），确认告警触发。
5. 把告警接到 webhook / 邮件（课堂可用控制台打印代替）。

**验收标准**：

- [ ] 正常夜间回放无明显误报
- [ ] 注入故障后告警延迟可接受（如 < 2 分钟）
- [ ] 告警文案含当前值、基线、关联 Trace 入口链接（可先占位）

---

### 12.3 关联根因分析（基于调用链）

#### 12.3.1 方案：当订单错误率飙升，自动关联 Trace 并定位到故障服务

算法直觉：

1. 指标检测：`order` 错误率上升。
2. 拉出时间窗内错误 Trace 集合。
3. 统计错误 Span 落在哪些服务 / 哪些操作；找「最先变慢或变错」的公共祖先下游。
4. 输出：`疑似根因 = inventory-service.reserve P99 升 + 超时占比`。

```text
order.create ERROR 40%
  ├─ user.check OK
  ├─ inventory.reserve TIMEOUT 38%  ← 根因候选
  └─ account.freeze OK（未调用到）
```

#### 12.3.2 经验分享：分布式环境下 AI 根因分析的常见失效案例

> **踩坑 Callout · 根因分析失效**
>
> - **案例 A**：采样率过低，错误 Trace 几乎没有 → 统计无意义。\
>   **补救**：错误强制全采样；正常流量低采样。
> - **案例 B**：时钟不准，Span 时间线错乱。\
>   **补救**：NTP；依赖因果序与父子关系而非绝对时间。
> - **案例 C**：把「共享基础设施」当业务根因（如整集群 DNS 抖）。\
>   **补救**：引入节点/网络层黄金信号，做多层关联。
> - **案例 D**：模型只学「相关性」：错误总伴随「日志量上升」就报日志系统。\
>   **补救**：用变更事件、部署版本作协变量；人工反馈。

**§12 小结**：检测要控误报；根因要靠 Trace+指标+变更，AI 给候选不给真理。

**第 12 节课堂**（PPT 第 52–54 页。验收：STL 尖峰落在第 40 点；日志突发窗口被标出）

- 这一节用合成数据验收。真实调用链的第一名放到第 13 节。
- [`log_anomalies`](../demo/ms-lab/aiops-detector/anomaly.py) 先把数字和 id
  换成占位，再按窗口喂给隔离森林。误报太多，值班的人会把通知关掉。Fluentd 不部署。
- [`loop`](../demo/ms-lab/aiops-detector/app.py) 里白天成功率低于 0.99 告警，北京时间 0 点到 7
  点低于 0.85 告警。样本够 5 个以后，低于均值再减去一段波动也告警。没有订单时不要把成功率当成 0。
- [`stl_anomalies`](../demo/ms-lab/aiops-detector/anomaly.py) 先去掉趋势和每天的起伏，只对残差判断。
- [`rca.py`](../demo/ms-lab/aiops-detector/rca.py) 从 Jaeger 拉入口服务 `gateway` 的
  Trace，按服务算自身耗时（span 耗时减去子 span），和中位数基线比出超额耗时。总超额不足
  [`EXCESS_MIN_MS`](../demo/ms-lab/aiops-detector/rca.py)（20 毫秒）时，延迟这一维不参与打分。打分是
  0.7 乘超额耗时占比加 0.3 乘错误起点占比。采样太稀、时钟不准、整集群网络在抖，都会指错。第 13 节的
  `chaos.sh` 会把 `inventory-service` 排到第一。

### 演示

先看检测器还活着。`ok` 为 true。`last_alert`
可能是更早的失败订单留下的，这一节的验收用下面的合成数据。

```bash
kubectl -n ms-lab exec deploy/aiops-detector -- python3 -c \
  'import json,urllib.request; print(json.dumps(json.load(urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=10)), indent=4))'
```

```json
{
    "ok": true,
    "service": "aiops-detector",
    "last_alert": "ALERT order_success_rate=0.000 thr=0.99 mu=0.633 hour=20",
    "samples": [1.0, 1.0, 1.0, 1.0, 1.0]
}
```

曲线长 72，周期 12，第 40 点改成 160。日志是 20 个正常窗口，每个窗口 10 条 `INFO`，再加 40 条
`ERROR`，`window_s=30`。

```bash
kubectl -n ms-lab exec -i deploy/aiops-detector -- python3 - <<'PY'
import json, math, urllib.request

def post(path, body):
    req = urllib.request.Request(
        "http://127.0.0.1:8080" + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return json.load(urllib.request.urlopen(req, timeout=30))

series = [100 + 10 * math.sin(2 * math.pi * i / 12) for i in range(72)]
series[40] = 160
stl = post("/anomaly/stl", {"series": series, "period": 12})
print("stl enough", stl.get("enough_data"), "anomalies", stl.get("anomaly_indices"))

lines = []
for w in range(20):
    for j in range(10):
        lines.append({"ts": 1700000000 + w * 30 + j, "text": f"INFO order created id={w * 100 + j}"})
for j in range(40):
    lines.append({"ts": 1700000000 + 20 * 30 + j % 25, "text": f"ERROR feign.RetryableException: Read timed out id={j}"})
logs = post("/anomaly/logs", {"lines": lines, "window_s": 30})
print("log enough", logs.get("enough_data"), "windows", len(logs.get("anomalous", [])))
for w in logs.get("anomalous", []):
    print("window", {k: w.get(k) for k in ("n", "errors", "error_ratio", "score")})
PY
```

```text
stl enough True anomalies [40]
log enough True windows 2
window {'n': 20, 'errors': 20, 'error_ratio': 1.0, 'score': -0.7671}
window {'n': 20, 'errors': 20, 'error_ratio': 1.0, 'score': -0.7691}
```

验收：STL 异常点包含 40。日志至少标出两个错误比例为 1 的窗口。`score` 的具体小数每次可以不同。

### 实验

学员指出第 40 点，并说出日志里被标出的是错误突然变多的那两个窗口，它们的 `error_ratio` 都是 1。

[返回总览](#总览)

---

## 十三、综合项目演示：AI 原生微服务系统

### 13.1 完整场景串联

#### 13.1.1 用户访问 → 网关智能路由 → 订单服务（分布式事务）→ 推荐服务（模型推理）→ 异常检测实时告警 → 自动弹性伸缩

```mermaid
sequenceDiagram
  participant U as User
  participant GW as Gateway
  participant O as Order
  participant I as Inventory
  participant R as Recommend
  participant D as Detector
  participant S as Autoscaler
  U->>GW: 下单+推荐页
  GW->>GW: JWT验签与智能路由
  GW->>O: createOrder
  O->>I: 事务消息/预留
  O-->>GW: 订单结果
  GW->>R: recommend
  R-->>U: 推荐列表
  D->>D: 指标/日志检测
  D->>S: 预测扩容建议
  S->>R: scale replicas
```

**课堂串讲清单**（每步对应昨天/上午章节）：

| 步骤              | 对应能力   |
| ----------------- | ---------- |
| JWT + 灰度头      | §4         |
| 智能选实例        | §10.1      |
| 下单与库存一致    | §6         |
| 推荐三阶段 + 缓存 | §11        |
| 熔断降级          | §5         |
| 异常检测与扩容    | §12、§10.2 |

---

### 13.2 故障注入与自愈

#### 13.2.1 方案：随机注入服务延迟，观察熔断、智能路由切换、告警触发

故障注入方式：

```bash
# 示例：对库存加 2s 延迟（可用 toxiproxy / 混沌模块 / 代码开关）
curl -X POST inventory:8080/chaos/latency -d '{"ms":2000}'
```

观察顺序：

1. 订单 P99 上升 → Sentinel 慢调用熔断 OPEN。
2. 智能路由降低坏实例权重 / 摘除。
3. 成功率指标触发智能告警。
4. （可选）扩容推荐或订单副本；故障恢复后 HALF_OPEN → CLOSED。

**复盘白板**：画出「注入点 → 保护机制 → 信号 → 人/系统动作」。

---

### 13.3 性能与资源压测

#### 13.3.1 方案：使用 wrk + GPU 监控展示模型服务吞吐量

```bash
wrk -t4 -c64 -d60s -s recommend.lua http://gateway/api/recommend
# GPU
nvidia-smi dmon -s u
```

记录：QPS、P99、GPU util、batch size。调动态 batch，看吞吐升、延迟是否破 SLA。

#### 13.3.2 经验分享：大促前 AI 容量评估的常见误区（CPU/GPU 混合调度）

> **踩坑 Callout · AI 容量评估误区**
>
> - **误区 1**：用 CPU 服务的 HPA 曲线直接套 GPU 服务 → GPU 利用率与 CPU 不对齐。
> - **误区 2**：只压平均值，不压「推荐突刺 + 下单突刺」同位出现。
> - **误区 3**：忽略模型切换期间双版本占双倍显存。
> - **误区 4**：认为扩 Pod 就能扩 GPU —— 节点没有卡时只是 Pending。
> - **做法**：分池压测；显存水位告警；金丝雀双载要算显存；备好 CPU 降级模型。

**§13 小结**：综合演示的价值是「机制联动」，不是新概念堆砌。

**第 13 节课堂**（PPT 第 55 页。验收：终端打出 `CHAOS OK`）

- 一次访问串起两天：网关验签和灰度，订单与库存，推荐三阶段，然后是检测和扩容建议。对照第 55
  页那张表，每一步指回前面的节。
- [`chaos.sh`](../demo/ms-lab/scripts/chaos.sh) 按这个顺序做：库存变慢，下单出现降级体，`/rca`
  的第一名是 `inventory-service`；清掉库存延迟后把金丝雀拖慢，`/route`
  改选稳定版；金丝雀慢过推荐编排的读超时，[`fallbackBody`](../demo/ms-lab/recommend-bff/src/main/java/com/mslab/recommend/RecommendBffApplication.java)
  仍返回 8 个商品，头上有 `X-Degraded: true`。脚本退出时自己清掉两处延迟。
- CPU 的扩容曲线套不到
  GPU。只压平均值，看不出推荐和下单叠在一起的尖峰。两个版本同时载入会占两份显存。节点没有卡时，多加
  Pod 只会停在 Pending。本课不跑 wrk，也没有 GPU。

### 演示

在 `/root/ms-lab` 跑完整脚本。它会自己清掉注入的延迟。这一步含大约 45 秒打流量，中间参考第 55
页，看每一步对应哪一节。

```bash
cd /root/ms-lab
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/chaos.sh
```

| 步骤 | 参数                                                       | 看到什么                                                                                  |
| ---- | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| 1    | `inventory` 延迟 `2000` 毫秒，`u2` 对 `sku-2` 下 12 单     | 12 笔都是 `degraded:true`，`code=INVENTORY_UNAVAILABLE`                                   |
| 2    | 等约 10 秒后查 `/rca?entry=gateway&minutes=5`              | `top1=inventory-service`。一次实测 `traces=200`，`score=0.4939`，`excess_self_ms=24022.6` |
| 3    | 清掉库存延迟；`recommend-canary` 延迟 `300` 毫秒，再打流量 | `best` 为 `recommend`，金丝雀的预测延迟更高。一次实测稳定版 `0.56`，金丝雀 `353.54`       |
| 4    | `recommend-canary` 延迟 `2500` 毫秒，超过 bff 读超时       | 金丝雀用户 `u10`，`X-Degraded: true`，`items` 有 8 个，`model_version` 为 `fallback`      |
| 清理 | 脚本退出时把两处延迟改回 `0`                               | `{"ok":true,"chaos_latency_ms":0}`                                                        |

库存变慢时，一笔下单的正文是：

```json
{
    "degraded": true,
    "ok": false,
    "inventory": {
        "ok": false,
        "code": "INVENTORY_UNAVAILABLE",
        "degraded": true,
        "message": "feign.RetryableException: Read timed out executing POST http://inventory-service:8080/api/inventory/sku-2/reserve"
    },
    "code": "INVENTORY_UNAVAILABLE",
    "message": "feign.RetryableException: Read timed out executing POST http://inventory-service:8080/api/inventory/sku-2/reserve"
}
```

根因排序的前三名，一次实测：

```text
traces=200 top1=inventory-service
  inventory-service  score=0.4939  excess_self_ms=24022.6
  order-service      score=0.1986  excess_self_ms=9658.0
  recommend-bff      score=0.0036  excess_self_ms=173.0
```

`traces` 和分数每次不同。验收看 `top1` 是 `inventory-service`。终端依次出现
`inventory chaos OK`、`RCA OK`、`route switch OK`、`bff fallback OK`，最后是 `CHAOS OK`。

### 实验

学员按顺序说出这四句：库存慢、根因指向库存、路由离开变慢的金丝雀、推荐返回了 8
个降级商品而不是空列表。

[返回总览](#总览)

---

## 十四、课程总结与延展

### 14.1 微服务 + AI 的后续演进方向

#### 14.1.1 大语言模型（LLM）辅助代码生成与运维对话

| 场景                    | 价值     | 风险                     |
| ----------------------- | -------- | ------------------------ |
| 生成 Feign/契约测试骨架 | 提速     | 幻觉字段，需契约测试兜底 |
| 对话查指标 / 写 PromQL  | 降门坎   | 权限与提示注入           |
| 事故摘要                | 缩短复盘 | 必须引用原始 Trace/日志  |

落地建议：LLM 只读可观测数据；变更操作走人工或 Runbook 审批；提示中强制带 TraceId。

#### 14.1.2 WebAssembly + AI 边缘推理

- 在边缘（CDN/网关/设备）跑轻量模型：风控特征、简单分类。
- Wasm 隔离好、冷启动快；适合近用户低延迟。
- 与中心 GPU 大模型形成「边小中心大」分工。

---

### 14.3 Q&A + 针对性答疑

#### 14.3.1 针对学员实际业务场景的架构建议（互动讨论）

**讨论引导问题**：

1. 你现在的系统是单体、模块化单体，还是已微服务？最大痛点是发布、性能还是故障半径？
2. 跨服务事务真实频率？能否通过合并聚合根消掉？
3. 是否已有统一网关与观测？缺哪根柱子？
4. AI 部分是「调用外部 API」还是「自备模型」？SLA 与 GPU 预算？
5. 团队规模与平台组编制？是否触及 Mesh 选型门槛？

**常见场景速配**：

| 学员场景        | 建议起点                                        |
| --------------- | ----------------------------------------------- |
| 中小 Java 电商  | 本课默认栈：Nacos + Gateway + Sentinel + Outbox |
| 已有 K8s 多语言 | 加强 Gateway/Ingress 与观测；Mesh 谨慎评估      |
| 先要 AI 推荐    | 先异步特征 + 缓存；在线路径尽量薄               |
| 强监管金融      | TCC/严谨状态机 + 全审计；AT 慎用                |

**两天知识地图回顾**：

```text
拆分 → 通信 → 发现配置 → 网关安全 → 韧性 → 一致性 → 观测
   → 幂等发布 → 模型服务化 → 智能治理 → 推荐 → AIOps → 综合闭环
```

**第 14 节课堂**（PPT 第 56–58 页。验收：`u10` 只变分数，`u1` 的版本和分数各来自一个头）

- 推荐有两个开关。[`X-Canary`](../demo/ms-lab/gateway/src/main/java/com/mslab/gateway/AuthHeaderFilter.java)
  决定人进哪套进程：`true`
  进金丝雀，[`X-Version`](../demo/ms-lab/recommend-bff/src/main/java/com/mslab/recommend/RecommendBffApplication.java)
  是 `v2`；`false` 进稳定版，`X-Version` 是
  `v1`。[`X-Experiment`](../demo/ms-lab/model-service/service.py)
  决定这套进程里用哪一份权重，`ranker_v1` 或 `ranker_v2`，分数跟着变。
- 第 8 节已经有基线：不写这两个头时，网关自己算。`u10` 进金丝雀，用 `ranker_v2`，首位 `sku-2` /
  `0.9029`。`u1` 进稳定版，用 `ranker_v2`，首位 `sku-2` / `0.887`。
- 这一节只补两下没打过的请求。`u10` 只加 `X-Experiment: ranker_v1`，人还留在金丝雀里。`u1` 同时写
  `X-Canary: true` 和 `X-Experiment: ranker_v1`，版本和分数都变。
- 第 13 节里把人送进变慢的 `recommend-canary` 的，是 `X-Canary: true`。只改
  `X-Experiment`，人还停在原来的进程上。

### 演示

讲师把这两下连着打。先取节点地址，再分别为两个人拿 token。`POST /public/token` 的正文是
`{"userId":"u10"}` 和 `{"userId":"u1"}`。

```bash
export MS_LAB_HOST=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
T10=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u10"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
T1=$(curl -sf -X POST "http://${MS_LAB_HOST}:30888/public/token" \
  -H 'Content-Type: application/json' -d '{"userId":"u1"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
```

`u10` 的请求不写 `X-Canary`，只加 `X-Experiment: ranker_v1`。`curl -D -` 把响应头打在正文前面。

```bash
curl -sS -D - -o /tmp/u10-exp.json "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $T10" -H 'X-Experiment: ranker_v1'
python3 -m json.tool /tmp/u10-exp.json
```

```text
HTTP/1.1 200 OK
X-Version: v2
Content-Type: application/json
Content-Length: 406
Date: <响应生成时间>
X-Canary: true
X-Experiment: ranker_v1
```

```json
{
    "user_id": "u10",
    "experiment": "ranker_v1",
    "model_version": "v2",
    "model_sha": "adeedd926a3f",
    "canary": true,
    "items": [
        { "sku": "sku-2", "score": 0.7506 },
        { "sku": "sku-12", "score": 0.7012 },
        { "sku": "sku-8", "score": 0.6888 },
        { "sku": "sku-1", "score": 0.6864 },
        { "sku": "sku-4", "score": 0.6819 },
        { "sku": "sku-11", "score": 0.6443 },
        { "sku": "sku-7", "score": 0.6069 },
        { "sku": "sku-6", "score": 0.5902 }
    ]
}
```

`u1` 的请求同时写 `X-Canary: true` 和 `X-Experiment: ranker_v1`。

```bash
curl -sS -D - -o /tmp/u1-both.json "http://${MS_LAB_HOST}:30888/api/recommend" \
  -H "Authorization: Bearer $T1" -H 'X-Canary: true' -H 'X-Experiment: ranker_v1'
python3 -m json.tool /tmp/u1-both.json
```

```text
HTTP/1.1 200 OK
X-Version: v2
Content-Type: application/json
Content-Length: 405
Date: <响应生成时间>
X-Canary: true
X-Experiment: ranker_v1
```

```json
{
    "user_id": "u1",
    "experiment": "ranker_v1",
    "model_version": "v2",
    "model_sha": "adeedd926a3f",
    "canary": true,
    "items": [
        { "sku": "sku-6", "score": 0.7515 },
        { "sku": "sku-4", "score": 0.7348 },
        { "sku": "sku-2", "score": 0.7157 },
        { "sku": "sku-10", "score": 0.7155 },
        { "sku": "sku-5", "score": 0.6889 },
        { "sku": "sku-11", "score": 0.6777 },
        { "sku": "sku-7", "score": 0.6556 },
        { "sku": "sku-3", "score": 0.5895 }
    ]
}
```

| 请求                                                      | 不带头时                              | 这次                                                                                                     |
| --------------------------------------------------------- | ------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `u10` 只加 `X-Experiment: ranker_v1`                      | `v2`，`ranker_v2`，`sku-2` / `0.9029` | 仍是 `X-Canary: true`、`X-Version: v2`，实验变成 `ranker_v1`，首位仍是 `sku-2`，分数 `0.7506`，商品 8 个 |
| `u1` 同时写 `X-Canary: true` 和 `X-Experiment: ranker_v1` | `v1`，`ranker_v2`，`sku-2` / `0.887`  | `X-Canary: true`，`X-Version: v2`，`ranker_v1`，首位 `sku-6` / `0.7515`，商品 8 个                       |

`u10` 只变了分数，人还在金丝雀里。`u1` 的版本从 v1 变成 v2，是 `X-Canary: true` 把他送进了
`recommend-canary`；首位和分数变了，是 `X-Experiment` 换成了 `ranker_v1`。

验收：两段正文和上表一致。能指出 `u10` 只变了分数，`u1` 的版本变化来自 `X-Canary`，分数变化来自
`X-Experiment`。

### 实验

跟做的人在自己的机器上打同两下。学员指出哪一次只变了分数，哪一次版本和分数都变了，分别是哪个头造成的。

[返回总览](#总览)

---

## 附录

### A. 组件与选型速查

| 能力       | 本课默认             | 可替换                 | 备注                                  |
| ---------- | -------------------- | ---------------------- | ------------------------------------- |
| 注册/配置  | Nacos                | Consul、Apollo（配置） | 中小团队一体省事                      |
| 网关       | Spring Cloud Gateway | APISIX、Nginx Ingress  | 过滤器保持薄                          |
| 同步调用   | OpenFeign            | RestClient、gRPC       | 超时必配                              |
| 熔断限流   | Sentinel             | Resilience4j           | 降级体禁止 null                       |
| 消息       | Kafka / RabbitMQ     | RocketMQ               | 事务消息可用 RocketMQ                 |
| 分布式事务 | Outbox + 消息        | Seata AT、TCC          | 热点慎用 AT                           |
| 追踪       | Jaeger / OTel        | SkyWalking             | 错误全采样                            |
| 指标       | Prometheus + Grafana | —                      | 业务指标打标签                        |
| 日志       | ELK                  | Loki + Grafana         | 控制采样与字段                        |
| 模型服务   | BentoML / Triton     | TorchServe、TFServing  | 版本与镜像钉死                        |
| 向量检索   | Milvus               | Faiss 单机             | 召回阶段                              |
| 编排       | Kubernetes `ms-lab`  | KubeClipper 单节点     | 课堂默认 K8s，不用 Compose、不用 kind |

---

### B. 分布式事务模式速查

| 模式           | 核心思想             | 典型陷阱       | 何时用       |
| -------------- | -------------------- | -------------- | ------------ |
| 本地事务       | 同库同连接           | 单体膨胀       | 聚合内       |
| Seata AT       | 自动 undo            | 锁竞争、长事务 | 短链路低冲突 |
| TCC            | Try/Confirm/Cancel   | 空回滚、悬挂   | 资金域       |
| Saga 编排/协同 | 补偿链               | 补偿失败难收口 | 长业务流程   |
| 事务消息       | 半消息与本地事务对齐 | 消费者未幂等   | 主发域事件   |
| Outbox         | 同行写事件表         | 轮询延迟       | 通用推荐     |

**Outbox 表结构示例**：

```sql
CREATE TABLE outbox (
  id           BIGINT PRIMARY KEY AUTO_INCREMENT,
  event_id     VARCHAR(64) NOT NULL UNIQUE,
  aggregate_id VARCHAR(64) NOT NULL,
  event_type   VARCHAR(128) NOT NULL,
  payload      JSON NOT NULL,
  status       VARCHAR(16) NOT NULL, -- NEW/SENT/ERROR
  created_at   TIMESTAMP NOT NULL,
  sent_at      TIMESTAMP NULL
);
```

---

### C. 可观测性栈与黄金信号映射

| 黄金信号   | 订单服务示例           | 推荐/模型服务示例            |
| ---------- | ---------------------- | ---------------------------- |
| Latency    | 下单 P95/P99           | 排序推理 P99、排队时间       |
| Traffic    | `orders_total` QPS     | 推荐请求 QPS、batch 大小     |
| Errors     | 下单失败率、Feign 5xx  | 模型 5xx、超时比             |
| Saturation | Tomcat 线程、DB 连接池 | GPU util、显存、推理队列深度 |

**关联键**：`traceId`、`orderId`、`userId`、`modelVersion`、`experiment`。

---

### D. 超时、重试、熔断推荐基线（需压测校准）

| 调用     | 连接超时 | 读超时  | 重试            | 熔断            |
| -------- | -------- | ------- | --------------- | --------------- |
| 用户校验 | 100ms    | 300ms   | 1 次            | 错误率          |
| 库存预留 | 100ms    | 800ms   | 0（无幂等键时） | 慢调用比例      |
| 账户冻结 | 100ms    | 800ms   | 0               | 慢调用比例      |
| 推荐排序 | 50ms     | 50–80ms | 0–1             | 慢调用 + 隔离舱 |
| 配置中心 | 200ms    | 1s      | 2 次            | —               |

---

### E. 踩坑 Callout 索引（10+）

| 编号 | 主题                       | 章节    |
| ---- | -------------------------- | ------- |
| 1    | 过度拆分导致分布式事务爆炸 | §1.1.2  |
| 2    | 盲目上 Service Mesh        | §1.3.1  |
| 3    | 消息堆积导致状态不同步     | §2.3.1  |
| 4    | Eureka 自我保护与僵尸实例  | §3.1.2  |
| 5    | 网关成为性能瓶颈           | §4.1.2  |
| 6    | 降级返回 null 引发 NPE     | §5.2.2  |
| 7    | TCC 悬挂与空回滚           | §6.2.3  |
| 8    | 全量日志打满磁盘           | §7.3.1  |
| 9    | 重试风暴                   | §8.1.2  |
| 10   | 训练推理环境不一致         | §9.1.2  |
| 11   | 路由模型特征漂移           | §10.1.2 |
| 12   | 缓存穿透打爆模型           | §11.2.2 |
| 13   | AIOps 误报风暴             | §12.1.2 |
| 14   | AI 根因分析失效            | §12.3.2 |
| 15   | 大促 AI 容量评估误区       | §13.3.2 |

---

### F. 课堂环节与建议时长

> **本班默认**：学员在 KubeClipper 集群的命名空间 `ms-lab`
> 上对照「验收关键词」确认；讲师投屏同步演示。\
> 跟做超时不阻塞后面的进度。第一天排障对照 lab 实录；第二天踩坑写在对应节的演示里。

| 环节                   | 时长   | 章节    | 验收关键词（全员）        | 本班执行                 |
| ---------------------- | ------ | ------- | ------------------------- | ------------------------ |
| 订单/库存/用户拆分讨论 | 10 min | §1.2.2  | 上下文图、同步/异步标注   | 全员白板                 |
| Feign 调库存           | 10 min | §2.1.2  | 超时、Fallback 非 null    | 本机 curl / 跟讲师演示   |
| 连接池参数热更新       | 10 min | §3.2.2  | 不重启生效                | 本机 Nacos + 下单验证    |
| 灰度标识过滤器         | 10 min | §4.2.2  | X-Canary、默认稳定        | 本机浏览器验收           |
| 慢调用比例熔断         | 15 min | §5.2.3  | 降级体 / OPEN 恢复        | 本机 `chaos.sh` 或跟演示 |
| 事务消息/Outbox        | 10 min | §6.2.4  | Stream 有 `order.created` | 本机 / 跟演示            |
| Jaeger Span            | 10 min | §7.3.2  | 链路可见                  | 全员打开本机 Jaeger UI   |
| 10% 金丝雀             | 15 min | §8.2.2  | 比例约 3–20/100           | 本机统计 / 跟演示        |
| A/B 实验层日志         | 20 min | §11.3.2 | 首位分数不同、实验号不变  | 本机跟做两次推荐         |
| 智能告警减夜间误报     | 15 min | §12.2.2 | 误报低、故障可检          | 本机 AIOps 接口          |

---

#### F.1 验收归属（单栈 `ms-lab`）

> 一个命名空间 `ms-lab`：Day 1 / §8 由 Java 服务验收，§9–§12 由 Python 服务验收，§13 混合。\
> **学员在 KubeClipper 节点上构建并 `ctr` 导入**（见 lab 文首，不要设 `KIND_CLUSTER`）；验收以
> `smoke-e2e.sh` / `chaos.sh` 与 UI 现象为准。

| 环节                         | 语言          | 验收（`smoke-e2e.sh` / `chaos.sh` 断言）                                                       | 说明                                       |
| ---------------------------- | ------------- | ---------------------------------------------------------------------------------------------- | ------------------------------------------ |
| 订单/库存/用户拆分讨论       | —             | 仅演示                                                                                         | 讨论题，无 lab 脚本                        |
| Feign 调库存                 | Java          | chaos 出现非 null 降级体                                                                       | 超时与降级体                               |
| 连接池参数热更新             | Java          | Nacos 发布后不重启生效                                                                         | 见统一实录 §3.3.2                          |
| 灰度标识过滤器               | Java          | JWT + `X-Canary`                                                                               | 默认稳定                                   |
| 慢调用比例熔断               | Java          | chaos 出现降级体                                                                               | Java 主路径为 Feign 超时，Sentinel 为辅    |
| 事务消息 / Outbox            | Java          | Redis Stream `order.created` 有消息                                                            | 「杀进程不丢事件」为仅演示                 |
| Jaeger Span                  | Java          | 服务名含 `order-service`；链路 gateway→order→inventory                                         | 显式 Span 为仅演示                         |
| 10% 金丝雀                   | Java + Python | u1..u100 中 3–20                                                                               | 回滚（`CANARY_PERCENT=0`）为仅演示         |
| 模型服务化 + 热加载          | Python        | 网关响应带 `model_sha`；重训 + reload 后 sha 变化且 `restartCount` 不变                        | §9                                         |
| 智能路由 / 预测扩缩容        | Python        | `/route` 在 canary 变慢后切到 `recommend`；`/scale` 为 `engine=prophet`                        | §10                                        |
| A/B 实验层                   | Java + Python | `X-Experiment` 改变首位分数；同一用户不带实验头时实验号不变                                    | 实验和发布共用切流，解决的问题不同，见 §11 |
| 智能告警 / STL / 日志 / 根因 | Python        | `/health`；STL 与 IsolationForest 合成数据检出；chaos 后 `/rca` 的 top1 为 `inventory-service` | 误报回放与标注反馈为仅演示                 |

> 「验收」指脚本中有断言；「仅演示」指讲义中的讲解或白板环节，无自动化断言。

### G. 课堂仓库与 K8s 访问

可运行教学栈：[`../demo/ms-lab/`](../demo/ms-lab/)（Namespace `ms-lab`，Java + Python 同栈）。

```text
demo/ms-lab/
  pom.xml                                   # Maven 多模块（Java）
  gateway/ order-service/ inventory-service/ user-service/ recommend-bff/   # Java
  model-service/                            # Python：BentoML + PyTorch（recommend / recommend-canary）
  ai-governor/                              # Python：/route 线性回归、/scale Prophet
  aiops-detector/                           # Python：阈值 / STL / IsolationForest / Trace 根因
  k8s/00-namespace.yaml … 10-infra … 30-apps … 40-rbac … 50-observability
  scripts/{build-load.sh,deploy.sh,smoke-e2e.sh,chaos.sh,publish-nacos-config.sh}
```

**NodePort**：

| 服务       | NodePort | 示例                          |
| ---------- | -------- | ----------------------------- |
| gateway    | 30888    | `http://${MS_LAB_HOST}:30888` |
| nacos      | 30848    | `/nacos/`                     |
| grafana    | 30890    | admin / admin                 |
| jaeger     | 30891    | UI `/`                        |
| prometheus | 30892    | `/api/v1/query`               |

```bash
# 在 KubeClipper 节点上。集群 demo 已存在，不要 kind create，不要设 KIND_CLUSTER。
cd /root/ms-lab
export DOCKER_MIRROR=docker.m.daocloud.io
unset KIND_CLUSTER
bash scripts/build-load.sh && bash scripts/deploy.sh
export MS_LAB_HOST=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
MS_LAB_HOST="$MS_LAB_HOST" bash scripts/smoke-e2e.sh
```

搭建和第一天的命令见
[`learning-microservices-in-2-days-lab.md`](./learning-microservices-in-2-days-lab.md) 的部署
§2.2。第 9–12 节的 Python 课堂命令在本讲义对应节的「演示」。

---

### H. 配置片段汇编

#### H.1 订单服务 application 摘要

```yaml
spring:
  application:
    name: order-service
  cloud:
    nacos:
      discovery:
        server-addr: ${NACOS_ADDR:127.0.0.1:8848}
      config:
        server-addr: ${NACOS_ADDR:127.0.0.1:8848}
        file-extension: yaml
    openfeign:
      client:
        config:
          default:
            connectTimeout: 200
            readTimeout: 800

management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,metrics
  tracing:
    sampling:
      probability: 1.0  # 课堂；生产错误全采、正常降采样
```

#### H.2 Sentinel 慢调用规则（JSON）

```json
[
  {
    "resource": "queryOrder",
    "grade": 1,
    "count": 500,
    "slowRatioThreshold": 0.5,
    "minRequestAmount": 20,
    "statIntervalMs": 1000,
    "timeWindow": 10
  }
]
```

#### H.3 网关限流 KeyResolver 提醒

- 登录用户：`X-User-Id`
- 匿名：IP
- 管理接口：单独更严的路由与 IP allowlist

---

### I. 术语表

| 术语           | 含义                                                     |
| -------------- | -------------------------------------------------------- |
| 限界上下文     | DDD 中术语与模型的边界                                   |
| 高内聚、低耦合 | 模块内部强相关，模块之间只通过窄接口依赖；拆分的基本原则 |
| 共同闭包       | 因同一原因、同一时间修改的功能放在同一个服务里           |
| 聚合根         | 一致性边界的入口实体                                     |
| 舱壁 Bulkhead  | 限制并发，防止耗尽共享线程池                             |
| 半消息         | 事务消息中先对消费者不可见的消息                         |
| Outbox         | 与业务同行写入的待发事件表                               |
| 金丝雀         | 小比例流量验证新版本                                     |
| 特征漂移       | 线上特征分布偏离训练/调参分布                            |
| 动态 Batching  | 聚集短时间请求一起推理以提吞吐                           |
| PSI            | Population Stability Index，分布漂移指标                 |
| SLI/SLO        | 服务水平指标/目标                                        |

---

### J. 延伸阅读

#### 架构图来源

正文图 1–图 25 位于 [`./images/microservices/`](./images/microservices/)。图 5、图 6
为课程自制示意；其余按原许可转载、未改图。Microsoft Learn 文档（含 Azure Architecture Center 与
Microsoft Entra）许可为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)（站点条款见
[Microsoft Learn Terms of Use](https://learn.microsoft.com/en-us/legal/termsofuse)；各文页脚另有 CC
BY 说明）。Kubernetes 文档许可为
[CC BY 4.0](https://github.com/kubernetes/website/blob/main/LICENSE)。Istio、gRPC、Nacos、Jaeger、Prometheus
文档许可为 [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)。

| 图 | 文件                                       | 来源                                                                                                                             |
| -- | ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| 1  | `azure-microservices-logical.png`          | [Microservices architecture style](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/microservices) |
| 2  | `azure-cicd-monolith-vs-microservices.png` | [CI/CD for microservices](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd)                              |
| 3  | `azure-strangler-fig.png`                  | [Strangler Fig](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)                                     |
| 4  | `azure-microservices-patterns.png`         | [Design patterns for microservices](https://learn.microsoft.com/en-us/azure/architecture/microservices/design/patterns)          |
| 5  | `spring-cloud-course-stack.png`            | 课程自制：本课 Spring Cloud 栈与组件演进                                                                                         |
| 6  | `spring-cloud-vs-istio.png`                | 课程自制：进程内 SDK vs Istio 边车                                                                                               |
| 7  | `k8s-components.png`                       | [Kubernetes cluster architecture](https://kubernetes.io/docs/concepts/architecture/)                                             |
| 8  | `istio-architecture.png`                   | [Istio architecture](https://istio.io/latest/docs/ops/deployment/architecture/)                                                  |
| 9  | `grpc-concept.png`                         | [Introduction to gRPC](https://grpc.io/docs/what-is-grpc/introduction/)                                                          |
| 10 | `azure-event-driven.png`                   | [Event-driven architecture](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/event-driven)         |
| 11 | `nacos-architecture.jpeg`                  | [Nacos architecture](https://nacos.io/en/docs/architecture/)                                                                     |
| 12 | `azure-health-endpoint.png`                | [Health Endpoint Monitoring](https://learn.microsoft.com/en-us/azure/architecture/patterns/health-endpoint-monitoring)           |
| 13 | `nacos-logical.png`                        | [Nacos architecture](https://nacos.io/en/docs/architecture/)（Logical architecture）                                             |
| 14 | `azure-gateway-routing.png`                | [Gateway Routing](https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-routing)                                 |
| 15 | `azure-oauth2-auth-code.png`               | [OAuth 2.0 authorization code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow)          |
| 16 | `azure-bulkhead-pool.png`                  | [Bulkhead](https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead)                                               |
| 17 | `azure-circuit-breaker-states.png`         | [Circuit Breaker](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)                                 |
| 18 | `azure-saga-overview.png`                  | [Saga](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)                                                       |
| 19 | `azure-saga-choreography.png`              | [Saga — Choreography](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)                                        |
| 20 | `azure-saga-orchestrator.png`              | [Saga — Orchestration](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)                                       |
| 21 | `azure-compensating-transaction.png`       | [Compensating Transaction](https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction)               |
| 22 | `jaeger-otel-architecture.png`             | [Jaeger architecture](https://www.jaegertracing.io/docs/latest/architecture/)                                                    |
| 23 | `prometheus-architecture.png`              | [Prometheus overview](https://prometheus.io/docs/introduction/overview/)                                                         |
| 24 | `azure-retry.png`                          | [Retry](https://learn.microsoft.com/en-us/azure/architecture/patterns/retry)                                                     |
| 25 | `azure-gateway-versions.png`               | [Gateway Routing — multiple versions](https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-routing)             |

- Stevens, Myers, Constantine — “Structured Design,” _IBM Systems Journal_ 13(2),
  1974（高内聚、低耦合）
- Robert C. Martin — _Clean Architecture_（单一职责、共同闭包、无环依赖）
- Eric Evans — _Domain-Driven Design_（限界上下文、聚合）
- Sam Newman — _Building Microservices_（拆分与演进）
- Vaughn Vernon — _Implementing Domain-Driven Design_（上下文映射）
- Chris Richardson — _Microservices Patterns_（第 2 章按业务能力与子域拆分；Saga、Outbox）
- Martin Fowler, James Lewis —
  [Microservices](https://martinfowler.com/articles/microservices.html)（按业务能力组织、数据归服务所有）
- 周志明 —
  《凤凰架构》，[边界：微服务的粒度](https://icyfenix.cn/methodology/forward-msa/granularity.html)
- Sentinel 官方文档 — 规则与控制台
- OpenTelemetry 规范 — Trace/Metrics/Logs 关联
- BentoML / NVIDIA Triton 文档 — 模型部署
- Prophet 文档 — 时序预测与季节性
- Google SRE Book — 黄金信号与错误预算

---

### L. 课后作业建议（可选）

1. **作业 A**：把课堂 Outbox 方案落到可运行的 order + inventory 两服务，并写一对账 SQL。
2. **作业 B**：为推荐排序加模型版本标签指标，做一次 v1/v2 影子对比报告（截图 Grafana）。
3. **作业 C**：写一份「本团队是否上 Service Mesh」的一页纸决策记录（对照 §1.3.1 检查表）。
4. **作业 D**：选一个真实业务接口，画出超时/重试/熔断/降级矩阵（对照附录 D）。

---

**文档结束** · 与大纲配套使用；代码片段为课堂示意，生产前需完成安全加固与压测校准。\
**修订**：实验环境为 KubeClipper 单节点 Kubernetes（集群 `demo`），不用 kind。环境步骤见 lab 文首。
