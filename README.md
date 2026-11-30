<div align="center">

# Efflora Android Bench

**面向真实 Android 应用开发的开源 Coding Agent 评测基准**

[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Task Format](https://img.shields.io/badge/task%20format-Harbor-6f42c1.svg)](https://docs.harborframework.com/tasks/overview)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Dataset-FFD21E?logo=huggingface&logoColor=FFD21E)](https://huggingface.co/datasets/efflora/android-bench-runs)
[![ModelScope](https://img.shields.io/badge/ModelScope-Dataset-624AFF)](https://modelscope.cn/datasets/efflora/android-bench-runs)

[English](README.en.md) | 简体中文

**📦 运行轨迹与产物下载：[Hugging Face 数据集](https://huggingface.co/datasets/efflora/android-bench-runs) · [ModelScope 数据集](https://modelscope.cn/datasets/efflora/android-bench-runs)**

</div>

---

## 简介

**Efflora Android Bench** 是由 Efflora 发起的开源 Android 应用开发评测基准，用于评估 AI Coding Agent 在真实、大型的 **Android** 开源工程中端到端完成开发任务的能力。

> 给 Agent 一个真实的 Android 工程（几万到几十万行代码）和一份产品需求，它能否像一名合格的 Android 工程师一样，找到要改的地方、做对所有相关路径，并且不弄坏已有的功能？

每个任务都来自一个真实的开源 Android 项目，代码固定到具体 commit。很多任务参照的是上游真实发生过的改动（新功能或迁移），题面写产品需求和必须守住的行为；L1、L2 层题面不写代码位置和实现方法。评分靠编译 + 隐藏测试（JVM 单元测试、Robolectric、模拟器上的界面走查）+ 截图比对，不以 LLM 打分作为主指标。

所有任务采用 [Harbor Framework](https://docs.harborframework.com) 任务格式。

## 任务分类

<img src="assets/task-distribution.svg" alt="各分类任务数量分布" width="720">

每个任务都是一个 Harbor 任务：Agent 在容器里拿到一个 Android 工程（`/workspace/testbed`）和一份任务说明（`instruction.md`），完成后由隐藏测试在独立的验证容器中编译工程、运行测试并打分。

| 分类 | 任务说明 | 计分 |
| --- | --- | --- |
| **Feature** 功能实现 | 产品需求：在已有工程里加一个新功能，并与已有的设置、数据、生命周期规则保持一致 | 按规则加权给分（0–1），满分 1.0 算通过 |
| **Migration** 迁移与重构 | 换框架或重构（XML → Compose、Jackson → kotlinx.serialization、分页改为 Paging 3 等），对外行为、存量数据和界面不变 | 同上；迁移没开始得 0，旧框架没退干净 ×0.5 |

题面分三个详略层（`metadata.statement_layer`）：**L0** 带实现提示，**L1** 去掉实现和定位提示、保留关键场景，**L2** 只给规则和边界、不展开组合场景。三层的隐藏测试相同。同一题族只收一层，详见[任务分类与出题规范](docs/categories.md)。计分细则见[评分说明](docs/scoring.md)。

完整任务清单见[任务索引](tasks/index.jsonl)。

## 任务列表

| 任务 | 应用 | 模拟器 | 上游许可证 | 镜像 |
| --- | --- | --- | --- | --- |
| [`feature-ankidroid-hierarchical-tags-dialog`](tasks/feature-ankidroid-hierarchical-tags-dialog) | AnkiDroid | 需要 | GPL-3.0 | 公开 |
| [`feature-antennapod-podlove-chapter-images`](tasks/feature-antennapod-podlove-chapter-images) | AntennaPod | - | GPL-3.0 | 公开 |
| [`feature-cgeo-coordinate-formulas-on-variable-list`](tasks/feature-cgeo-coordinate-formulas-on-variable-list) | c:geo | 需要 | Apache-2.0 | 公开 |
| [`feature-collect-form-update-mode`](tasks/feature-collect-form-update-mode) | ODK Collect | 需要 | Apache-2.0 | 公开 |
| [`feature-davx5-pause-account-sync`](tasks/feature-davx5-pause-account-sync) | DAVx⁵ | 需要 | GPL-3.0 | 公开 |
| [`feature-duckduckgo-duckai-native-input-tools-per-chat-settings`](tasks/feature-duckduckgo-duckai-native-input-tools-per-chat-settings) | DuckDuckGo | - | Apache-2.0 | 公开 |
| [`feature-duckduckgo-per-site-app-link-choice`](tasks/feature-duckduckgo-per-site-app-link-choice) | DuckDuckGo | 需要 | Apache-2.0 | 公开 |
| [`feature-medtimer-dose-plan-taper-titration`](tasks/feature-medtimer-dose-plan-taper-titration) | MedTimer | 需要 | MIT | 公开 |
| [`feature-owncloud-app-lock-delay`](tasks/feature-owncloud-app-lock-delay) | ownCloud | 需要 | GPL-2.0 | 公开 |
| [`feature-owncloud-change-passcode`](tasks/feature-owncloud-change-passcode) | ownCloud | - | GPL-2.0 | 公开 |
| [`feature-pennywise-goal-link-from-transactions`](tasks/feature-pennywise-goal-link-from-transactions) | PennyWise | 需要 | AGPL-3.0 | 公开 |
| [`feature-primal-nip46-trust-permissions-approval`](tasks/feature-primal-nip46-trust-permissions-approval) | Primal | 需要 | MIT | 公开 |
| [`feature-wikipedia-foryou-discover-games`](tasks/feature-wikipedia-foryou-discover-games) | Wikipedia | - | Apache-2.0 | 公开 |
| [`migration-catroid-object-list-backpack-compose`](tasks/migration-catroid-object-list-backpack-compose) | Catroid (Pocket Code) | 需要 | AGPL-3.0 | 公开 |
| [`migration-cryptomator-vault-list-compose`](tasks/migration-cryptomator-vault-list-compose) | Cryptomator | 需要 | GPL-3.0 | 公开 |
| [`migration-ha-jackson-to-kotlinx`](tasks/migration-ha-jackson-to-kotlinx) | Home Assistant | 需要 | Apache-2.0 | 公开 |
| [`migration-ooni-probe-navigation3-app-owned-backstacks`](tasks/migration-ooni-probe-navigation3-app-owned-backstacks) | OONI Probe | 需要 | GPL-3.0 | 公开 |
| [`migration-retromusic-details-compose`](tasks/migration-retromusic-details-compose) | Retro Music Player | - | GPL-3.0 | 公开 |
| [`migration-session-hilt-to-koin`](tasks/migration-session-hilt-to-koin) | Session | 需要 | GPL-3.0 | 公开 |
| [`migration-signal-conversation-paging3`](tasks/migration-signal-conversation-paging3) | Signal | 需要 | AGPL-3.0 | 公开 |
| [`migration-tempus-queue-panel-compose`](tasks/migration-tempus-queue-panel-compose) | Tempus | 需要 | GPL-3.0 | 公开 |

“模拟器”一列为“需要”的任务，验证阶段会启动 x86_64 Android 模拟器，宿主机必须有 KVM（`/dev/kvm`）。

## 环境约定

| 项 | 约定值 |
| --- | --- |
| 容器平台 | `linux/amd64`，Ubuntu 22.04 |
| 工程位置 | `/workspace/testbed`（一个只有一次基线提交的 git 仓库） |
| JDK / Android SDK | 随工程而定（JDK 8–25，compileSdk 28–37），已装进镜像 |
| 依赖 | 构建镜像时预取到 Gradle 缓存；Agent 阶段和评分阶段都**断网**（`network_mode = "no-network"`） |
| 模拟器 | x86_64 system image，API 35 / 36（个别任务按工程固定为更低 API） |
| 时区 / 语言 | `TZ=UTC`，`LANG=C.UTF-8` |
| 资源 | 8 CPU，16–40 GB 内存，60–120 GB 磁盘 |
| 视觉评审 | Gemini（`gemini-3.8-flash`），验证环境需要 `GEMINI_API_KEY` |
| Harbor | 0.23.0（21 个 `task.toml` 均通过 Harbor 0.23.0 的 `TaskConfig` 校验） |

详见[环境约定](docs/environment.md)。

## 仓库结构

```text
efflora-android-bench/
├── tasks/                       # 任务（Harbor 格式），平铺，分类由任务 id 前缀区分
│   ├── index.jsonl              # 任务索引（每行一个任务，由 scripts/build_index.py 生成）
│   └── <task-id>/               # 每个任务一个自包含目录，如 feature-owncloud-app-lock-delay
│       ├── instruction.md       # 给 Agent 的任务说明
│       ├── task.toml            # 任务配置与元数据
│       ├── environment/         # 题目镜像：Dockerfile 及构建上下文（拉取上游代码、预取依赖）
│       ├── solution/            # 参考解（solve.sh + solution.patch）
│       └── tests/               # 验证镜像与隐藏测试（test.sh、spec.toml、verifier/），Agent 不可见
├── assets/                      # README 中的任务分布图（由 scripts/build_index.py 生成）
├── scripts/
│   ├── validate_tasks.py        # 校验任务结构与元数据
│   ├── build_index.py           # 生成 tasks/index.jsonl 和任务分布图
│   ├── validate_submission.py   # 校验评测提交（Harbor job 目录）
│   └── signal_fingerprint.py    # 重算 Signal 任务评分核对的镜像指纹（自己构建镜像后运行）
├── docs/
│   ├── categories.md            # 分类定义、题面分层与出题规范
│   ├── environment.md           # 环境约定（镜像 / JDK / SDK / 模拟器 / 网络 / 资源）
│   ├── task-format.md           # Harbor 任务格式在本基准中的约定
│   ├── scoring.md               # 评分维度、权重、乘子与防作弊检查
│   ├── images.md                # 各任务镜像的来源、展开方法与平台验收结果
│   └── evaluation.md            # 评测流程、指标与结果提交
├── CITATION.cff
├── CONTRIBUTING.md
├── NOTICE
└── LICENSE
```

## 快速开始

### 1. 准备环境

- Docker，x86_64 宿主机；单个任务建议 ≥ 8 CPU / 32 GB 内存 / 120 GB 磁盘
- 含模拟器的任务需要宿主机开启 KVM（`/dev/kvm` 可读写）
- [Harbor CLI](https://docs.harborframework.com) **0.23.0**：`uv tool install harbor==0.23.0`
- 验证环境的 `GEMINI_API_KEY`（视觉维度的 Gemini 评审），见[评分说明](docs/scoring.md#视觉维度)
- `migration-signal-conversation-paging3` 的评分会核对镜像指纹，自己构建镜像后要先运行 `scripts/signal_fingerprint.py` 重算，见[镜像状态](docs/images.md#signal-的镜像链与指纹)

### 2. 校验任务可解（Oracle）

```bash
harbor run -p tasks/feature-owncloud-app-lock-delay -a oracle
```

### 3. 评测一个 Agent

```bash
# 评测全部任务
harbor run -p tasks -a claude-code -m anthropic/claude-opus-5-5

# 评测单个分类（按任务 id 前缀筛选）
harbor run -p tasks -i 'migration-*' -a claude-code -m anthropic/claude-opus-5-5

# 评测单个任务
harbor run -p tasks/feature-owncloud-app-lock-delay -a claude-code -m anthropic/claude-opus-5-5
```

结果默认写入 `jobs/` 目录。评测指标与结果提交方式见[评测说明](docs/evaluation.md)。

> 镜像构建要拉取上游代码、下载 SDK 与依赖并预热 Gradle，上限 4 小时（`build_timeout_sec = 14400`）；验证上限 3–5 小时，Agent 上限约 5.5 小时（`timeout_sec = 20000`）。

## 评测原则

- **真实工程**：任务来源于真实开源 Android 项目，多数参照上游真实发生过的改动。
- **可执行验证**：以编译通过 + 隐藏测试为准；LLM 只用于视觉维度的截图评审，且有像素比对兜底。
- **可复现**：上游代码固定到 commit，基线提交的哈希在镜像构建时校验；参考解必须得 1.0，不做修改的初始状态必须恰好得 0。
- **防泄漏**：`tests/` 与 `solution/` 在 Agent 运行时不可见；13 个任务在独立的验证容器里评分，只接收 Agent 改过的源码树（另 2 个在 Agent 容器内评分，由守卫脚本检查环境未被改动）。
- **防作弊**：预编译二进制、篡改测试与构建脚本、改写构建产物等行为直接判 0，见[评分说明](docs/scoring.md#防作弊)。

## 贡献

欢迎贡献新任务、改进评测环境或报告问题！请先阅读[贡献指南](CONTRIBUTING.md)。

## 许可证

本仓库代码、任务说明与测试脚本采用 [Apache License 2.0](LICENSE) 授权。

任务中引用的**第三方上游项目**（在镜像构建时拉取的源码，以及个别任务随包附带的源码快照与补丁）保留其原始许可证（GPL-2.0 / GPL-3.0 / AGPL-3.0 / Apache-2.0 / MIT），具体见各任务 `task.toml` 中的 `metadata.upstream_license` 字段及 [NOTICE](NOTICE)。Android SDK、模拟器系统镜像等受 Google 相应许可协议约束，在镜像构建时下载，不随本仓库分发。

## 引用

```bibtex
@misc{efflora-android-bench,
  title  = {Efflora Android Bench: Benchmarking Coding Agents on Real-World Android App Development},
  author = {Efflora},
  year   = {2026},
  url    = {https://github.com/Equality-Machine/efflora-android-bench}
}
```

## 致谢

本基准的设计参考了 [Harbor Framework](https://github.com/laude-institute/harbor)、[Terminal-Bench](https://github.com/laude-institute/terminal-bench)、[SWE-bench](https://github.com/SWE-bench/SWE-bench) 等开源项目；各任务 `tests/verifier/` 沿用 Android Bench 官方评测器（Copyright 2026 Google LLC，Apache-2.0）。感谢各上游 Android 项目的维护者。
