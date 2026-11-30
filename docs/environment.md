# 基准环境约定

本基准的任务（说明、参考解、测试）都在下列环境下出题和验收。与 HarmonyOS 基准不同，Android 工程各自锁定了 JDK、Android SDK 和 Gradle 版本，所以**每个任务有自己的题目镜像**，不共用一个基础镜像；下面是所有任务共同遵守的部分。

| 项 | 约定值 |
| --- | --- |
| 容器平台 | `linux/amd64` |
| 基础镜像 | `ubuntu:22.04@sha256:08ea48a03a3e78ebc7cd526e6a275053223aadd88bfc09cc49b06d5281525fde`（按 digest 锁定） |
| 时区 / 语言 | `TZ=UTC`，`LANG=C.UTF-8` |
| 工程位置 | `/workspace/testbed` |
| Agent 网络 | 全部任务 `network_mode = "no-network"`（作答和评分阶段都断网，评分时只有模型网关可达） |
| Harbor | 0.23.0 |

## 在任务中的落地方式

### 上游代码与基线提交

- `environment/Dockerfile` 从上游仓库按 `metadata.start_sha` 拉取代码（或解开随包附带的源码快照），做必要的准备（如让工程能离线构建）后，重新提交成**一次**固定作者、固定时间的基线提交，多数任务在构建时校验这次提交的哈希。
- 多数任务把基线 git 另存一份在 `/opt/bench/baseline.git`，验证阶段据此导出 Agent 的改动，并检查基线未被篡改。

### JDK / Android SDK / Gradle

- JDK 随工程而定（JDK 8、11、17、21、25 都有），SDK 装在 `/opt/android-sdk`，compileSdk 28–37。
- 镜像构建时会跑一次预热构建，把 Gradle 依赖和 wrapper 预取到缓存里；Agent 阶段断网也能编译、跑测试。

### 模拟器

- `metadata.requires_emulator = true` 的任务（16 个）在验证阶段启动 x86_64 Android 模拟器跑界面走查和截图，宿主机必须支持 KVM（`/dev/kvm`）。
- 系统镜像以 `system-images;android-36;google_apis;x86_64` 为主，也有 API 35 和按工程固定的更低 API；截图模拟器多为 360 × 640、160 dpi。
- 不需要模拟器的任务用 JVM 单元测试和 Robolectric 评分。

### 视觉评审

- 视觉维度由结构/像素比对和 Gemini 截图评审共同决定，模型统一是 `gemini-3.8-flash`（`metadata.judge_model`，验证环境变量 `MODEL_NAME`；作弊检查也用它）。
- 验证环境必须提供 `GEMINI_API_KEY`。评测平台会自动注入；用本地 Harbor 跑时需要自己把它传进验证容器（见 [evaluation.md](evaluation.md#视觉评审的密钥)）。

### 资源与超时

| 项 | 取值 |
| --- | --- |
| CPU | 8 |
| 内存 | 16–40 GB |
| 磁盘 | 60–120 GB |
| 镜像构建超时 | 14400 s |
| Agent 超时 | 20000 s |
| 验证超时 | 10800–18000 s |

## Harbor 版本

- 使用 Harbor **0.23.0**：`uv tool install harbor==0.23.0`。21 个 `task.toml` 都通过了 Harbor 0.23.0 `TaskConfig` 的解析校验。
- 本仓库的任务包与 Efflora 评测平台上运行的版本一致，平台是验收和出成绩的标准环境；用本地 Harbor 完整跑通（构建 + Agent + 验证）尚未逐题验证。
- 提交评测结果时须在 `metadata.yaml` 中填写 `harbor_version`。
