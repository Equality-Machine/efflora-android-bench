## 变更类型

- [ ] 新任务（分类：feature / migration）
- [ ] 评测环境 / 脚本
- [ ] 文档

## 新任务信息

- 任务 id：
- 上游仓库 / commit / 许可证：
- 题面层次（L0 / L1 / L2）：
- 是否需要模拟器：

## 自检

- [ ] `python3 scripts/validate_tasks.py` 通过
- [ ] 已运行 `python3 scripts/build_index.py` 更新 `tasks/index.jsonl` 和任务分布图
- [ ] 镜像只依赖公开基础镜像（`python3 scripts/validate_tasks.py --strict`）
- [ ] `harbor run -a oracle` 得分为 1.0
- [ ] `harbor run -a nop` 得分低于 1.0
- [ ] 不包含密钥、个人信息或 Android SDK 文件
