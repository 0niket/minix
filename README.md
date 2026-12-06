# Building a MINIX operating system from first principles

We’re building a small operating system from scratch to understand how a machine boots, runs processes, and lets them communicate. Our guide is Andrew S. Tanenbaum and Albert S. Woodhull’s *Operating Systems: Design and Implementation*, third edition. We’ll follow it chapter by chapter, write our own implementation, and use MINIX 3 as a reference when comparing design decisions.

## Project status

**Current milestone on `main` — build the first boot fixture.** The OS is at the design stage. The reading starts at §1.1, *What Is an Operating System?* Each contributor tracks their own reading position locally.

| Shared handoff | Latest result |
| --- | --- |
| Verified | In a disposable Git repository the contribution hook accepted section-specific and project-wide subjects with plain titles, prose bodies and principle bullets. Invalid messages and unknown principle IDs were rejected. |
| Replay | Run `python3 tests/test_commit_message.py` from the repository root. |
| Next open task | Assemble and boot a silent fixture in QEMU. Show that the check fails when the expected serial event is missing, then emit the event and see the check pass. See the [first harness checkpoint](#first-harness-checkpoint). |

## Contributing at your own pace

Each contributor follows the book at their own pace and keeps their reading position in the ignored `tmp/learning.md` of their own checkout. Together we build one OS and the harness that verifies it. Pick up shared work from [Project status](#project-status). When a commit on `main` advances the milestone, update that section in the same commit with the book section, verified behavior, replay command where applicable, and next open task.

We practice trunk-based development. Work directly on `main`, pull the latest changes, and choose a small increment whose prerequisites are already present. For example, a contributor can add a Chapter 2 IPC example once the shared kernel supports the behavior, even while another learner is at §1.1. Verify the increment, commit it to `main`, and push promptly so others can build on it. If `main` advances first, integrate the new commits and rerun the relevant checks before pushing.

## Recording a contribution

For each new clone, enable the repository’s Git hook with `git config --local core.hooksPath .githooks`. It uses Git and Python 3. If the checkout already has custom hooks, have its existing `commit-msg` hook call `.githooks/commit-msg "$1"` and propagate a failure.

Agents use the repo-local [minix-commit skill and example](.agents/skills/minix-commit/SKILL.md) before composing a commit. The Git hook checks the message automatically at commit time, including commits made from a terminal. The contributor supplies the observations and replay command. To review the history for one section, run `git log --fixed-strings --grep='[Chapter 2] [§2.2]' --format=full`.

## Install the Principles plugin

This repository uses Principles to maintain its learning and engineering maps in `.principles/`. Install the plugin once in the agent client you use. It requires Ruby 3.4.2 or later in the 3.4 series. If Ruby is missing, the plugin’s `setup-ruby` skill can help. [Public Principles repository and installation guide](https://github.com/realfastAI/principles#install)

**Codex.** Run these commands in your terminal. Skip the first command if `realfastai` is already listed by `codex plugin marketplace list`.

```sh
codex plugin marketplace add realfastAI/principles
codex plugin add principles@realfastai
```

**Claude Code.** Enter these commands in the Claude Code prompt. Skip the first if your organization already provides the marketplace.

```text
/plugin marketplace add realfastAI/principles
/plugin install principles@realfastai
/reload-plugins
```

**Verify the installation.** Open a new agent session in this repository and ask it to run `principles --version` and `principles list-principles --lines`. The inventory should include both `learning-` and `engineering-` entries.

## Reading and implementation order

The third edition sets the sequence for our sessions. We follow the sections within each chapter in their printed order, including the summary and problems where provided.

| Chapter | Subject |
| --- | --- |
| 1 | Introduction |
| 2 | Processes |
| 3 | Input/Output |
| 4 | Memory Management |
| 5 | File Systems |
| 6 | Reading List and Bibliography |

We begin with §1.1, *What Is an Operating System?* The authors present two views of the OS: the extended machine and the resource manager. For our first discussion, pick a disk read and explain it from each viewpoint. Then follow §1.2 on OS history, §1.3 on concepts, §1.4 on system calls, §1.5 on structure, §1.6 on the rest of the book, and §1.7 and the chapter problems.

## How we learn while building

Each session starts at the current book section. We use two modes to carry one idea from explanation to evidence.

**Teacher mode.** The AI introduces one idea, asks one Socratic question, and waits for the learner’s reasoning. A hint or a direct explanation follows if needed. For §1.1 we might ask, “If a disk is replaced, what should a program that reads a file still be able to assume?” The learner controls the pace. Later sessions open with a brief question from memory about an earlier concept. We change the example and adjust the interval according to recall.

**Executioner mode.** Once the learner can explain the idea or predict its effect, the AI makes it observable. A host file read can illustrate the caller’s perspective in §1.1. Later implementation sections call for working kernel code. The AI owns the test-first implementation, build, debug loop, and verification. For a runnable story, the learner receives the observed result and a command to replay it.

We close with one changed condition to predict and keep a local checkpoint of where to resume. The [shared agent instructions](AGENTS.md) contain the teaching research, the Agile and XP practices, and the engineering handoff.

## How the design stays coherent

For example, Chapter 2 introduces IPC in §2.2 and scheduling in §2.4 before the MINIX overview and implementation in §§2.5–2.6. Once we reach the implementation, we can trace the following interaction. A calls `receive` asking for a message from B. With no matching send pending, A **blocks**. A matching send completes the receive and makes A **runnable**. The scheduler chooses when A **runs** again. Those three words have distinct meanings in the story, the implementation, and the debugger.

IPC decides which send satisfies a receive. The scheduler chooses among runnable processes. Later, a user-space file server will decide how to handle a request to open a file. The harness supplies inputs and records what happens at those boundaries. When an experiment reveals an ambiguity in a rule, we revise the example, the code, and the test together.

For the receive story, a host test exercises the kernel’s scheduling code and checks that a blocked A is ineligible to run. A guest test lets B execute and checks the value A receives when it resumes. The learner can vary the sender to C and predict whether A becomes runnable. These examples still apply if we change how the scheduler stores its runnable processes.

## The engineering harness

We’ll target a single 32-bit x86 CPU in QEMU, using freestanding C and assembly. Docker will provide the build tools and emulator on the development Mac. Build, test, and debug will share a machine configuration, disk image, and matching symbols. Cached tools and incremental builds will keep the warm loop short. Our initial target is under ten seconds for a typical edit and fast check, measured on the development machine.

| Planned command | What it should deliver |
| --- | --- |
| `make check` | Incremental build, static checks, image validation, and fast host and guest tests |
| `make run` | An interactive boot of the current image with a serial console |
| `make debug` | The same image paused in QEMU with GDB attached and source symbols loaded |
| `make test CASE=…` | One reproducible scenario with its trace and first failed expectation |
| `make test-all` | The full regression suite through the same entry point locally and in CI |

Checks accumulate with the system. Compiler and linker checks will catch warnings, unresolved symbols, and incorrect section placement. Image checks will verify the boot signature, size limits, and that the image contains the kernel we just built. Host tests will exercise logic such as queue ordering. Guest tests will exercise behavior that depends on the machine, such as preserving registers across a context switch.

Every guest test will have a host-side timeout and a disposable disk or read-only image. A failure should tell us whether the build failed, the emulator failed to start, the guest asserted, or the deadline expired before the expected event arrived. It should retain the image identity, serial trace, and replay command. Generated images, logs, debugger captures, and local reference material belong under the repository’s ignored `tmp/` directory.

Each small integrated change should run `make check` from a clean checkout in CI, followed by `make test-all` on that revision. CI should record the revision and image identity alongside the failing case. A broken shared build becomes the pair’s next task.

## First harness checkpoint

The AI partner builds this fixture alongside the reading. The fixture takes the path the learner’s kernel will take. We assemble it, link it, boot its image, and observe one known serial event. First we make the check expect the event and watch it fail when the fixture stays silent. Then we emit the event and see the check pass.

With that path working, we exercise two failures separately. A damaged boot signature should fail image validation before QEMU starts. A valid guest that loops should reach the runner’s deadline and leave a trace. Finally, we verify that GDB can stop at a named instruction in the fixture. These checks establish that the tools are ready when a book section calls for them.
