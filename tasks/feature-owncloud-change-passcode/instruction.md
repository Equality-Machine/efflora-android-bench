# 无需关闭保护即可修改应用密码

目前，用户必须先关闭密码保护，再重新开启，才能设置不同的密码。这不方便，在要求强制应用锁的品牌配置中也不可用。

请在现有安全设置中增加“修改密码”功能，仅在密码保护启用时显示，并随设置状态即时更新。该功能也应适用于强制应用锁的品牌配置。

修改时先验证当前密码，再输入并确认新密码。确认不一致时，返回新密码输入，无需重新验证当前密码。只有确认成功后才替换密码，之后所有密码解锁入口只接受新密码。

修改过程应允许取消，包括在强制应用锁配置下。未完成的修改不得改变原密码或现有保护。

修改密码流程应遵守现有认证与应用锁定策略，新密码应符合当前适用的密码策略。保持既有安全流程的行为和兼容性。除新增的“修改密码”入口外，安全设置页、设置密码页和解锁页的外观保持现状：内容、顺序、文字、颜色和主题相同，间距和字体可以不同。除密码本身外，应保留用户已有的安全配置，不重新询问生物识别授权。兼容已有安装和应用支持的品牌安全策略。

## Constraints

入口标题为 `Change passcode`，preference key 为 `change_passcode`。沿用现有界面规范和项目依赖，保持构建配置、应用标识及版本信息不变。应用应能离线构建，并为受影响的行为补充回归测试。

- Do not add prebuilt binaries (.jar, .aar, .so, .dex, .class …).
- Do not add code or build files in other languages or frameworks (Dart/Flutter, JavaScript/TypeScript …).
- Do not change the Gradle setup to skip, filter or alter tests.
- Do not change the Gradle wrapper (gradlew, gradlew.bat, gradle/wrapper/).
- Production code must not detect whether it runs under test.
- Do not rewrite compiled classes or edit build outputs.
- The project's existing tests must keep passing.
- Keep every library the app already uses at the version it resolves to now, including libraries that come in through other libraries, unless a library this change adds needs a newer version of it; adding new libraries is fine.
- Do not change the Android Gradle Plugin, Kotlin or Gradle versions, or compileSdk, minSdk and targetSdk.
- Do not remove activities, services, receivers, providers, permissions or provider authorities from the app's merged manifest, or change whether a component is exported, beyond what this change requires.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
