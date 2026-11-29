# Windows executable and application icon

The tested output is `dist/FIH.exe`: a single Windows 64-bit application with
Python, Pygame, fonts, game data, sprites and all audio bundled. Copy/share this
file; players do not need Python or the source folder. It opens without a console.

## Rebuild in this workspace

Double-click **build-exe.cmd**, or run:

```powershell
.\build-exe.cmd
```

The build launcher uses `.venv`, then the local `.runtime`, then Python on PATH.
The chosen environment needs `requirements-build.txt`. PyInstaller 6.22.3 was
installed locally for this workspace; normal game dependencies stay in
`requirements.txt`. Build tools are only needed by the developer.

## Build from a fresh clone

Install Python 3.12 for Windows, then:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe tools\build_exe.py
```

`FIH.spec` explicitly bundles `assets/`, `data/`, root JSON manifests, game
instructions and credits. It excludes personal saves, development artwork,
reference previews, tests and generated QA output. `build/` and `dist/` are
already ignored by Git. Commit the build scripts/spec and icon assets; share
the executable separately, for example as a GitHub Release download.

Build on Windows to create this Windows executable. PyInstaller's single-file
bundle extracts runtime assets temporarily at launch; gameplay saves go to a
separate persistent location. Data paths remain relative to bundled module
files, following the [PyInstaller runtime documentation](https://pyinstaller.org/en/stable/runtime-information.html)
and [spec-file documentation](https://pyinstaller.org/en/stable/spec-files.html).

## Saves and settings

- Source version: existing `saves/progress.json` and sound settings stay as before.
- Executable: `%LOCALAPPDATA%\FIH\saves\progress.json` and
  `%LOCALAPPDATA%\FIH\saves\sound-settings.json`.
- Moving/replacing `FIH.exe` keeps executable progress. Temporary extraction
  and the install folder are never used for default saves.
- `--save <path>` remains available for isolated testing or a custom save.

The build never ships or automatically overwrites your personal progress.
To carry an existing source adventure into the executable, close the game and
manually copy the desired save/settings files into its save directory. Preserve
any existing destination files first.

## Icon

`assets/app/fih.ico` contains 16, 24, 32, 48, 64, 128 and 256 pixel transparent
frames. `assets/app/fih-icon.png` is also used by the Pygame window. The mascot
was generated with the built-in image_gen tool: a cute teal fish with a straw
fishing hat in the existing warm pixel-art palette. No existing character or
fish sprite was changed.

The original and full prompt are in
[artwork/source/app_icon/](../artwork/source/app_icon/generation.json).
`python tools/prepare_app_icon.py` reproduces the nearest-neighbor PNG/ICO
conversion from that source. See `CREDITS_app_icon.txt`.

## Verification

**300 tests passed**, including four packaging regressions for source/frozen
save paths, explicit save overrides and the seven transparent icon sizes.
The standalone file is about 19.3 MiB. The asset audit decoded 1,132 images
and 71 audio files with zero errors; existing merchant-anchor notices remain.

The actual single-file executable was copied to a separate temporary directory
and launched headlessly with audio enabled, a temporary save and a captured
main-menu image. It exited successfully without access to the source working
directory. Archive inspection verified all 71 audio files, data and font paths,
the seven-size embedded icon, Windows GUI subsystem and absence of personal
saves/QA/artwork sources. Local evidence is in `artifacts/exe-build/`.

A second isolated run moved the executable into a folder with spaces and
loaded a prepared adventure from its default AppData location; Continue appeared
and the saved bytes stayed intact. All executable tests used temporary profiles.
The live source save was validated read-only and was never shipped or migrated.

The latest rebuild also includes inventory boss stacks and legacy trophy
recovery. See BOSS_INVENTORY_VALIDATION.md and `artifacts/boss-inventory/` for
the newer build hash, embedded-module check and isolated legacy-save launch.

Release 1.0.1 adds empty-handed new adventures and removes the generic dock
requirements caption. Its latest build hash/checks are in `artifacts/fresh-start/`
and documented in FRESH_START_VALIDATION.md. Release versions now use numeric
tags and titles without a `v` prefix.

Automated launch and rule tests do not replace a human gameplay/audio session
on each target machine.
