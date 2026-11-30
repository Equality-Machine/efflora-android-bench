# 镜像状态

## 背景

任务包来自 Efflora 评测平台。平台会构建并缓存每个任务版本的镜像。修题时产生的后续版本，常常直接 `FROM` 前一个版本（或某次试跑）构建好的镜像：冻结的源码、离线 Gradle 缓存、校准过的模拟器镜像都在里面，评分环境和验收时完全一样，也不用重新下载依赖。这些镜像存在 Efflora 自己的阿里云容器镜像服务（ACR）里（`efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:…`，`-vpc` 是阿里云内网访问地址），**平台外拉不到**。

## 展开成自包含构建

为了让任务在任何 x86_64 Docker 宿主机上都能构建，本仓库把这些 `FROM 私有镜像` 的链路展开了：

- 用平台的构建日志和 11-03 评分升级时冻结保存的试跑包，找到每个私有镜像是由哪份 Dockerfile 和哪个构建上下文构建出来的，一层层追到 `ubuntu:22.04@sha256:08ea48a0…`。Signal 的几层另有来源，见[下文](#signal-的镜像链与指纹)。
- 每一层原样保留，成为同一个多阶段 Dockerfile 里的一个阶段 `c_<digest 前 8 位>`；它的构建上下文放在 `environment/_chain/<digest8>/` 或 `tests/_chain/<digest8>/`，COPY 路径加上这个前缀。Dockerfile 里每个阶段前都有一行注释写明它对应平台上的哪个镜像。
- 任务自己的那份 Dockerfile 放在最后，除了 `FROM` 改成引用前面的阶段，其余不变；评分镜像在 `COPY . /tests` 之后删掉 `/tests/_chain`。
- `instruction.md`、`tests/` 下的判分文件、参考解与平台版本逐字节相同（Signal 的两个指纹常量除外，见下文）。

依赖会在构建时重新下载（apt 包、Android SDK 组件、Gradle 依赖），可能和当初冻结时略有不同，所以展开后的版本都在平台上重新跑了验收（参考解必须得 1.0）。6 个任务都已通过（5 个在 2026-11-24，Signal 在 2026-11-25）；构建中途遇到的几次失败都是平台构建机下载依赖时断网（`dl.google.com`、腾讯云 Maven/Gradle 镜像、阿里云 pip 镜像），原样重试后成功，Dockerfile 没有改动。

| 任务 | 题目镜像（environment） | 评分镜像（tests） | 平台验收（版本） |
| --- | --- | --- | --- |
| `feature-ankidroid-hierarchical-tags-dialog` | ubuntu → ankidroid-l1 v6 的环境 → 试跑 7a6dd1f3（模拟器依赖库与 API21/29 AVD）→ 本题 | 题目镜像整条链 → 本题 | v9 通过（参考解 1.0） |
| `feature-cgeo-coordinate-formulas-on-variable-list` | 本来就是公开的 | 题目镜像 → 试跑 42a2b9cd（r3）→ 87791028（facility-r3）→ 4980a57e（facility-r4）→ 本题 | v7 通过（参考解 1.0） |
| `feature-collect-form-update-mode` | ubuntu → collect v1 的环境 → 本题 | 两支汇合：题目镜像链 → 试跑 f1ac123e（视觉 SDK 与 AVD）；collect v1 环境 → collect-l1 v3 的评分镜像 → 本题 | v6 通过（参考解 1.0） |
| `feature-owncloud-app-lock-delay` | ubuntu → owncloud-change-passcode v7 的环境 → 本题 | 题目镜像链 → 试跑 b0383ff8（r3）→ 本题 | v5 通过（参考解 1.0） |
| `migration-ha-jackson-to-kotlinx` | 公开（ubuntu 换成 Docker Hub 版，见下） | 题目镜像 → 本题 | v5 通过（参考解 1.0） |
| `migration-signal-conversation-paging3` | ubuntu → signal-custom-chat-color v1 等题共用的 Signal 环境（65c6f705）→ 分两支：试跑 8b394c29（JDK 21、SDK 37、Signal 源码 e9b569ed）和试跑 f3af6c36（模拟器、API 34 系统镜像、AVD）→ 试跑 8bcf85ad 合成（5dd416f4）→ 本题 | 同题目镜像 | v2 通过（参考解 1.0） |

其余 9 个任务的 Dockerfile 本来就只依赖公开镜像，没有改动。

### 平台 ubuntu 副本

`migration-ha-jackson-to-kotlinx` 原来的基础镜像是平台 ACR 里的 ubuntu 副本（`…/mirror/ubuntu-22.04@sha256:5c90c4d5…`），已换成 Docker Hub 上的 `ubuntu:22.04@sha256:08ea48a0…`，与其余任务相同。两者都是 Ubuntu 22.04，只是 digest 不同。

### Signal 的镜像链与指纹

**来源。** `migration-signal-conversation-paging3` 的底层镜像 5dd416f4 不在平台的版本记录里：它是出题时连续几次试跑构建出来的，这些试跑早已过期，本地出题目录也已删除。各层的 Dockerfile 和脚本是从出题时的 Codex 会话记录（其中的 `apply_patch` 和 `cat` 输出）里逐个还原的，并做了三项核对：

- 合成层的 6 个文件，与会话里当时记下的 SHA-256 一致；
- JDK/源码层的脚本，与原镜像里 `/opt/signal-authoring` 下的副本一致（用一次试跑把原镜像里的文件导出来比对）；
- 最底层与平台导出的 signal-custom-chat-color v1 环境一致。

**指纹。** 这道题判分时，先清点镜像里 `/opt/bench`、`/opt/signal-authoring`、`/opt/android-sdk`、`/opt/signal-jdk21`、`/usr/lib/python3.10` 等目录下每个文件的权限、大小和 SHA-256，整份清单的哈希必须等于 `tests/reconstruct_trust_and_run_guard.py` 里的 `EXPECTED_SHA256`，文件数必须等于 `EXPECTED_COUNT`，否则判 0 分。镜像只要重新构建，这两个值就会变：

- 依赖重新下载：模拟器从 37.2.12 升到 37.3.10，platform-tools 从 37.0.1 升到 37.0.3，git 也升了小版本（API 34 系统镜像、build-tools、platforms 没变）；
- 构建时预热生成的 Gradle 缓存、守护进程日志和临时文件（约 2.6 万个）每次构建都不一样。

所以展开后只改了这两个常量：原值 250160 个文件、`645c78dd…`，展开后（v2）是 251947 个、`af66fe98…`。后来删掉镜像里的 canary 注释（见[后续修改](#后续修改)），镜像又重新构建，v3 是 251947 个、`169aecce…`。11-29 作答镜像加上清理 git 历史的封口步骤（见后续修改），现值（v8）是 238121 个、`a3d6d39f…`。前两次的新值是平台试跑（d06883da、ad7c5677）在新镜像上用判分脚本同样的方法算出来的，同一次试跑里原样的判分全部通过，参考解得 1.0；现值由试跑 009d7806 同样算出，v8 验收参考解 1.0。`shared_environment_guard.py`、`frozen-image-trust-header.json`、`frozen-avd-seed.json` 里的镜像标签 `sha256:f39f9e2d…` 只在这几个文件之间互相比对，不和实际镜像比，保留原值。

**自己构建时。** 仓库里的常量对应平台构建的那份镜像（v3，`sha256:8402d2d8…`）。在自己的机器上构建后，要用实际评分的那份镜像重算一次：

```bash
# 第一次运行时 Harbor 构建镜像（平台上用了约 1.5 小时），指纹对不上，判 0 分
harbor run -p tasks/migration-signal-conversation-paging3 -a oracle
# Harbor 给镜像打的标签是 hb__ 加 environment/ 目录的内容哈希，刚构建的那个排在最前
docker images 'hb__*' --format '{{.CreatedAt}}  {{.Repository}}' | sort -r | head -3
python3 scripts/signal_fingerprint.py <上面的镜像名>   # 把新指纹写进 reconstruct_trust_and_run_guard.py
# 再跑一次：environment/ 没变，构建命中层缓存，镜像内容不变
harbor run -p tasks/migration-signal-conversation-paging3 -a oracle
```

改的只是 `tests/` 里的文件，不影响镜像。如果清掉了 Docker 的构建缓存，镜像会重新构建，要再算一次。

对外公开前，用 `python3 scripts/validate_tasks.py --strict` 检查：引用私有镜像的任务会报错。

## 后续修改

展开之后又改过下面几处，每处都在平台上出了新版本并重新验收（参考解必须得 1.0）：

- **删掉 Agent 看得到的 canary。** 题面开头的 canary 注释，以及会拷进题目镜像的脚本里的 canary 注释行（ankidroid、antennapod、cgeo 的 `prepare_source.py`，retromusic 的构建与预热脚本，Signal 的 `native-graphics-probe.kt`）。脚本行为不变，但这几道题的题目镜像因此重新构建。规则见 [task-format.md](task-format.md#canary-标记)。
- **LLM 检查的 JSON 兜底。** 除 Signal 外（它当时不调 Gemini，改成完整计分时同样加了兜底，见下文），其余 14 道题的 `tests/verifier/scoring/check_cheating.py`、`check_code_quality.py` 调 Gemini 时按 schema 要 JSON。平台的 Gemini 网关有时丢掉这项设置，模型改回散文，`response.parsed` 为空：有的题因此撤掉整次分数（验收报 `RewardFileNotFoundError`），有的题直接当作通过。现在照搬 `tests/visual_judge.py` 的做法：提示词末尾写明只回一个 JSON 对象和它的字段，`parsed` 为空时从回复文本里取出 JSON，再按原 schema 校验。评分规则不变。
- **`feature-owncloud-change-passcode` 不让 Gradle 清掉离线依赖。** Gradle 默认在构建结束时删掉 30 天没用过的缓存条目，而镜像里缓存的时间停在构建当天。镜像满 30 天后，判分时的第一次构建会删掉只有之后的离线测试构建才用到的依赖，参考解从 1.0 掉到 0.15。`tests/test.sh` 在恢复 Gradle 快照后删掉访问时间日志 `caches/journal-1`（所有条目都算刚用过），并把各缓存的 `gc.properties` 改成当前时间（Gradle 认为今天已经清理过）。`org.gradle.cache.cleanup=false` 在这道题用的 Gradle 7.3 下挡不住这次清理。
- **`migration-retromusic-details-compose` 写明 `environment_mode = "shared"`。** 它的 `test.sh` 在作答容器里原地判分。平台的默认值后来改成了 `separate`，独立的评分容器拿不到 Agent 的代码，参考解得 0。
- **`feature-duckduckgo-duckai-native-input-tools-per-chat-settings` 的测试夹具改成与真实 App 一致。** 隐藏测试用的 DI 夹具同步返回输入框插件，并把 options 排在最前。App 生成的插件点按类名排序（attachment、model picker、options、reasoning、start chat），并在 IO 线程上读取，所以插件视图要等输入框挂上窗口之后才创建。夹具与此不符，把能在真实 App 里正常工作的写法判成失败。现在的夹具：
  - 插件顺序和读取时机都与 App 相同；
  - 主线程上漏出的未捕获异常算该测试失败，因为在设备上这种异常会让 App 崩溃；
  - 清掉 kotlinx-coroutines-test 暂存的这类异常，不再记到同一 JVM 里后面的起点测试头上。

  另外新增 `ExistingChatTest.each_tab_input_uses_the_chat_of_its_own_tab`：两个标签页各打开一个已有对话，切回第一个标签页后提交，带上的必须是第一个对话的模型和推理强度（题面第 7、8 条）。改的是 `tests/test.patch` 和 `tests/spec.toml`。
- **`migration-signal-conversation-paging3` 去掉要求沿用旧查询方式的原有单测，补测滚动中的刷新。**
  - `UnarchivedConversationListDataSourceTest` 里有 7 条用 MockK 核对 `ThreadTable` 的查询参数，等于要求沿用起点的分页查询方式。题面没有这个要求，起点那套查询在页边界上还会多取或重复。这 7 条移出 `pass_to_pass`，`tests/direction.json` 里的原有单测随之从 13 条减到 6 条。
  - 新增模拟器测试 `actualDefaultRecyclerViewRefreshWhileScrolledKeepsEveryConversation`：列表里有 96 个会话，滚到底部后插入一条新消息，再从头到尾走一遍列表，每个会话都要出现且不重复。
  - 原有 RecyclerView 测试的打字检查会在刷新把视口移走后等不到那一行，现在改为重新找到那一行再点。
  - `tests/trusted-test-files.json` 的哈希和 `tests/instrumentation_results.py` 的用例表随之更新。
- **`migration-signal-conversation-paging3` 改成与其他题一致的完整计分。** 这道题原先是“不带 Gemini”的实验计分：权重 0.67 / 0.17 / 0.17、视觉 0，作弊和代码质量两项 LLM 检查跳过不跑。现在：
  - 权重改为“不重写界面的迁移”的 0.6 / 0.2 / 0.1 / 0.1，functional 仍按原来的模拟器测试计；
  - 打开 `check_cheating`、`check_code_quality`，两个文件带上和其他题相同的 JSON 兜底，`tests/verifier-sha256.json` 随之更新；
  - 新增视觉维度，共 5 屏（default-top、default-bottom、default-typing、archive-top、archive-bottom）。参考图 `tests/visual/ref` 是起点代码在判分镜像里截的，因为迁移不该改变界面；返回列表后的几屏不选，因为题面不保证滚动位置。`tests/visual/rubric.json` 不要求头像配色、滚动条、状态栏一致。
  - 截图来自隐藏模拟器测试在 App 私有目录里截的那一批，由 `tests/validate.py` 导出给 `tests/visual.sh`；判分模型 `gemini-3.8-flash`。
  - `tests/post_guard.py` 遇到视觉评审不可用时撤回奖励，不再记 0 分。
  - `tests/evaluation-scope.json` 和 `task.toml` 的 `evaluation_scope` 从 `non_gemini` 改为 `full`。

  镜像和指纹常量不变：需要的 google-genai、pydantic、Pillow 镜像里本来就有。平台题名仍带 `nongemini`，因为改名就成了另一道题。
- **`feature-duckduckgo-duckai-native-input-tools-per-chat-settings` 换成 L2 题面。** 10-31 出题时 L1、L2 卡在裂变的代码名检查上，当时只出了 L0。现在用当时改写出的 L2 稿：只给规则和边界，去掉实现提示、测试入口清单和组合场景。测试和静态检查必须靠名字对上的留在题面里：新成员 `DuckAiChatStore.getChatById`、`DuckAiChat.reasoningMode`、`NativeInputState.chatId`、`NativeInputWidget.bindChatIdSource`（静态检查要求 App 模块调用 `bindChatIdSource`），以及协议名 `supportedTools`、`toolChoice`、`"WebSearch"`、`"GenerateImage"`、`reasoningMode`。environment、tests、solution 不变，只有 `tests/spec.toml` 的 `id` 加了 `-l2`。平台上是另一道题 `duckduckgo-duckai-native-input-tools-per-chat-settings-l2`。

- **判分统一成出题管线的最新写法（合同 1.12）。** 15 道题原来有四种写法：
  - 按规则计分（ankidroid、cgeo、collect、owncloud-app-lock、ha、tempus）；
  - 按测试名计分（ddg、antennapod、owncloud-change-passcode、wikipedia、pennywise、primal、retromusic）；
  - medtimer 已经用的新标准；
  - Signal 的自定义写法。

  现在都和 medtimer 一样，计分细则见[评分说明](scoring.md)：
  - 计分、判分前后、视觉三组套件文件逐字节相同。计分表按参考解是否改界面取两套权重。
  - 功能按题面规则计：`tests/rules.json` 里，隐藏的保持行为测试归入对应规则。工程原有测试逐条 ×0.95，约束逐条 ×0.5。闸门让初始状态恰好得 0。
  - 依赖、工具链、Manifest 三项检查的基线，在各题自己的评分镜像里对起点和"起点 + 参考解"录下。迁移题的旧框架残留按 `tests/legacy-index.json` 判。
  - 去掉 `final_guard`、`snapshot_source`、`standard_checks` 等旧守卫，以及各题自己写的作弊、工具链、闸门检查。
  - 评测器每条测试只跑一轮，评分阶段断网。Gemini 统一用 `gemini-3.8-flash`，作弊和代码质量两个文件与 medtimer 相同：调用失败不撤回奖励。
  - ddg、antennapod、owncloud-change-passcode、wikipedia 原来没有视觉维度，新加了截图用例。antennapod 和 passcode 的 Robolectric 版本太旧，画不出像素，截的是界面树示意图。
  - 题面 `## Constraints` 补上这些检查对应的固定句子。ddg、wikipedia、owncloud-change-passcode 另加一句：哪些页面外观保持不变。collect、owncloud-change-passcode、signal 的约束段改用 `## Constraints` 这个标题。
  - 从 `pass_to_pass` 移出的测试：collect 的 4 条原有测试（要连真实 HTTPS），ha 的 8 条 JUnit 5 参数化测试（报告里的名字和评测器对不上）。

  隐藏测试本身没有改。旧版本上的模型作答已在新版本上重判（`trials regrade`）；ddg 原来的作答在 L0 题上，为此 L0 题也传了同样判分的 v7。

- **作答镜像只留起点一个提交，作答阶段断网，评分时 Gradle 缓存不会过期（2026-11-29）。**
  - 14 道题的 `environment/Dockerfile` 末尾加上管线的封口步骤：清掉 `/workspace/testbed/.git` 和 `/opt/bench/baseline.git` 的 reflog 和悬空对象，删掉预热留下的 Gradle 守护进程日志。medtimer 原来就有这一步。ddg 在封口前先删掉早先步骤留下的 `gc.pid`，否则 gc 拒绝运行。
  - 作答阶段的网络统一成 `network_mode = "no-network"`。原来 ha、retromusic、signal 作答时可以联网，平台只屏蔽代码托管站；owncloud-change-passcode 写的是空白名单。
  - `tests/test.sh` 在官方评测器之前，把 Gradle 缓存条目都记作刚用过、各缓存记作今天清理过，做法和 owncloud-change-passcode 11-25 的相同。原因：Gradle 默认在构建结束时删掉 30 天没用过的条目，而镜像里缓存的时间停在构建当天。11-29 antennapod 的参考解因此得 0：评分时的第一次构建删掉了只有离线测试构建才用到的依赖。
  - Signal 的作答镜像因此重新构建，指纹常量随之更新（见[上文](#signal-的镜像链与指纹)）。

- **题面不再写"不要加库"（2026-11-29）。** 统一时题面补上了管线的固定句子，其中库版本那句结尾是"adding new libraries is fine"，照实描述依赖检查：只比对起点已有库的版本，新加的库不扣分。ankidroid、antennapod、cgeo、collect、ddg、owncloud-app-lock、pennywise、primal、wikipedia、tempus 这 10 道原作者写的"不要加库"和它矛盾，ha 写的"只能加这两个库"也是；这几处的这几个词删掉了，"离线构建、只用缓存里的依赖"等原句保留。只改了题面，测试、判分和镜像都没动。

- **新加 6 道题（2026-11-30）。** 出题管线 11-26～11-30 新出的题族，各收 L2 层：`migration-catroid-object-list-backpack-compose`、`migration-cryptomator-vault-list-compose`、`migration-ooni-probe-navigation3-app-owned-backstacks`、`migration-session-hilt-to-koin`、`feature-davx5-pause-account-sync`、`feature-duckduckgo-per-site-app-link-choice`。它们本来就按最新管线出：从公开 ubuntu 构建，判分套件是合同 1.12 的，作答镜像有封口步骤，作答和判分都断网。收进来时只补了两处，和前 15 道一样：删掉会拷进题目镜像的脚本里的 canary 注释行（判分镜像构建用的同名副本一起删），`tests/test.sh` 在官方评测器之前加上防 Gradle 缓存过期的那段。题面、隐藏测试、参考解和计分没动。L2 题面换了视觉要求的说法，`tests/visual/rubric.json` 里摘的还是 L0 的原句（三层测试相同），意思一致。ddg 那道在平台构建机上三次构建失败，都是下载依赖出错（dl.google.com 的 NDK、阿里云 Maven 镜像返回了别家的证书），原样重建后通过；第一次验收参考解得 0，同一镜像上试跑参考解 1.0，重新验收 1.0。

改完后各题在平台上的当前版本（medtimer 在 11-26 验收，新加的 6 道在 2026-11-30 验收，其余在 2026-11-29 验收，参考解都是 1.0；平台题名是上传时的名字，与本仓库 `task.toml` 里的 `name` 不同）：

| 任务 | 平台题名 | 版本 |
| --- | --- | --- |
| `feature-ankidroid-hierarchical-tags-dialog` | `ankidroid-hierarchical-tags-dialog-l1` | v17 |
| `feature-antennapod-podlove-chapter-images` | `antennapod-podlove-chapter-images-l1` | v11 |
| `feature-cgeo-coordinate-formulas-on-variable-list` | `cgeo-coordinate-formulas-on-variable-list-l1` | v15 |
| `feature-collect-form-update-mode` | `collect-form-update-mode-l1` | v15 |
| `feature-davx5-pause-account-sync` | `davx5-pause-account-sync-l2` | v4 |
| `feature-duckduckgo-duckai-native-input-tools-per-chat-settings` | `duckduckgo-duckai-native-input-tools-per-chat-settings-l2` | v6 |
| `feature-duckduckgo-per-site-app-link-choice` | `duckduckgo-per-site-app-link-choice-l2` | v2 |
| `feature-medtimer-dose-plan-taper-titration` | `medtimer-dose-plan-taper-titration-l2` | v6 |
| `feature-owncloud-app-lock-delay` | `owncloud-app-lock-delay-l2` | v11 |
| `feature-owncloud-change-passcode` | `owncloud-change-passcode` | v15 |
| `feature-pennywise-goal-link-from-transactions` | `pennywise-goal-link-from-transactions-l2` | v8 |
| `feature-primal-nip46-trust-permissions-approval` | `primal-nip46-trust-permissions-approval-l2` | v8 |
| `feature-wikipedia-foryou-discover-games` | `wikipedia-foryou-discover-games-l2` | v8 |
| `migration-catroid-object-list-backpack-compose` | `catroid-object-list-backpack-compose-l2` | v4 |
| `migration-cryptomator-vault-list-compose` | `cryptomator-vault-list-compose-l2` | v3 |
| `migration-ha-jackson-to-kotlinx` | `ha-jackson-to-kotlinx` | v12 |
| `migration-ooni-probe-navigation3-app-owned-backstacks` | `ooni-probe-navigation3-app-owned-backstacks-l2` | v3 |
| `migration-retromusic-details-compose` | `retromusic-details-compose` | v11 |
| `migration-session-hilt-to-koin` | `session-hilt-to-koin-l2` | v3 |
| `migration-signal-conversation-paging3` | `signal-conversation-paging3-nongemini-v1` | v8 |
| `migration-tempus-queue-panel-compose` | `tempus-queue-panel-compose-l2` | v17 |
