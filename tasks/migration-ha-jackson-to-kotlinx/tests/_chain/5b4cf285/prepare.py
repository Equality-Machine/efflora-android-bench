#!/usr/bin/env python3
"""Prepare the Home Assistant Android start state.

1. Removes CI and bot configuration (the upstream CI copies a mock google-services.json into the modules first; that
   copy is made here so the Google Services plugin can process the debug builds).
2. Removes two comments that only link to an upstream issue tracker entry.
3. Declares, without using them, the libraries the task may add (grading builds offline: they are warmed into the
   image): kotlinx.serialization 1.8.1 with the Kotlin serialization compiler plugin, and Retrofit's kotlinx
   serialization converter 2.11.0.
No application code is touched."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])

mock = (root / '.github/mock-google-services.json').read_text()
for module in ['app', 'wear', 'automotive']:
    (root / module / 'google-services.json').write_text(mock)

for name in ['AGENTS.md', 'AGENT.md', 'CLAUDE.md', 'GEMINI.md', '.claude', '.gemini', '.agents', '.cursor',
             '.cursorrules', '.mcp.json', '.github', 'renovate.json5']:
    p = root / name
    if p.is_dir():
        shutil.rmtree(p)
    elif p.exists():
        p.unlink()


def edit(rel, old, new):
    p = root / rel
    text = p.read_text()
    if text.count(old) != 1:
        raise SystemExit(f'{rel}: anchor not found exactly once: {old!r}')
    p.write_text(text.replace(old, new))


catalog = 'gradle/libs.versions.toml'
# 2. links to the upstream issue tracker
edit(catalog, 'jackson-module-kotlin = "2.13.5" # WARNING: https://github.com/home-assistant/android/issues/3518\n',
     'jackson-module-kotlin = "2.13.5"\n')
edit('common/src/androidTest/kotlin/io/homeassistant/companion/android/JacksonDummyTest.kt',
     ' * https://github.com/home-assistant/android/issues/3518\n', '')

# 3. declared, not yet used
edit(catalog, 'kotlinx-coroutines = "1.10.2"\n', '''kotlinx-coroutines = "1.10.2"
# Available offline for this project (declared, not yet used).
kotlinx-serialization = "1.8.1"
retrofit-kotlinx-serialization = "2.11.0" # needs Retrofit 2.11.0
''')
edit(catalog, 'kotlinx-coroutines-test = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-test", version.ref = "kotlinx-coroutines" }\n',
     '''kotlinx-coroutines-test = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-test", version.ref = "kotlinx-coroutines" }
kotlinx-serialization-json = { module = "org.jetbrains.kotlinx:kotlinx-serialization-json", version.ref = "kotlinx-serialization" }
''')
edit(catalog, 'retrofit-converter-jackson = { module = "com.squareup.retrofit2:converter-jackson", version.ref = "retrofit"  }\n',
     '''retrofit-converter-jackson = { module = "com.squareup.retrofit2:converter-jackson", version.ref = "retrofit"  }
retrofit-converter-kotlinx-serialization = { module = "com.squareup.retrofit2:converter-kotlinx-serialization", version.ref = "retrofit-kotlinx-serialization" }
''')
edit(catalog, 'kotlin-parcelize = { id = "org.jetbrains.kotlin.plugin.parcelize", version.ref = "kotlin" }\n',
     '''kotlin-parcelize = { id = "org.jetbrains.kotlin.plugin.parcelize", version.ref = "kotlin" }
kotlin-serialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }
''')
print('prepared', root)
