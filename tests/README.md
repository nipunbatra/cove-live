# Cove Live 0.14 verification

The release ISO has SHA-256 `c8f3b2a8e3bf600f131cf8dc25be70fd40d294ed071b13b85c670edd6a641fa1`. From a checkout of the v0.14.0 tag run `python3 tests/downloads.py ~/Downloads` to verify the two public Mac downloads. It checks the ISO, launcher ZIP, embedded executable and blank disk seed. For a local build run `python3 tests/verify.py dist` on macOS. This checks the release hashes, local app signature, blank disk templates, boot headers, ARM64 executables and required packages in the 792-package inventory.

## Automated suites

| Suite | Passing | What it exercises |
| --- | ---: | --- |
| [CoveKit](../native/src/) | 30 | View definitions, search, policy and settings validation |
| [Blood workspace](../surface/src/tests.blood) | 187 | 150 desktop tests including [new interaction and layout cases](../surface/src/release_tests.blood) and [tabs, search, scaling and workspaces](../surface/src/workspace_tests.blood), 31 [Cove UI tests](../surface/blood-ui/components_tests.blood) including [window controls](../surface/blood-ui/chrome_tests.blood) and 6 [Gallery tests](../surface/gallery/gallery_tests.blood) |
| [Classic utilities](../utilities/src/) | 7 | Application matching, CPU and memory calculations and history |
| [Native adapters](native_test.py) | 29 | Files, links, preferences, package simulation and preview routing |
| [Shell services](shell_test.py) | 36 | Real PTY, interrupt, resize, save conflicts, protected paths, drafts, PDF pages, notification history and favorites |
| [Native utilities](instruments_test.py) | 26 | Agenda persistence, event updates, process samples, PID reuse, icon slots, launcher and menu actions |
| [Workspace](workspace_test.py) | 18 | Concurrent edits, file restrictions and local HTTP requests |
| [Navigation](navigation_test.py) | 44 | Tab isolation, stale folders and results, search filters, 12,001 entries, limits, Unicode, event routing and workspace moves |
| [Files, index and controls](polish_test.py) | 44 | Session recovery, privacy exclusions, malformed state, cache freshness, deletion, cancellation, geometry and speech dispatch |
| [Desktop integration](release_test.py) | 33 | Partial matches, cancellation races, stable selection, file identity, icon lookup, wallpaper settings and resized windows |
| **Total** | **454** | Additional browser and VM checks below |

Run the Blood tests using the [desktop build instructions](../surface/README.md) and `sh utilities/build.sh`. For the adapter tests use an ARM64 Debian guest with the release files installed under /opt/cove. Copy the test files into the guest and run `python3 -B native_test.py` and `python3 -B shell_test.py`, followed by `python3 -B instruments_test.py`, `python3 -B navigation_test.py`, `python3 -B polish_test.py` and `python3 -B release_test.py`. All six use disposable homes. Run the remaining commands from the release folder on the Mac with Python and Playwright 1.58.0 plus Chromium.

```sh
python3 tests/workspace_test.py
python3 tests/desktop.py chromium
python3 tests/website.py
```

To run the website checks against the public deployment, set `COVE_SITE_URL=https://nipunbatra.github.io/cove-live/` when running `tests/website.py`.

The [classic desktop suite](desktop.py) exercises the real local server with mock process launches and an expected HTTP 409 for concurrent edits. The [website suite](website.py) checks 15 screenshots, keyboard navigation, the lightbox, download targets and overflow at 1440, 1024, 390 and 320 pixels. [Desktop](../images/website.png) and [mobile](../images/mobile.png) captures are included.

## Search timing

Run `python3 -B search_timing.py` in a guest after copying [the script](search_timing.py) there. It creates 4,000 tiny files in a temporary folder, checks the hit counts on each pass, measures the file provider and removes its data. Add `--mixed` for larger documents and `--nested` to split the files across 200 directories. The first callback timer measures when a file match is available. To include UI work, run `python3 -B paint_timing.py` from the serial console with DISPLAY set and no app windows open. [This probe](paint_timing.py) needs the default 1440 × 900 X11 guest and monitors actual client pixels. Each run creates 4,000 files under a temporary home. Run [panel_cost.py](panel_cost.py) in a quiet guest before and after toggling Today to sample the panel renderers for ten seconds per configuration. See the [desktop audit](../docs/AUDIT.md) for the timings and their scope.

## Boot and interaction checks

- **Apple silicon** booted the final ISO in Cove VM with a fresh 12 GiB virtual disk. The test read a Mac fixture through the read-only share. After shutdown and restart the share was absent and the guest retained [three Files tabs with Downloads active in icon view, dark appearance, violet accent and increased contrast](../images/reboot.png), Git repository, virtual environment and Matplotlib plot. The detached disk passed [the ext4 check](disk-state.py) after both shutdowns.
- **Linux desktop** passed [inside.sh](inside.sh), [session.sh](session.sh), [windows.sh](windows.sh), [instruments.sh](instruments.sh), [navigation.sh](navigation.sh), [chrome.sh](chrome.sh), [tiles.sh](tiles.sh), [apps.sh](apps.sh) and [keyboard.sh](keyboard.sh). The tests exercised real Blood windows, keyboard copy and paste, saving and recovering a draft, running Python in Terminal, launching with F9, paging through pictures, maximizing and restoring. The utilities script launches three native windows under a disposable home, checks the SQLite write and exercises Calculator and Activity Monitor input. The navigation script creates folders through two tabs, closes one tab, moves Files to the second desk, opens Overview and finds Gallery via F9. The chrome script checks double-click maximize and restore, creates a folder in a reopened tab and drags Files between desktops. The tile test checks window bounds at 120% scale on a [1440 × 900 display](../images/tiles.png). The app test checks the frame extents, editor filename and Files search focus, Calendar date shortcuts and SQLite entry, Monitor zoom and launcher speech. The keyboard test opens a matching folder with Ctrl+Return, creates a subfolder to verify the destination and switches between two apps using Overview. The development VM uses software rendering.
- **QEMU** booted the same ISO as an offline ARM64 UEFI optical disc with no data disk. Ctrl+Alt+E opened [Cove Files](../images/optical.png). The VM then shut down through its monitor. See [optical.sh](optical.sh) for the machine configuration. UTM and VirtualBox were not tested.

To repeat the live tests, use a fresh disposable persistent VM. Copy the nine scripts into Projects. With the default panels visible and all other apps closed, run the commands over the serial console as the guest user.

```sh
export DISPLAY=:0
cd ~/Projects
sh inside.sh
sh session.sh
sh windows.sh
sh instruments.sh
sh navigation.sh
sh chrome.sh
sh tiles.sh
sh apps.sh
sh keyboard.sh
sudo poweroff
```

Restart with the same disk, set DISPLAY again and rerun `sh ~/Projects/inside.sh`. After poweroff run `python3 tests/disk-state.py /path/to/CoveData.raw` on the Mac. The VM tests use a private test disk. The distributed disks are blank.

The test count excludes manual checks and the VM scripts. During development we sent a notification via notify-send, opened a photo, verified the guest volume change with pactl, switched appearance in Control Center and checked Read Selection. F7 in the launcher started eSpeak NG and produced nonzero PCM samples on the virtual audio output monitor. The audio check does not establish speech intelligibility or screen-reader compatibility. Package-manager transactions in the unit tests are simulated. No fresh online installation or upgrade is claimed.
