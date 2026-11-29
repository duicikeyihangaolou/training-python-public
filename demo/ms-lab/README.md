# ms-lab

这两天唯一的一套教学系统。Kubernetes 命名空间 `ms-lab`，大约 14 个
Pod：一个小电商的下单链路，加上推荐和看着这条链路的运维服务。

讲义开头的简表：[`../../doc/learning-microservices-in-2-days.md`](../../doc/learning-microservices-in-2-days.md)
的「这套 demo」。\
逐步命令和实测输出：[`../../doc/learning-microservices-in-2-days-lab.md`](../../doc/learning-microservices-in-2-days-lab.md)。

用户只打网关。浏览器或 curl 访问节点 IP 的 `30888`，后面的服务都在集群里用服务名互相调用。

```text
下单    gateway → order-service → user-service
                              └→ inventory-service
                              └→（同一事务写入订单和 Outbox）→ Redis Stream order.created

推荐    gateway → recommend-bff → recommend          （模型 v1）
                              └→ recommend-canary   （模型 v2，约 10% 用户）
```

`ai-governor` 读 Prometheus，比较两个排序实例并给出副本建议。`aiops-detector` 读 Prometheus、Pod
日志和 Jaeger，判断故障更像出在哪一个服务。

## 业务服务

| 服务                | 语言   | 做什么                                                                                                                                                                                                                                                                                |
| ------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `gateway`           | Java   | 大门。`POST /public/token` 发 JWT。其余路径要带 `Authorization: Bearer`。按 `userId` 的稳定哈希盖上 `X-Canary`（约 10% 为 true）和 `X-Experiment`（两种排序配方各一半）。                                                                                                             |
| `user-service`      | Java   | 用户是否存在。订单下单前 `GET /api/users/{userId}`。内存里的用户表，没有独立数据库。                                                                                                                                                                                                  |
| `inventory-service` | Java   | 库存。`POST /api/inventory/{sku}/reserve` 按 SKU 预留。Redis `SETNX` 认 `X-Idempotency-Key`：同一键第二次返回 `DUPLICATE`，数量不再减。库存数字在进程内存里。`POST /chaos/latency` 可注入延迟，供熔断演示。                                                                           |
| `order-service`     | Java   | 订单。`POST /api/orders` 先问用户、再预留库存；都成功才把订单和一条 Outbox 事件写进同一个本地事务（H2 文件库，所以 Deployment 用 Recreate，不能两个 Pod 同时写）。库存超时或失败时返回非空降级体（`degraded: true`），不把调用线程一直占着。`/health` 带回当前连接池 `pool.maxSize`。 |
| `recommend-bff`     | Java   | 推荐的 Java 入口。`GET /api/recommend` 把请求转给 Python。连接超时 300ms、读超时 1000ms；超时或异常仍返回 8 个商品，分数为 0，`model_version` 为 `fallback`，响应头 `X-Degraded: true`。                                                                                              |
| `recommend`         | Python | 排序模型 v1。BentoML 包一层小的 PyTorch 网络，三阶段日志是 `recall`、`rank`、`rearrange`。`POST /admin/reload-model` 重新读权重，Pod 不用重启。                                                                                                                                       |
| `recommend-canary`  | Python | 与 `recommend` 同一镜像，`MODEL_VERSION=v2`。网关把约 10% 用户分到这里。                                                                                                                                                                                                              |
| `ai-governor`       | Python | `GET /route` 用线性回归预测两个排序实例的延迟，选出预测更小的那个。`GET /scale` 用 Prophet 看网关 QPS，给出建议副本数。默认 `APPLY=false`，只建议，不改 Deployment。                                                                                                                  |
| `aiops-detector`    | Python | 后台按北京时间比较订单成功率。`/anomaly/stl` 看指标尖峰，`/anomaly/logs` 用 IsolationForest 看日志窗口，`/rca` 从 Jaeger 拉 Trace，按超额耗时和错误起点给嫌疑服务打分。                                                                                                               |

Java 五个业务服务注册到 Nacos。Python 的 `recommend` / `recommend-canary` 不注册；`recommend-bff` 用
Kubernetes 服务名调用它们。课堂上网关到订单、库存的转发同样走 Kubernetes 服务名，Nacos
用来在控制台看实例，以及推送订单的连接池配置。

订单连接池放在 Nacos 的 DataId `order-service.yaml`。发布新的 `maxSize` 后，`order-service` 的
`/health` 在几十秒内跟上，Pod 不重启。`POST /admin/reload` 只改当前进程里的值，重启后回到 Nacos
上的配置。

讲义里的单体还有一步「记账户流水」。这里没有账户服务，也没有账户 Pod。订单和 Outbox
行一起提交之后，`OutboxWorker` 每秒把状态为 `NEW` 的事件写进 Redis Stream
`order.created`，并调用库存的 confirm。这条 Stream 就是「下单成功后还要通知别人」。

## 基础设施

| 服务         | 做什么                                                                                                   | 从节点访问              |
| ------------ | -------------------------------------------------------------------------------------------------------- | ----------------------- |
| `nacos`      | Java 服务名单；订单连接池等配置。单机模式，容器重启会清空内嵌库，所以验收脚本每次会重新发布配置。        | `30848`，路径 `/nacos/` |
| `redis`      | 库存幂等键 `idem:evt:*`；订单事件流 `order.created`。                                                    | 仅集群内 `redis:6379`   |
| `jaeger`     | 接收各服务的 OTLP trace。一次下单应能看到 `gateway → order-service → inventory-service / user-service`。 | `30891`                 |
| `prometheus` | 抓 Java 的 `/actuator/prometheus` 和 Python 推荐服务的 `/metrics`。                                      | `30892`                 |
| `grafana`    | 数据源已接上 Prometheus，不预置仪表盘。登录 `admin` / `admin`。                                          | `30890`                 |

在虚拟机里访问这些端口时用节点内网 IP，不要用 `127.0.0.1`。

## 目录

```text
gateway/ order-service/ inventory-service/ user-service/ recommend-bff/   Java
model-service/          recommend 与 recommend-canary 共用的镜像
ai-governor/            /route 与 /scale
aiops-detector/         告警、STL、日志、/rca
k8s/                    00 命名空间、10 基础设施、30 应用、40 RBAC、50 观测
scripts/deploy.sh                 创建 /data/ms-lab 并 apply 上述清单
scripts/smoke-e2e.sh              下单、热更新、金丝雀、幂等、观测的断言
scripts/chaos.sh                  注入库存和 canary 延迟，检查降级与根因
scripts/publish-nacos-config.sh   把连接池参数发布到 Nacos
scripts/build-load.sh             从源码构建镜像。课堂机器已经导入镜像，不用跑
```

## 课堂上

学员机在开课前已经完成集群、镜像和 `deploy.sh`。看现象用 `kubectl -n ms-lab get pods`，入口是节点 IP
的 `30888`。不要在课堂上跑 `build-load.sh`。部署和验收命令以 lab 实录为准。
