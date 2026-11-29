# Preparing FIH for GitHub

The project root currently has no Git repository. The commands below are for
you to run when ready. No repository, commit, remote or push was created during
the ignore-file setup.

## Files to include

- `fih/`, root Python scripts, `tests/` and `tools/`: game and development code.
- `assets/` and `data/`: required sprites, audio, fonts, maps and game databases.
- Root JSON manifests, `requirements.txt`, `launch.cmd` and `launch.ps1`.
- `README*.md`, `docs/`, `CREDITS*.txt` and bundled font/license notices.
- `artwork/` and `previews/`: source-art provenance, rebuild inputs and reference
  catalogs. These are deliberately included alongside the final runtime assets.
- `.gitignore` itself.

`.gitignore` excludes the local `.runtime/` installation, virtual environments,
Python/tool caches, personal settings, environment files, build output, player
data in `saves/` and generated QA files in `artifacts/`. Files stay on your
computer when ignored. Example environment templates remain includable.

Screenshots and audio previews linked under `artifacts/` in historical validation
notes are local evidence; those files will not be uploaded. Reproduction tools
remain included. The original `previews/` library is separate and stays included.

## Initialize, review and commit locally

Open PowerShell in the FIH project folder:

```powershell
git init -b main
git add .
git status --short
git diff --cached --stat
```

Check that `assets/`, `data/` and `requirements.txt` are staged, and that
`.runtime/`, `saves/`, `artifacts/` and `__pycache__/` are absent. Then:

```powershell
git commit -m "Add FIH game, assets and documentation"
```

If Git asks for an author identity, set your own name/email before committing.
The `.gitignore` rules affect untracked files. In an existing checkout, inspect
already-tracked ignored files with `git ls-files -ci --exclude-standard`; those
need an explicit removal from Git's index to stop tracking them.

## Connect and push when you choose

Create an empty repository on GitHub, then replace `YOUR-USERNAME` in:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/FIH.git
git push -u origin main
```

These commands are provided for your use; nothing was pushed automatically.

## Running a fresh clone

Install Python 3.12, then run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Your local `.runtime/` does not need to be uploaded. A new player's save and
sound settings are created locally. See [the game guide](../README_GAME.md).

## Verified contents

The ignore rules passed 34 inclusion/exclusion checks using temporary Git
metadata, leaving the project root uninitialized. The candidate upload contains
1,495 files (about 36.8 MiB), including artwork sources; its largest file is
under 1 MiB. A temporary copy containing only those files launched the actual
game headlessly and decoded all required assets with zero audit errors. The
real save remained unchanged. Local reports are in `artifacts/git-readiness/`.
