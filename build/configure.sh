#!/bin/sh
# Runs inside a throwaway Debian container, never on the host.
set -eu
test "$(dpkg --print-architecture)" = arm64
export DEBIAN_FRONTEND=noninteractive
rm -f /usr/sbin/policy-rc.d
rm -f /etc/apt/apt.conf.d/docker* /etc/dpkg/dpkg.cfg.d/docker*
echo 'cove' > /etc/cove-hostname
useradd --create-home -s /bin/bash -G sudo,audio,video,render cove
install -d -m 0755 -o cove -g cove /home/cove/Projects /home/cove/Downloads
echo 'cove ALL=(ALL:ALL) NOPASSWD: ALL' > /etc/sudoers.d/cove-live
chmod 0440 /etc/sudoers.d/cove-live
visudo -c
install -m 0755 /opt/cove/cove-* /usr/local/bin/
chmod 0755 /opt/cove/native/cove /opt/cove/native/cove-gallery /opt/cove/native/cove-access
cat >/usr/share/applications/cove-gallery.desktop <<ENTRY
[Desktop Entry]
Type=Application
Name=Cove UI Gallery
Exec=/usr/local/bin/cove-gallery
Icon=/opt/cove/native/assets/gallery.svg
Categories=Development;
StartupWMClass=Cove-gallery
ENTRY
for app in bar dock menu widget toast controls; do
    install -m 0755 /opt/cove/cove-native "/usr/local/bin/cove-$app"
    ln /opt/cove/native/cove "/opt/cove/native/cove-$app"
done
for app in files settings software terminal editor preview launcher notifications calendar calc monitor overview; do
    case "$app" in
        overview) title="Workspace Overview"; icon=overview; group=System ;;
        calendar) title=Calendar; icon=calendar; group=Office ;;
        calc) title=Calculator; icon=calc; group=Utility ;;
        monitor) title="Activity Monitor"; icon=monitor; group=System ;;
        terminal) title=Terminal; icon=terminal; group=System ;;
        preview) title=Preview; icon=preview; group=Graphics ;;
        launcher) title=Applications; icon=launcher; group=System ;;
        notifications) title=Notifications; icon=notes; group=Utility ;;
        editor) title="Text Editor"; icon=editor; group=Utility ;;
        files) title=Files; icon=files; group=Utility ;;
        settings) title=Settings; icon=settings; group=Settings ;;
        software) title=Software; icon=store; group=System ;;
    esac
    install -m 0755 /opt/cove/cove-native "/usr/local/bin/cove-$app"
    ln /opt/cove/native/cove "/opt/cove/native/cove-$app"
    cat >"/usr/share/applications/cove-$app.desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=Cove $title
