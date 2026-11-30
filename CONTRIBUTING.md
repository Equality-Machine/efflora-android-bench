# 贡献指南

感谢你对 Efflora Android Bench 的关注！

## 贡献新任务

1. 阅读 [`docs/categories.md`](docs/categories.md)、[`docs/environment.md`](docs/environment.md)、[`docs/task-format.md`](docs/task-format.md) 和 [`docs/scoring.md`](docs/scoring.md)，安装 Harbor 0.23.0（`uv tool install harbor==0.23.0`）。
2. 选一个真实、仍在维护的开源 Android 项目和一个固定的 commit；优先选上游真实发生过的改动。
3. 按 `docs/task-format.md` 写 `instruction.md`、`task.toml`、`environment/`、`solution/`、`tests/`。
4. 本地自检：

   ```bash
   python3 scripts/validate_tasks.py tasks/<task-id>
   python3 scripts/build_index.py            # 更新 tasks/index.jsonl 和 README 任务分布图，随任务一起提交
   harbor run -p tasks/<task-id> -a oracle   # 参考解必须得 1.0
   harbor run -p tasks/<task-id> -a nop      # 不做修改必须低于 1.0（新标准要求恰好 0）
   ```

5. 提交 PR，并在描述中说明任务来源、上游许可证、题面层次和验证结果。

## 任务检查清单

- [ ] 任务 id 符合 `<category>-<app>-<short-desc>`（`feature-` 或 `migration-`），与目录名、`task.name`（`efflora/<task-id>`）一致
- [ ] 上游代码固定到 commit（`metadata.start_sha`），许可证允许再分发
- [ ] 镜像只依赖公开基础镜像和公开下载源（`python3 scripts/validate_tasks.py --strict` 通过）
- [ ] 依赖在镜像构建时预取，Agent 阶段断网也能编译和跑测试
- [ ] `instruction.md` 不泄露解法，测试只覆盖说明中的行为；隐藏测试不猜 Agent 新写的类名和方法名
- [ ] oracle 得分 1.0，nop 得分低于 1.0
- [ ] 不包含任何密钥、个人信息或 Android SDK 文件

## 提交评测结果

流程见 [`docs/evaluation.md`](docs/evaluation.md#提交结果)。

## 其他贡献

Bug 报告、评测环境改进、文档完善均欢迎通过 Issue / PR 提交。

## 许可

提交贡献即表示你同意以 [Apache License 2.0](LICENSE) 授权你的贡献内容。
