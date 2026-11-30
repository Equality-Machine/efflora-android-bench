<div align="center">

# Efflora Android Bench

**An open-source benchmark for coding agents on real-world Android app development**

[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Task Format](https://img.shields.io/badge/task%20format-Harbor-6f42c1.svg)](https://docs.harborframework.com/tasks/overview)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Dataset-FFD21E?logo=huggingface&logoColor=FFD21E)](https://huggingface.co/datasets/efflora/android-bench-runs)
[![ModelScope](https://img.shields.io/badge/ModelScope-Dataset-624AFF)](https://modelscope.cn/datasets/efflora/android-bench-runs)

English | [简体中文](README.md)

**📦 Run trajectories and artifacts: [Hugging Face dataset](https://huggingface.co/datasets/efflora/android-bench-runs) · [ModelScope dataset](https://modelscope.cn/datasets/efflora/android-bench-runs)**

</div>

---

## Overview

**Efflora Android Bench** is an open-source benchmark, started by Efflora, that measures how well AI coding agents carry out end-to-end development tasks in real, large **Android** open-source projects.

> Given a real Android project (tens to hundreds of thousands of lines) and a product requirement, can the agent find what has to change, get every affected path right, and leave the existing features intact, the way a competent Android engineer would?

Every task comes from a real open-source Android project pinned to a specific commit. Many mirror a change that later really happened upstream (a new feature or a migration). Statements describe the product requirement and the behaviour that must be preserved; L1 and L2 statements do not point at code locations or implementations. Grading builds the project and runs hidden tests (JVM unit tests, Robolectric, emulator walkthroughs) plus screenshot comparison. An LLM is used only to judge screenshots, never as the main signal.

All tasks use the [Harbor Framework](https://docs.harborframework.com) task format.

## Categories

<img src="assets/task-distribution.en.svg" alt="Tasks per category" width="720">

Each task is a Harbor task: the agent gets an Android project (`/workspace/testbed`) and a statement (`instruction.md`) in a container; afterwards hidden tests build the project, run the tests and compute the reward in a separate verifier container.

| Category | Statement | Scoring |
| --- | --- | --- |
| **Feature** | A product requirement: add a feature to an existing app, consistent with its settings, data and lifecycle rules | Weighted by rule (0–1); 1.0 counts as resolved |
| **Migration** | Swap a framework or restructure (XML → Compose, Jackson → kotlinx.serialization, paging to Paging 3, …) with external behaviour, stored data and screens unchanged | Same; a migration that never started scores 0, a leftover legacy framework ×0.5 |

Statements come in three levels of detail (`metadata.statement_layer`): **L0** includes implementation hints, **L1** drops implementation and location hints but keeps a few key scenarios, **L2** states only the rules and boundaries. The hidden tests are identical across levels. Each task family contributes one level. See [categories](docs/categories.md) and [scoring](docs/scoring.md) (Chinese).

The full list is in the [task index](tasks/index.jsonl).

## Tasks

| Task | Statement title | Emulator | Upstream license | Images |
| --- | --- | --- | --- | --- |
| [`feature-ankidroid-hierarchical-tags-dialog`](tasks/feature-ankidroid-hierarchical-tags-dialog) | Tags dialog: show "::" hierarchical tags as a collapsible tree | yes | GPL-3.0 | public |
| [`feature-antennapod-podlove-chapter-images`](tasks/feature-antennapod-podlove-chapter-images) | Show Podlove chapter images in the chapter list and on the player cover page | - | GPL-3.0 | public |
| [`feature-cgeo-coordinate-formulas-on-variable-list`](tasks/feature-cgeo-coordinate-formulas-on-variable-list) | Evaluate waypoint coordinate formulas directly on the cache's variable list | yes | Apache-2.0 | public |
| [`feature-collect-form-update-mode`](tasks/feature-collect-form-update-mode) | Unified blank form updates | yes | Apache-2.0 | public |
| [`feature-davx5-pause-account-sync`](tasks/feature-davx5-pause-account-sync) | Pause and resume synchronization per account | yes | GPL-3.0 | public |
| [`feature-duckduckgo-duckai-native-input-tools-per-chat-settings`](tasks/feature-duckduckgo-duckai-native-input-tools-per-chat-settings) | Duck.ai native input: tool options per model; existing chats keep their own model and reasoning mode | - | Apache-2.0 | public |
| [`feature-duckduckgo-per-site-app-link-choice`](tasks/feature-duckduckgo-per-site-app-link-choice) | Remember the "open links in apps" choice for each site | yes | Apache-2.0 | public |
| [`feature-medtimer-dose-plan-taper-titration`](tasks/feature-medtimer-dose-plan-taper-titration) | Dose plans: taper and titration ladders on a reminder | yes | MIT | public |
| [`feature-owncloud-app-lock-delay`](tasks/feature-owncloud-app-lock-delay) | Let users choose how soon the app locks again ("Lock application" delay) | yes | GPL-2.0 | public |
| [`feature-owncloud-change-passcode`](tasks/feature-owncloud-change-passcode) | Change the app passcode without turning protection off | - | GPL-2.0 | public |
| [`feature-pennywise-goal-link-from-transactions`](tasks/feature-pennywise-goal-link-from-transactions) | Put transactions toward savings goals, and keep those links right when transactions change | yes | AGPL-3.0 | public |
| [`feature-primal-nip46-trust-permissions-approval`](tasks/feature-primal-nip46-trust-permissions-approval) | Remote signer: honour the trust level, gate requests by per-app permissions, approve waiting requests | yes | MIT | public |
| [`feature-wikipedia-foryou-discover-games`](tasks/feature-wikipedia-foryou-discover-games) | Home → For You: add a Discover module and a Games module | - | Apache-2.0 | public |
| [`migration-catroid-object-list-backpack-compose`](tasks/migration-catroid-object-list-backpack-compose) | Move the object list, the backpack and the Actors and Objects page to Jetpack Compose | yes | AGPL-3.0 | public |
| [`migration-cryptomator-vault-list-compose`](tasks/migration-cryptomator-vault-list-compose) | Move the vault list screen from XML views to Jetpack Compose | yes | GPL-3.0 | public |
| [`migration-ha-jackson-to-kotlinx`](tasks/migration-ha-jackson-to-kotlinx) | Move the Home Assistant apps from Jackson to kotlinx.serialization | yes | Apache-2.0 | public |
| [`migration-ooni-probe-navigation3-app-owned-backstacks`](tasks/migration-ooni-probe-navigation3-app-owned-backstacks) | Move OONI Probe's navigation from Navigation 2 to Navigation 3, with back stacks the app owns | yes | GPL-3.0 | public |
| [`migration-retromusic-details-compose`](tasks/migration-retromusic-details-compose) | Move the album and artist screens to Jetpack Compose | - | GPL-3.0 | public |
| [`migration-session-hilt-to-koin`](tasks/migration-session-hilt-to-koin) | Move the Session Android app from Hilt to Koin | yes | GPL-3.0 | public |
| [`migration-signal-conversation-paging3`](tasks/migration-signal-conversation-paging3) | Migrate conversation lists to AndroidX Paging 3 and Flow | yes | AGPL-3.0 | public |
| [`migration-tempus-queue-panel-compose`](tasks/migration-tempus-queue-panel-compose) | Move the player's play queue panel to Jetpack Compose and drop the vertical pager | yes | GPL-3.0 | public |

Tasks marked "Emulator: yes" start an x86_64 Android emulator during verification; the host needs KVM (`/dev/kvm`).

## Environment

| Item | Value |
| --- | --- |
| Container platform | `linux/amd64`, Ubuntu 22.04 |
| Project location | `/workspace/testbed` (a git repo with a single baseline commit) |
| JDK / Android SDK | Per project (JDK 8–25, compileSdk 28–37), installed in the image |
| Dependencies | Pre-fetched into the Gradle cache at image build; the agent and grading phases are **offline** (`network_mode = "no-network"`) |
| Emulator | x86_64 system images, API 35 / 36 (a few tasks pin a lower API) |
| Time zone / locale | `TZ=UTC`, `LANG=C.UTF-8` |
| Resources | 8 CPUs, 16–40 GB RAM, 60–120 GB disk |
| Visual judge | Gemini (`gemini-3.8-flash`); the verifier needs `GEMINI_API_KEY` |
| Harbor | 0.23.0 (all 21 `task.toml` files pass Harbor 0.23.0's `TaskConfig` validation) |

See [environment](docs/environment.md) (Chinese).

## Quick start

### 1. Prerequisites

- Docker on an x86_64 host; per task ≥ 8 CPUs / 32 GB RAM / 120 GB disk
- KVM on the host for emulator tasks (`/dev/kvm` readable and writable)
- [Harbor CLI](https://docs.harborframework.com) **0.23.0**: `uv tool install harbor==0.23.0`
- `GEMINI_API_KEY` for the verifier (visual dimension), see [evaluation](docs/evaluation.md)
- `migration-signal-conversation-paging3` checks an image fingerprint during grading; after building the image yourself, run `scripts/signal_fingerprint.py` to recompute it, see [image status](docs/images.md#signal-的镜像链与指纹)

### 2. Check that a task is solvable (oracle)

```bash
harbor run -p tasks/feature-owncloud-app-lock-delay -a oracle
```

### 3. Evaluate an agent

```bash
# all tasks
harbor run -p tasks -a claude-code -m anthropic/claude-opus-5-5

# one category (by task id prefix)
harbor run -p tasks -i 'migration-*' -a claude-code -m anthropic/claude-opus-5-5

# one task
harbor run -p tasks/feature-owncloud-app-lock-delay -a claude-code -m anthropic/claude-opus-5-5
```

Results go to `jobs/`. Metrics and submission are described in [evaluation](docs/evaluation.md).

> Image builds clone upstream, download the SDK and dependencies and warm Gradle, with a 4-hour limit (`build_timeout_sec = 14400`); verification is capped at 3–5 hours and the agent at about 5.5 hours (`timeout_sec = 20000`).

## Principles

- **Real projects**: tasks come from real open-source Android projects; most mirror changes that really happened upstream.
- **Executable verification**: build + hidden tests decide; an LLM only judges screenshots, backed by pixel checks.
- **Reproducible**: upstream code is pinned to a commit and the baseline commit hash is checked at image build; the reference solution must score 1.0 and the untouched start must score exactly 0.
- **No leakage**: `tests/` and `solution/` are invisible to the agent; 13 tasks grade in a separate verifier container that only receives the agent's source tree (the other 2 grade in the agent container, guarded by environment checks).
- **Anti-cheating**: prebuilt binaries, test or build-script tampering and build-output edits score 0, see [scoring](docs/scoring.md).

## Contributing

New tasks, environment improvements and bug reports are welcome. Please read the [contributing guide](CONTRIBUTING.md) first.

## License

The code, statements and test scripts in this repository are licensed under the [Apache License 2.0](LICENSE).

**Third-party upstream projects** (source cloned at image build, plus the source snapshots and patches some tasks ship) keep their original licenses (GPL-2.0 / GPL-3.0 / AGPL-3.0 / Apache-2.0 / MIT); see `metadata.upstream_license` in each task's `task.toml` and the [NOTICE](NOTICE). The Android SDK and emulator system images are subject to Google's terms; they are downloaded at image build and not redistributed here.

## Citation

```bibtex
@misc{efflora-android-bench,
  title  = {Efflora Android Bench: Benchmarking Coding Agents on Real-World Android App Development},
  author = {Efflora},
  year   = {2026},
  url    = {https://github.com/Equality-Machine/efflora-android-bench}
}
```

## Acknowledgements

The design draws on [Harbor Framework](https://github.com/laude-institute/harbor), [Terminal-Bench](https://github.com/laude-institute/terminal-bench) and [SWE-bench](https://github.com/SWE-bench/SWE-bench). Each task's `tests/verifier/` reuses the official Android Bench evaluator (Copyright 2026 Google LLC, Apache-2.0). Thanks to the maintainers of every upstream Android project.