Exec=/usr/local/bin/cove-$app
Icon=/opt/cove/native/assets/$icon.svg
Categories=$group;
StartupWMClass=Cove-$app
ENTRY
done
python3 -B -c 'import sys;sys.path.insert(0,"/opt/cove/native");import core;assert all(core.draw(i,1) for i in (1,2,3))'
install -m 0755 /opt/cove/session /usr/local/bin/cove-session
install -m 0644 -o cove -g cove /opt/cove/plot.py /opt/cove/projects/* /home/cove/Projects/
install -d -o cove -g cove /home/cove/Projects/Scratch /home/cove/Templates
install -d -m 0755 -o cove -g cove /home/cove/.config /home/cove/.config/gtk-3.0
cat >/home/cove/.config/gtk-3.0/settings.ini <<'GTK'
[Settings]
gtk-font-name=Inter 10
gtk-decoration-layout=close,minimize,maximize:menu
gtk-application-prefer-dark-theme=false
GTK
chown cove:cove /home/cove/.config/gtk-3.0/settings.ini
cat /opt/cove/welcome >> /home/cove/.bashrc
cat > /home/cove/.bash_profile <<'PROFILE'
if [ "$(tty)" = /dev/tty1 ] && [ -z "${DISPLAY:-}" ]; then
    exec startx /usr/local/bin/cove-session -- :0 vt1 -keeptty -nolisten tcp
fi
[ ! -f ~/.bashrc ] || . ~/.bashrc
PROFILE
chown cove:cove /home/cove/.bash_profile
python3 /opt/cove/desktop.py
for pair in getty@tty1 serial-getty@hvc0; do
    mkdir -p "/etc/systemd/system/$pair.service.d"
    cat > "/etc/systemd/system/$pair.service.d/login.conf" <<'LOGIN'
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin cove --noclear - $TERM
LOGIN
done
mkdir -p /etc/network /etc/systemd/network
touch /etc/network/interfaces
cat > /etc/systemd/network/20-virt.network <<'NETWORK'
[Match]
Name=en* eth*
[Network]
DHCP=yes
IPv6AcceptRA=yes
[Link]
RequiredForOnline=no
NETWORK
install -m 0644 /opt/cove/shutdown.service /etc/systemd/system/cove-shutdown.service
install -m 0644 /opt/cove/mnt-mac.mount /etc/systemd/system/
systemctl enable mnt-mac.mount cove-shutdown.service
systemctl enable systemd-networkd systemd-resolved getty@tty1
# Include a serial login only if a VM console exists.
ln -sf /lib/systemd/system/multi-user.target /etc/systemd/system/default.target
systemctl mask systemd-networkd-wait-online.service apt-daily.timer apt-daily-upgrade.timer
mkdir -p /etc/firefox/policies /usr/lib/firefox-esr/distribution
echo '{"policies":{"DisableTelemetry":true,"DisableFirefoxStudies":true,"DontCheckDefaultBrowser":true,"OverrideFirstRunPage":"","OverridePostUpdatePage":"","DisablePocket":true,"NoDefaultBookmarks":true}}' > /etc/firefox/policies/policies.json
cp /etc/firefox/policies/policies.json /usr/lib/firefox-esr/distribution/policies.json
echo 'LANG=C.UTF-8' >/etc/default/locale
echo 'Cove Live 0.17  |  Debian GNU/Linux ARM64' > /etc/issue
echo 'Cove Live  |  F9 to search, F8 for workspaces, Ctrl+Alt+T for a shell' > /etc/motd
# Include drivers that the build container may not use itself.
# Debian live-boot expects this file to exist even when no data drive
# was attached. Avoid the spurious missing-list warning during a live CD boot.
overlay=/lib/live/boot/9990-overlay.sh
sed -i '/^[[:space:]]*get_custom_mounts \${custom_mounts}/a\        touch "${custom_mounts}"' "$overlay"
kernel=$(basename /lib/modules/*)
for mod in virtio_blk virtio_pci virtio_scsi virtio_console virtio_input virtio_gpu   virtio_net xhci_pci usb_storage uas sr_mod sd_mod overlay squashfs isofs ext4; do
    if modinfo -k "$kernel" "$mod" >/dev/null 2>&1; then echo "$mod" >> /etc/initramfs-tools/modules; fi
done
echo 'COMPRESS=zstd' >/etc/initramfs-tools/conf.d/cove-compress
if ! command -v zstd >/dev/null; then echo 'COMPRESS=gzip' >/etc/initramfs-tools/conf.d/cove-compress; fi
initramfs=$(ls /boot/initrd.img-* | head -1)
update-initramfs -u -k "$kernel"
lsinitramfs "$initramfs" | grep 'scripts/live$' >/dev/null
dpkg-query -W -f='${binary:Package}\t${Version}\n' > /opt/cove/packages.tsv
apt-get clean
rm -rf /var/lib/apt/lists/* /tmp/* /var/log/* /var/lib/systemd/random-seed /var/cache/debconf/*-old
: > /etc/machine-id
rm -f /var/lib/dbus/machine-id
ln -s /etc/machine-id /var/lib/dbus/machine-id
