# Cove Live 0.4 verification

The release ISO has SHA-256 `4dd35ed733adf030c5a95b42263f9bf72b3c7e52af282dd27ae40ec010fd66cb`. From a checkout of the v0.4.0 tag run `python3 tests/downloads.py ~/Downloads` to verify the two public Mac downloads. It checks the ISO, launcher ZIP, embedded executable and blank disk seed. For a local build run `python3 tests/verify.py dist` on macOS. This checks the release hashes, local app signature, blank disk templates, boot headers, ARM64 executables and required packages in the 787-package inventory.

## Automated suites

| Suite | Passing | What it exercises |
| --- | ---: | --- |
| [CoveKit](../native/src/) | 27 | View definitions, search, policy and settings validation |
| [Blood windows](../surface/src/tests.blood) | 33 | Native scene rendering, panel geometry, input, UTF-8, selection, undo and redo, size bounds |
| [Classic utilities](../utilities/src/) | 7 | Application matching, CPU and memory calculations and history |
| [Native adapters](native_test.py) | 29 | Files, links, preferences, package simulation and preview routing |
| [Shell services](shell_test.py) | 36 | Real PTY, interrupt, resize, save conflicts, protected paths, drafts, PDF pages, notification history and favorites |
| [Workspace](workspace_test.py) | 18 | Concurrent edits, file restrictions and local HTTP requests |
| **Total** | **150** | Additional browser and VM checks below |

Run the Blood tests using the [CoveKit build instructions](../surface/README.md) and `sh utilities/build.sh`. For the adapter tests use an ARM64 Debian guest with the release files installed under /opt/cove. Copy the test files into the guest and run `python3 -B native_test.py` and `python3 -B shell_test.py`. Both use disposable homes. Run the remaining commands from the release folder on the Mac with Python and Playwright 1.58.0 plus Chromium.

```sh
python3 tests/workspace_test.py
python3 tests/desktop.py chromium
python3 tests/website.py
```

To run the website checks against the public deployment, set `COVE_SITE_URL=https://nipunbatra.github.io/cove-live/` when running `tests/website.py`.

The [classic desktop suite](desktop.py) exercises the real local server with mock process launches and an expected HTTP 409 for concurrent edits. The [website suite](website.py) checks eight screenshots, keyboard navigation, the lightbox, download targets and overflow at 1440, 1024, 390 and 320 pixels. [Desktop](../images/website.png) and [mobile](../images/mobile.png) captures are included.

## Boot and interaction checks

- **Apple silicon** booted the final ISO in Cove VM with a fresh 12 GiB virtual disk. The test read a Mac fixture through the read-only share. After shutdown and restart the share was absent and the guest retained its wallpaper, dark appearance, Git repository, virtual environment and Matplotlib plot. The detached disk passed [the ext4 check](disk-state.py) after both shutdowns.
- **Linux desktop** passed [inside.sh](inside.sh), [session.sh](session.sh) and [windows.sh](windows.sh). The tests exercised real Blood windows, keyboard copy and paste, saving and recovering a draft, running Python in Terminal, launching with F9, paging through pictures, maximizing and restoring. Resizing Terminal after running totals.py preserved the output. The development VM uses software rendering.
- **QEMU** booted the same ISO as an offline ARM64 UEFI optical disc with no data disk. Ctrl+Alt+E opened [Cove Files](../images/optical.png). The VM then shut down through its monitor. See [optical.sh](optical.sh) for the machine configuration. UTM and VirtualBox were not tested.

To repeat the live tests, use a fresh disposable persistent VM. Copy the three scripts into Projects. With the default panels visible and all other apps closed, run the commands over the serial console as the guest user.

```sh
export DISPLAY=:0
cd ~/Projects
sh inside.sh
sh session.sh
sh windows.sh
sudo poweroff
```

Restart with the same disk, set DISPLAY again and rerun `sh ~/Projects/inside.sh`. After poweroff run `python3 tests/disk-state.py /path/to/CoveData.raw` on the Mac. The VM tests use a private test disk. The distributed disks are blank.

The test count excludes manual checks. These included a pinned app, a notification sent with notify-send, Do Not Disturb, the Python Run confirmation, photo zoom and horizontal panning. Package-manager transactions in the unit tests are simulated. No fresh online installation or upgrade is claimed.
