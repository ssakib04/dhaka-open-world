# S-0 on the MacBook Air M2 (8 GB)

These steps are for the owner's machine only. CI cannot do the heat-soak, the Metal frame time, or the Activity Monitor check. Nothing here has been run on that Mac. A Linux dry-run of the shell script does not count.

The Mac run does not use a paid tool. Godot 4.7.2 is the official free editor. The font in the spike is the SIL Open Font License file already in the repo.

## 1. Install Godot 4.7.2

In Terminal:

```bash
cd "$HOME/Downloads"
curl -fL -o Godot_v4.7.2-stable_macos.universal.zip \
  "https://github.com/godotengine/godot/releases/download/4.7.2-stable/Godot_v4.7.2-stable_macos.universal.zip"
shasum -a 512 Godot_v4.7.2-stable_macos.universal.zip
```

The SHA-512 line must be exactly:

```text
38aa16e5bba2083941fc5b3e54be0089bd4cc35e32415f5b9fd9a8a6a7b9818255d44532ea8ef94b5aef56c4b407c2d634fa4f657e4ebe681ebbf59b7bac69ca  Godot_v4.7.2-stable_macos.universal.zip
```

If it differs, stop. Do not open the zip.

```bash
unzip -q Godot_v4.7.2-stable_macos.universal.zip
# The zip contains Godot.app. Move that app, not a copy from the Mac App Store.
mv Godot.app /Applications/Godot.app
xattr -dr com.apple.quarantine /Applications/Godot.app || true
/Applications/Godot.app/Contents/MacOS/Godot --version
```

The version line must start with `4.7.2`.

## 2. Check out the branch

```bash
git clone https://github.com/ssakib04/dhaka-open-world.git
cd dhaka-open-world
git fetch origin feature/optimization
git checkout feature/optimization
```

If the clone already exists:

```bash
cd dhaka-open-world
git fetch origin feature/optimization
git checkout feature/optimization
git pull --ff-only origin feature/optimization
```

## 3. Run the heat-soak

Plug the Mac in. Leave the lid open. Do not let it sleep for 15 minutes. System Settings → Lock Screen → turn display off on power adapter: Never, for this run.

```bash
tools/qa/perf_run/run_s0_macos.sh
```

A window opens. Leave it in the foreground. The script does not finish until the soak in `config/perf/budgets.json` elapses (15 minutes).

A check that does not launch Godot, useful before the real run:

```bash
tools/qa/perf_run/run_s0_macos.sh --dry-run
```

## 4. Where the JSON lands

```text
tests/spikes/s0/build/s0-perf.json
```

Open it. It counts as the Mac measurement only when all of these are true:

- `synthetic` is false
- `heat_soaked` is true
- `metrics.rendering_driver` contains `metal`
- `metrics.renderer` is `forward_plus` or `mobile` (the project sets Forward+)
- `metrics.physics_hz` is 60, `metrics.max_physics_steps_per_frame` is 4, `metrics.ai_hz` is 20
- `git_sha` is the commit you checked out (`git rev-parse HEAD`)

If `synthetic` is true, the file is not evidence. Read `notes` and do not send it as a pass.

## 5. Record the machine

Apple menu → About This Mac. Write down, in the note you send back:

- macOS version and build
- Chip (it should say M2)
- Memory (owner-stated 8 GB; copy the number About This Mac shows)
- The `host` and `metrics.renderer` / `metrics.rendering_driver` fields from the JSON

## 6. C5 memory pressure (manual)

Quit the soak window first so the game process is not in the number.

1. Open `/Applications/Godot.app`.
2. Import `tests/spikes/s0/project.godot` if it asks.
3. Open `scenes/s0_placeholder.tscn`. Do not press Play.
4. Open Activity Monitor.
5. Find the Godot process. Memory must be at most 3 GB.
6. Look at the memory-pressure graph at the bottom of the Memory tab. It must not be red.
7. Leave a browser and one agent tool open while you read it, as the criterion asks.
8. Screenshot the Activity Monitor window.

## 7. C7 on screen (manual)

During the soak window, the top-left of the window should show the Bangla word ঢাকা in Noto Sans Bengali, not empty boxes. The automated smoke only checks that the font file has a glyph. Your eyes are the rest. Say what you saw.

## 8. Send the result back

Do not push to `main`. Do not merge.

Attach these to PR #4 (https://github.com/ssakib04/dhaka-open-world/pull/4):

- `tests/spikes/s0/build/s0-perf.json`
- The Activity Monitor screenshot
- The About This Mac values and whether ঢাকা was readable

QA updates `docs/qa/s0-spike-plan.md` only after reading those files. The script does not update that plan.
