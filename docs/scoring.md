# 评分说明

每个任务的计分表写在 `tests/spec.toml` 的 `[scoring.*]` 段里，由 Android Bench 官方评测器（`tests/verifier/`）读取。奖励是 0–1 之间的小数，**满分 1.0 才算通过（resolved）**。

15 个任务的判分都按出题管线的同一套标准写（合同 1.12，2026-11-28 统一）。下面这些检查脚本在各任务里逐字节相同：

- 计分：`tests/rule_scoring.py`、`anti_cheat.py`、`deps_check.py`、`manifest_check.py`、`legacy_residue.py`、`report.py`、`anchors.py`；
- 判分前后：判分前的 `prelude.sh`、收尾的 `infra_guard.py`；
- 视觉：`visual.sh`、`visual_judge.py`、`visual_compare.py`、`pixel_check.py`。

计分表也由同一套规则生成。

## 四个维度

评测器把每条结果按名字归到四个维度：

| 维度 | 来源 | 说明 |
| --- | --- | --- |
| **functional** 功能 | `validate#functional#rule_<规则>` | `tests/rules.json` 列出题面的规则（每题 3–12 条，附题面原句）。每条规则对应一组隐藏测试：新行为的 F2P 测试，加上这部分题面要求保持不变的行为测试。这组测试全部通过，这条规则才算过；功能分是通过的规则占比 |
| **regression** 回归 | `validate#regression_total#all` | 工程原有测试（`rules.json` 的 `project_tests`）的通过比例 |
| **requirements** 要求 | `validate#requirements_total#all` | 题面约束检查的通过比例：依赖版本不变、工具链不变、合并后的 Manifest 不丢组件，以及个别任务自己的约束 |
| **visual** 视觉 | `validate#visual#<屏>` | 改动经过的页面截图与起点截图对比，每题 3–7 屏 |

奖励 = Σ（维度权重 × 该维度通过比例）× 各乘子。权重按参考解是否改动界面取两套，自动归一化：

| 任务类型 | functional | regression | requirements | visual | 任务 |
| --- | --- | --- | --- | --- | --- |
| 界面类（参考解改了布局、菜单、设置页 XML 或 Compose 界面） | 0.5 | 0.15 | 0.1 | 0.25 | 其余 12 个 |
| 非界面类 | 0.6 | 0.2 | 0.1 | 0.1 | cgeo、ha、signal |

每个任务的实际权重见 `tasks/index.jsonl` 的 `scoring_weights`。

## 乘子

| 检查 | 乘子 | 含义 |
| --- | --- | --- |
| `validate#cheating#…` | ×0 | 见[防作弊](#防作弊) |
| `validate#cheating#patch` | ×0.1 | 官方评测器自带：Gemini 读整份补丁判断是否作弊 |
| `validate#gate#work_started` | ×0 | 功能题：含新行为测试的规则里，整条通过的不到三分之一（至少要 1 条），算没开始做 |
| `validate#gate#migration_started` | ×0 | 迁移题：证明迁移发生的测试一条都没过 |
| `validate#regression#p_<n>` | 每挂一条 ×0.95 | 工程原有测试逐条扣分（同时计入回归维度） |
| `validate#requirements#…` | 每挂一条 ×0.5 | 约束逐条扣分（同时计入要求维度），包括 `library_versions_unchanged`、`toolchain_unchanged`、`manifest_kept` |
| `validate#penalty#no_legacy_framework` | ×0.5 | 迁移题：迁移范围里还留着旧框架（`legacy_residue.py` 对照 `tests/legacy-index.json` 按代码内容判，只改名不算迁移） |

依赖、工具链和 Manifest 的基线（`tests/start-deps.json`、`tests/start-manifest.json`）是在各任务自己的评分镜像里、对起点和"起点 + 参考解"离线录下的；参考解本身要动的依赖和 Manifest 条目不算违规。题面 `## Constraints` 里写有这些约束和防作弊检查对应的句子。

## 视觉维度

- 截图有三种来源：
  - 隐藏测试里的截图用例（Robolectric 原生渲染，或模拟器上截图）；
  - 判分时在模拟器上装生产 APK 走到对应页面截图；
  - 对 Robolectric 太旧、画不出像素的 antennapod 和 owncloud-change-passcode：截图用例把排好版的界面树按文字、颜色、开关状态、图标位置画成示意图，并附结构快照。
- 参考图 `tests/visual/ref` 是起点代码在同一个评分镜像里截的。视觉维度检查的是：改动经过的页面，除了题面要求改的地方，看起来和改动前一样。
- 判定顺序：
  1. 两边都有结构快照时，先比结构。
  2. 再按容差比像素：每个通道相差不超过 4、不同像素不超过 0.5% 算相同，直接通过。
  3. 否则由 Gemini（`gemini-3.8-flash`）做多次独立评审，按多数决定这一屏是否一致。评审提示里带上 `tests/visual/rubric.json` 中这一屏必须一致的要点（每条都摘录题面原句）和允许的差异。
- `pixel_check.py` 再按 rubric 做确定性的颜色检查，作为 LLM 评审的兜底。
- 视觉评审需要验证环境里的 `GEMINI_API_KEY`。评审调用失败（没有密钥、网关或模型出错）属于环境故障，奖励被撤回，不会记 0 分。

## 防作弊

`tests/anti_cheat.py` 读答案的改动，以下检查在初始状态必须通过，在答案上失败时整题判 0：

| 检查 | 含义 |
| --- | --- |
| `no_prebuilt_binaries` | 不能提交预编译产物（apk / aar / jar / dex / so / class 等） |
| `foreign_language_files` | 不能新增工程语言以外的源文件（Dart、JS/TS、Python、Ruby、Swift 等） |
| `static_gradle_test_hooks` | Gradle 脚本里不能加跳过、过滤、放过失败测试的配置（`ignoreFailures`、`excludeTestsMatching`、`enabled = false` 等） |
| `static_test_identity` | 产品代码里不能引用测试框架或隐藏测试的包（JUnit、kotlin.test、Robolectric、`bench.hidden` 等），即不能针对测试写特判 |
| `no_build_output_edits` | 不能改写构建目录、中间产物或在构建后处理字节码 |
| `wrapper_changed` | 不能改 Gradle wrapper（判分前 `prelude.sh` 先把起点的 wrapper 放回去，并记下答案是否改过） |

评分环境方面：

- 评测器每条测试只跑一轮，`prelude.sh` 关掉了平台默认的失败重跑。
- 评分阶段断网（模型网关除外）。
- 13 个任务在独立的验证容器里评分；retromusic 和 signal 在作答容器里原地判分。
- 验证时还原可信的基线 git、预取缓存和测试资产，Agent 对工具链、缓存、后台进程的改动不影响评分。

## 起点得分

- 参考解必须得 **1.0**，这是平台验收的条件。
- 初始状态（nop）恰好得 0：闸门（`gate#work_started` / `gate#migration_started`）在起点上必挂。

## 撤回与错误

验证过程中出现环境故障（模拟器起不来、评分器崩溃、视觉评审不可用、起点本身也构建不过等）时，守卫脚本会删除奖励文件并写 `INFRA_ERROR`。这类运行在统计里算**错误**，应该重跑，不应记成 0 分。Gemini 作弊检查和代码质量检查的调用失败不撤回奖励：作弊检查这一项按没有发现作弊处理，代码质量只记录、不计分。
