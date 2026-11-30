# 评测说明

## 数据存放原则

| 位置 | 内容 |
| --- | --- |
| **GitHub**（本仓库） | 任务包（`tasks/`） |
| **HuggingFace** [`efflora/android-bench-runs`](https://huggingface.co/datasets/efflora/android-bench-runs) | 完整运行产物与轨迹，格式为 Harbor 导出的原始 job 目录 |
| **ModelScope** [`efflora/android-bench-runs`](https://modelscope.cn/datasets/efflora/android-bench-runs) | 与 HuggingFace 相同的一份数据，国内下载更快 |

运行产物（日志、轨迹、APK、补丁、截图）体积大，**不进入 GitHub 仓库**（`jobs/` 已在 `.gitignore` 中）。原始结果保持 Harbor 格式不做转换，方便用 Harbor 工具查看与重新评分。

## 运行

使用 Harbor **0.23.0**（`uv tool install harbor==0.23.0`），运行环境约定见 [`environment.md`](environment.md)。

```bash
# 一次运行全部任务；每个任务至少 3 次 trial
harbor run -p tasks -a <agent> -m <provider/model> -k 3
```

不得修改超时、资源、verifier 配置（不使用 `--timeout-multiplier`、`override_*` 等），否则提交校验不通过。

### 视觉评审的密钥

有视觉维度的任务需要在**验证容器**里拿到 `GEMINI_API_KEY`。评测平台会自动注入。用本地 Harbor 运行时，在任务的 `task.toml` 里加：

```toml
[verifier.env]
GEMINI_API_KEY = "${GEMINI_API_KEY}"
```

并在宿主机导出 `GEMINI_API_KEY`。没有密钥时视觉评审失败，奖励被撤回（记为错误，不是 0 分）。

### 模拟器

`metadata.requires_emulator = true` 的任务要求宿主机有 KVM，并把 `/dev/kvm` 交给验证容器（多数任务已在 `tests/docker-compose.yaml` 或 `environment/docker-compose.yaml` 里声明 `devices: [/dev/kvm]`）。没有 KVM 时模拟器起不来，奖励同样被撤回。

## 每次 trial 的产物

Harbor 为每次 trial 生成一个目录 `<job>/<task>__<id>/`：

| 路径 | 内容 |
| --- | --- |
| `result.json` | 奖励、各阶段耗时、token、费用、异常信息 |
| `agent/` | Agent 日志；支持 [ATIF](https://docs.harborframework.com/agents/atif) 的 Agent 会输出 `trajectory.json` |
| `artifacts/` | `task.toml` 中声明的产物（Agent 改过的源码树）+ `manifest.json` |
| `verifier/reward.txt` | 奖励（0–1） |
| `verifier/detailed_scores.json` | 每条测试和检查的结果、各维度得分 |
| `verifier/evaluator.log` | 评测器日志 |
| `verifier/test-stdout.txt` | `test.sh` 标准输出 |

## 指标

| 指标 | 定义 |
| --- | --- |
| **Resolved Rate**（主指标） | 奖励为 1.0 的 trial 占比，即 pass@1 的期望 |
| **Mean Reward** | 所有有效 trial 奖励的均值（部分得分） |
| **Error Rate** | Agent / 环境异常、奖励被撤回的 trial 占比（不计入前两项，应重跑） |
| **Per-category** | 上述指标在 feature / migration 上分别统计（按任务 id 前缀归类） |
| **Per-layer** | 上述指标在 L0 / L1 / L2 上分别统计（`metadata.statement_layer`） |

## 提交结果

### 1. 整理提交目录

```text
<agent>__<model>/
├── metadata.yaml        # 见下方示例
└── <job-dir>/ ...       # 把 jobs/ 下本次评测的 job 目录原样拷入
```

`metadata.yaml`：

```yaml
agent_url: "https://..."              # Agent 项目或文档链接
agent_display_name: "My Agent"
agent_org_display_name: "My Org"
agent_version: ""

models:                               # Agent 使用的所有模型
  - model_name: "claude-opus-5-5"
    model_provider: "anthropic"
    model_display_name: "Claude Opus 5.5"
    model_org_display_name: "Anthropic"

benchmark_version: "v0.1"             # GitHub 仓库的 release tag
benchmark_commit: ""                  # 运行时任务仓库的 commit sha
harbor_version: "0.23.0"

submitter: ""                         # 提交人 / 联系方式
notes: ""                             # 其他说明
```

### 2. 本地校验

```bash
pip install -r scripts/requirements.txt
python3 scripts/validate_submission.py <agent>__<model>

# 只评测了部分分类时，用 --category 指定（可重复）
python3 scripts/validate_submission.py <agent>__<model> --category migration
```

校验内容：`metadata.yaml` 必填字段（含 `harbor_version`）；job 配置未覆盖超时 / 资源 / verifier；每个 trial 有 `result.json`、`agent/`、`verifier/`；覆盖当前版本全部任务（指定 `--category` 时为该分类的全部任务）且每个任务 ≥ 3 次 trial。

### 3. 维护者审核

维护者审核轨迹（抽查是否存在访问测试、篡改验证等作弊行为）后收录结果。

> 初期仅收录维护者运行的结果；社区提交在审核流程稳定后开放。
