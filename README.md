![Unreal Project — From a game idea to a playable prototype](docs/cover.png)

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> &nbsp; · &nbsp;
  <a href="#meet-beacon">Example project</a> &nbsp; · &nbsp;
  <a href="#inside-the-workspace">Workspace</a> &nbsp; · &nbsp;
  <a href="SKILL.md">Skill instructions</a>
</p>

**Start an Unreal Engine 5 game. Pick it up next week with a different coding agent or just a terminal.**

Unreal Project keeps your game brief, decisions, open questions and test evidence in a local wiki beside the game. A new collaborator can check the current milestone against Git, see what has already been tested and find the next decision without reading your chat history.

## Quick start

**Windows** · **Git** · **Python 3.11+** · **Markdown** · **Unreal Engine 5 when you need it**

Clone the skill wherever you keep development tools. All examples run from PowerShell. Use an existing parent directory with room for the game, its wiki and local builds.

```powershell
python -m pip install Markdown
$skill = Join-Path $HOME "Tools\unreal-project"
git clone https://github.com/celarain/unreal-project.git $skill
$project = Join-Path $skill "scripts\project.py"
$env:PYTHONUTF8 = "1"
python -B $project --help
```

| Start with | What you get | What you need |
| --- | --- | --- |
| A concept | Two local Git repositories, a wiki, a journal card and a data folder | Python, Markdown and Git |
| Third-person Blueprints | A project using the third-person map, character and input from your own Unreal installation | An installed engine with the Third Person template and its shared content |
| C++ | Game and Editor targets, a runtime module and configuration for a native starter | Unreal Engine, compatible MSVC tools and a Windows SDK |

### Use any coding agent

If your client understands Agent Skills, put the checkout in its skills directory. Otherwise point it at [SKILL.md](SKILL.md) and open the project folder. Use the same brief either way.

```text
Use unreal-project to start a game called beacon. I run a lighthouse
with one beam and two ships approaching the rocks. Start with a
concept wiki. Suggest three ways to make the first 30 seconds interesting.
```

The project's `AGENTS.md` holds its own rules. A teammate can also read that file directly. The command-line tools work independently of the client.

<details>
<summary><strong>Optional client integrations</strong></summary>

For example, install the checkout in `$HOME\.agents\skills\unreal-project` for clients using the shared skills directory, or `$HOME\.claude\skills\unreal-project` for Claude Code. Point `$skill` at whichever checkout you use. Start a fresh session after installing a skill.

| Client | Example |
| --- | --- |
| Codex | `$unreal-project Resume Beacon and show the next decision.` |
| Claude Code | `/unreal-project Resume Beacon and show the next decision.` |
| Any file-aware client | `Read the project AGENTS.md and the unreal-project SKILL.md, then check the current milestone.` |

The optional `--claude-adapter` flag on `create` adds a `CLAUDE.md` import and a local wiki launch configuration. No client-specific project files are required by the generator or the wiki.

</details>

### Work from the terminal

Run the following from the parent folder where you want the new game. These commands create the example once. The server uses a local port recorded in the wiki configuration.

```powershell
python -B $project create beacon --root . --concept-only --brief "Guide two ships with one light."
python -B $project status .\beacon
$port = (Get-Content .\beacon-wiki\config.json -Raw | ConvertFrom-Json).port
Write-Host "Open http://127.0.0.1:$port/"
python -B .\beacon-wiki\tools\wiki_server.py
```

Press Ctrl+C to stop the server. Review and commit the game and wiki separately. The generator leaves the first commit to you.

## Continue in the new project

Open the game directory. Check `AGENTS.md`, the current card and the milestone before editing. The same handoff works across tools and chats.

```powershell
python -B $project handoff .\beacon
python -B $project status .\beacon
git -C .\beacon worktree list
```

The JSON handoff reports the workspace paths, engine association, project type, wiki URL, active cards, available disk space and verified release metadata when present. A concept can later become a Blueprint or C++ project in a card worktree. Follow [Project and Git](references/unreal-and-git.md) for the exact sequence.

## Meet Beacon

A fishing boat is closer to the rocks. A second ship is drifting faster. Which one should the lighthouse keeper guide first? Put that question on a card and test one crossing before building a whole coastline.

![Beacon wiki with a lighthouse, the First light milestone and an open steering decision](docs/journal.png)

*An actual local wiki generated with sample data. The example uses the [lighthouse artwork](docs/demo-art.png). New wikis default to English. Pass `--language es` for Spanish.*

Use **Home**, **Journal**, **Project**, **Proposals** and **Rules** to find the work. The board filters cards by department. Each card keeps its request, notes and evidence. Press `/` to search by task number or document text.

### Try these prompts in the same project

| Goal | Prompt |
| --- | --- |
| Explore | Compare a rotating beam with click-to-aim. What does each teach us in one playtest? |
| Plan | Record the choice of click-to-aim and split the first encounter into testable cards. |
| Build | Make a greybox of two boats, one light and a quick restart. |
| Review | Test the crossing and show the moment when both ships need the light. |
| Resume | Check Git and the board. What changed, what is blocked and what can I play today? |

## One manual for every game

[SKILL.md](SKILL.md) directs a collaborator to the guides needed for the task. The wiki keeps each game's own design decisions separate from that manual.

