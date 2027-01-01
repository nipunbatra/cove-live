#!/bin/sh
# Run as cove in Linux Terminal on the first and second boot of a new test VM.
set -eu
cove-status
cove-status | grep -q 'Persistent session'
systemctl is-active cove-shutdown.service
test -x /usr/local/bin/cove-apps
test -n "$DISPLAY"
for panel in dock bar; do timeout 15 xdotool search --sync --onlyvisible --class "^Cove-$panel$" >/dev/null; done
test -x /usr/local/bin/cove-vscode
python3 - <<'PYTEST'
import sys, os
sys.path.insert(0,'/opt/cove')
import activity, catalog
apps = catalog.scan()
for key in ('cove-gallery','cove-overview','cove-calendar','cove-monitor','cove-calc','cove-software','cove-terminal','cove-editor','cove-preview','cove-launcher','cove-notifications','cove-files','cove-settings','libreoffice-writer','libreoffice-calc','libreoffice-impress','firefox-esr','thunderbird','geany','mpv'):
    assert apps[key+'.desktop']['icon'], key
counters = activity.sample()
assert 0 <= counters['busy'] <= counters['ticks']
assert 0 < counters['mem']['MemAvailable'] <= counters['mem']['MemTotal']
assert any(x['pid']==os.getpid() for x in counters['rows'])
print(len(apps), 'desktop applications and', len(counters['rows']), 'resident processes')
PYTEST
git --version
python3 --version
dir=$HOME/Projects/cove-smoke
if [ ! -e "$dir" ]; then
    mkdir "$dir"
    git init -q "$dir"
    cd "$dir"
    echo 'Cove survives reboot' > check.txt
    python3 -m venv --system-site-packages .venv
    .venv/bin/python -c "import matplotlib.pyplot as p; p.plot([0,1,4,9]); p.savefig('results.png')"
    echo 'Created a Git repository, virtual environment and chart. Run again after shutdown and restart.'
else
    cd "$dir"
    git status --short --branch
    .venv/bin/python -c "import matplotlib; print('Matplotlib', matplotlib.__version__)"
    test -s results.png
    file results.png
    grep -Fx 'Cove survives reboot' check.txt
    rg --version | head -1
    jq --version
    dpkg-query -W ripgrep jq mousepad
    test -z "$(sudo dpkg --audit)"
    if sudo dmesg | grep -q 'EXT4-fs.*recovery complete'; then
        echo 'Unexpected journal replay at boot'
        exit 1
    fi
    echo 'Persistence checks passed.'
fi
