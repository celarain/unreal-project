# Verification

Run the following checks from the repository root in PowerShell with Python 3.11+, Git, Python Markdown and Chrome. Each script uses disposable fixtures. The journal check opens a local loopback server and a headless browser.

```powershell
$env:PYTHONUTF8 = "1"
python -B scripts/test_project.py -v
python -B scripts/test_deliver.py -v
python -B scripts/test_sync_private.py -v
python -B scripts/test_watch.py
python -B assets/test_publish.py -v
python -B scripts/test_journal.py
python -B scripts/test_storage.py -v
python -B scripts/test_blueprint.py -v
```

| Check | What it establishes |
| --- | --- |
| Project | Creates concept, Blueprint and C++ projects with synthetic inputs. Verifies worktree ownership, collisions, language, handoff and opt-in client integration. |
| Delivery | Simulates engine commands with temporary Git clones and real archives. Exercises failure paths and version recovery. |
| Backup | Uses local bare Git repositories and a simulated GitHub client. Checks the target and private visibility. |
| Journal | Exercises both languages, evidence, review, search, archive downloads and cleanup in the generated wiki. |
| Watch and storage | Exercises stuck job detection, disk space warnings and log quarantine. |
| Local publishing | Verifies archives, replacement safeguards, checksums and locked files. |
| Blueprint | Checks the map, startup log and error handling. Use the real engine separately. |

## Engine checks

With the matching Unreal Engine installed and an initial commit, use the commands in [the README](../README.md#numbered-windows-builds). The command-line Blueprint check has been exercised on an Unreal Engine 5.9 third-person project. That covers opening the map using NullRHI. Rendering, gameplay and controller tests are separate.

The C++ starter includes Slate menus, a save profile and automation sources. Verify with a compatible Windows C++ toolchain before using for delivery. Run a real Editor build, the project's Automation tests, a packaged Development build and the smoke scenario. Check migration from an older test save. A simulated test result does not certify these steps.
