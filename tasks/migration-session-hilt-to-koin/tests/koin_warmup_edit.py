#!/usr/bin/env python3
"""Temporary edits of the start's build files while the image is warmed (warmup.sh puts the start back with git):

  add-koin   the Koin BOM 4.1.1 and the three Koin libraries the statement allows, next to Hilt
  drop-hilt  the Hilt Gradle plugin, the Hilt/Dagger KSP processors and the Hilt libraries removed

Both edit /workspace/testbed in place and fail when a line they expect is not there."""
import sys
from pathlib import Path

ROOT = Path("/workspace/testbed")
APP = ROOT / "app/build.gradle.kts"
TOP = ROOT / "build.gradle.kts"
KOIN = """    implementation(platform("io.insert-koin:koin-bom:4.1.1"))
    implementation("io.insert-koin:koin-android")
    implementation("io.insert-koin:koin-androidx-compose")
    implementation("io.insert-koin:koin-androidx-workmanager")
"""
ANCHOR = '    implementation(project(":content-descriptions"))\n'
HILT_LINES = {
    APP: ["    alias(libs.plugins.hilt.android)\n", "    ksp(libs.androidx.hilt.compiler)\n",
          "    ksp(libs.dagger.hilt.compiler)\n", "    implementation(libs.androidx.hilt.navigation.compose)\n",
          "    implementation(libs.androidx.hilt.work)\n", "    implementation(libs.hilt.android)\n"],
    TOP: ["    alias(libs.plugins.hilt.android) apply false\n"],
}


def main(mode):
    if mode == "add-koin":
        text = APP.read_text()
        if ANCHOR not in text:
            sys.exit("koin_warmup_edit: anchor line missing in app/build.gradle.kts")
        APP.write_text(text.replace(ANCHOR, ANCHOR + KOIN, 1))
    elif mode == "drop-hilt":
        for path, lines in HILT_LINES.items():
            text = path.read_text()
            for line in lines:
                if line not in text:
                    sys.exit(f"koin_warmup_edit: {line.strip()} missing in {path}")
                text = text.replace(line, "", 1)
            path.write_text(text)
    else:
        sys.exit(f"koin_warmup_edit: unknown mode {mode}")


if __name__ == "__main__":
    main(sys.argv[1])
