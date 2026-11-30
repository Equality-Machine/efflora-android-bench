#!/usr/bin/env python3
"""清理任务起点泄露；保持未启用的新注册模块的编译接口。"""
from pathlib import Path
import shutil
import sys
root=Path(sys.argv[1])
paths=['.github','AGENTS.md','AGENT.md','CLAUDE.md','GEMINI.md','.claude','.gemini','.agents','.cursor','.cursorrules','.mcp.json']
for path in paths:
 p=root/path
 if p.is_dir():shutil.rmtree(p)
 elif p.exists():p.unlink()
# 默认注册仍使用 app 模块；备用流程只保留编译入口，避免泄露同页 Compose 答案。
p=root/'feature/registration/src/main/java/org/signal/registration/screens/phonenumber/PhoneNumberEntryScreen.kt'
p.write_text('''/*
 * Copyright 2024 Signal Messenger, LLC
 * SPDX-License-Identifier: AGPL-3.0-only
 */
package org.signal.registration.screens.phonenumber

import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier

@Composable
fun PhoneNumberScreen(
  state: PhoneNumberEntryState,
  onEvent: (PhoneNumberEntryScreenEvents) -> Unit,
  modifier: Modifier = Modifier
) = Unit
''')
for name in ['PhoneNumberScreenTest.kt']:
 p=root/'feature/registration/src/test/java/org/signal/registration/screens/phonenumber'/name
 if p.exists():p.unlink()
