#!/bin/bash
# Single privileged step. Run using sudo from the SSH account of this Pi.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 022
[[ $# = 3 ]] || { echo "Usage: sudo bash prepare-pi.sh HOST USB_PORT SERIAL"; exit 1; }
owner=${SUDO_USER:-}
[[ $EUID = 0 && $owner =~ ^[a-z_][a-z0-9_-]*$ && $owner != root && $owner != darwin-lab ]] || {
  echo "Utiliser sudo depuis le compte SSH du Pi."; exit 1
}
getent passwd "$owner" >/dev/null
port=$2
serial=$3
[[ $(hostname) = "$1" && $port =~ ^[1-9][0-9]*-[1-9][0-9]*(\.[1-9][0-9]*)*$ && $serial =~ ^[a-f0-9]{16}$ ]] || exit 2
device="/sys/bus/usb/devices/$port"
[[ $(cat "$device/idVendor") = 2e8a ]] || exit 2
pid=$(cat "$device/idProduct")
case "$pid" in
  0005) [[ $(cat "$device/serial") = "$serial" ]] || exit 3 ;;
  0009) [[ $(cat "$device/product") = 'DARWIN Pico 2 W' && $(cat "$device/serial") = "${serial^^}" ]] || exit 4 ;;
  *) echo "Carte inattendue. Aucune modification."; exit 5 ;;
esac
unit=/etc/systemd/system/darwin-lab.service
rule=/etc/udev/rules.d/88-darwin-lab.rules
for target in "$unit" "$rule"; do
  if [[ -L $target || ( -e $target && $(head -n1 "$target") != '# DARWIN v1' ) ]]; then
    echo "Fichier existant non gere par DARWIN. Arret."; exit 6
  fi
done
if [[ ! -e $unit ]] && { getent passwd darwin-lab || getent group darwin-lab || [[ -e /opt/darwin || -e /var/lib/darwin-lab ]]; }; then
  echo "Conflit de noms. Arret."; exit 7
fi
if ! getent passwd darwin-lab >/dev/null; then
  useradd --system --no-create-home --user-group --home-dir /var/lib/darwin-lab --shell /usr/sbin/nologin darwin-lab
fi
[[ ! -L /opt/darwin && ! -L /var/lib/darwin-lab ]] || exit 8
install -d -o "$owner" -g darwin-lab -m 2750 /opt/darwin
cat > "$rule" <<RULES
# DARWIN v1
SUBSYSTEM=="tty", KERNEL=="ttyACM*", KERNELS=="$port", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="0005", ATTRS{serial}=="$serial", OWNER="$owner", MODE="0600"
SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", KERNEL=="$port", ATTR{idVendor}=="2e8a", ATTR{idProduct}=="000f", OWNER="$owner", MODE="0600"
SUBSYSTEM=="tty", KERNEL=="ttyACM*", KERNELS=="$port", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="0009", ATTRS{product}=="DARWIN Pico 2 W", ATTRS{serial}=="${serial^^}", OWNER="$owner", GROUP="darwin-lab", MODE="0660", SYMLINK+="darwin-pico"
RULES
udevadm control --reload
udevadm trigger --action=change --subsystem-match=tty --parent-match="$device" --settle
cat > "$unit" <<'UNIT'
# DARWIN v1
[Unit]
Description=DARWIN - observatoire du Pico 2 W
After=local-fs.target
StartLimitIntervalSec=0
[Service]
Type=simple
User=darwin-lab
Group=darwin-lab
WorkingDirectory=/opt/darwin
StateDirectory=darwin-lab
StateDirectoryMode=0700
UMask=0077
ExecStart=/bin/sh -c 'while [ ! -f /opt/darwin/current/server.py ]; do sleep 15; done; exec /usr/bin/python3 -IB /opt/darwin/current/server.py'
Restart=always
RestartSec=10
TimeoutStopSec=15
Nice=17
CPUQuota=7%
CPUWeight=10
IOWeight=10
IOSchedulingClass=idle
MemoryHigh=40M
MemoryMax=52M
LimitAS=96M
LimitCORE=0
LimitFSIZE=512M
TasksMax=8
LimitNOFILE=64
OOMScoreAdjust=600
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ProtectControlGroups=yes
ProtectKernelLogs=yes
ProtectKernelModules=yes
ProtectKernelTunables=yes
ProtectClock=yes
ProtectHostname=yes
ProtectProc=invisible
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET
IPAddressDeny=any
IPAddressAllow=localhost
SocketBindDeny=any
SocketBindAllow=ipv4:tcp:18635
DevicePolicy=closed
DeviceAllow=char-ttyACM rw
RestrictNamespaces=yes
RestrictSUIDSGID=yes
RestrictRealtime=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
SystemCallArchitectures=native
SystemCallFilter=~@mount @reboot @swap @raw-io @module @debug @obsolete
LogRateLimitIntervalSec=1min
LogRateLimitBurst=5
[Install]
WantedBy=multi-user.target
UNIT
chmod 0644 "$rule" "$unit"
systemd-analyze verify "$unit" 2>&1 | grep darwin-lab || :
systemctl daemon-reload
systemctl enable --now darwin-lab.service
systemctl is-active darwin-lab.service
ls -l /dev/ttyACM*
echo "DARWIN est autorise. Aucun autre service n'a ete redemarre."