| Guide | What it covers |
| --- | --- |
| [Team](references/team.md) | Scope, ownership, work in progress, evidence and review |
| [Unreal and Git](references/unreal-and-git.md) | Worktrees, editor clones, engine selection, Blueprints and C++ |
| [Delivery](references/delivery.md) | Compilation, cooking, Automation, isolated saves, numbered builds and recovery |
| [Languages](references/languages.md) | English, Spanish, stable text keys and cooked localization |
| [Steam Deck](references/steam-deck.md) | Controller navigation, remapping, 1280 × 800 and device checks |
| [Performance](references/performance.md) | Frame times, memory, profiling and repeatable measurements |
| [Interface](references/interface.md) | Focus, legibility, accessibility and input changes |
| [Design](references/design.md) | Greyboxes, rules, save compatibility and multiplayer decisions |
| [Art and sound](references/art-and-sound.md) | Visual samples, meshes, rigs, animation, audio and provenance |
| [Publishing](references/publishing.md) | Private backups and public release checks |
| [Disk](references/storage.md) | Inventory, logs, retention and recovery |
| [Wiki](references/wiki.md) | Local server, identity, cards and evidence |
| [Handoff](references/handoff.md) | Resuming with another person, client or terminal |

## Inside the workspace

| Folder | What lives there |
| --- | --- |
| [`beacon/`](assets/ue5) | Game repository. The concept can grow into a .uproject with Config, Content and optional C++ source. |
| [`beacon-wiki/`](assets/wiki_server.py) | Separate repository with the local wiki, milestones, decisions, journal and evidence |
| [`beacon-data/`](scripts/deliver.py) | Local builds, ZIP archives, logs, test saves and temporary captures outside Git |
| [`_worktrees/`](scripts/turn.py) | Card branches, isolated editor clones and the shared editor queue |

The game and wiki start locally. If you want private GitHub backups, install GitHub CLI, check `gh auth status`, review the commits and run `python -B "$skill\scripts\sync_private.py" .\beacon` after the project has its descriptor. This can create two **private** repositories, checks the destination for each push and verifies the remote revisions. The data folder stays local.

### A wiki for each game

Add `--concept "art.png" --tagline "Two ships. One light."` when creating a project, or update an existing wiki with its own artwork.

```powershell
python -B .\beacon-wiki\tools\identity.py --concept "$skill\docs\demo-art.png" --tagline "Two ships. One light." --style editorial --focus 58
```

Pillow is optional for color sampling and lightweight previews. Check the result in both themes and on a small screen.

### Local disk management

```powershell
python -B $project storage .\beacon
python -B $project clean .\beacon --days 30
python -B "$skill\scripts\watch.py" .\beacon --now
```

The first command reports disk usage. The second previews old editor logs eligible for quarantine. The third checks stalled work, free space and capture growth. Review the [storage guide](references/storage.md) before changing files.

### Numbered Windows builds

The [delivery tool](scripts/deliver.py) operates on a committed C++ revision in a separate clone. It uses a hidden desktop, an isolated profile, the project's smoke test and a verified ZIP before promoting the local build. Features advance the build number by ten and fixes by one. A successful build 42 leaves the numbered archive in `Builds/0042/` and the stable executable in `Builds/latest/`. The wiki serves the archive. To retry activation of a verified build, use `--install 42`.

When a task is ready for review, attach the evidence you want to keep. In the wiki, preview cleanup with `python -B tools/clean_captures.py 42`. Review the retained files before using `--apply`. See [delivery checks](references/delivery.md) and [journal rules](references/wiki.md).

<details>
<summary><strong>Start straight in Unreal from PowerShell</strong></summary>

Use a new slug for each new workspace. Set the example path and version to match your installation. Epic's templates are read from your local engine.

```powershell
$engine = "D:\Epic\UE_5.9"
python -B $project create harbor --root . --brief "Test a third-person rescue." --engine-version 5.9 --third-person-template $engine
python -B $project create keeper --root . --brief "Test a lighthouse menu." --engine-version 5.9
```

After reviewing and committing the game and wiki for each, check the project type you created.

```powershell
python -B "$skill\scripts\check_blueprint.py" .\harbor main --engine $engine
python -B "$skill\scripts\deliver.py" .\keeper doctor --engine $engine
python -B "$skill\scripts\deliver.py" .\keeper main compile --engine $engine --dry-run
```

The Blueprint check starts the default map with graphics and audio disabled. It cannot certify rendering or controls. The C++ preview lists commands without compiling.

</details>

<details>
<summary><strong>Already have an Unreal game?</strong></summary>

Start with a read-only assessment in its existing folder.

```text
Inspect the project rules, engine association, plugins, Git layout
and test tools. Explain which parts of this workflow fit. Change nothing.
```

Preserve local conventions and existing maps. The generator protects existing workspaces. Use `scaffold` only for a concept workspace created under this workflow.

</details>

<details>
<summary><strong>Verify the workflow without a game engine</strong></summary>

From the skill directory, run the [checks](docs/verification.md) using temporary local repositories and test players. These checks cover scaffolding, board and journal behavior, publication safeguards, storage and delivery orchestration. Native engine compilation, packaged play and controller input require their own checks.

</details>

---

[Read the workflow](SKILL.md) · [Explore the generator](scripts/project.py) · [Report an issue](https://github.com/celarain/unreal-project/issues)
