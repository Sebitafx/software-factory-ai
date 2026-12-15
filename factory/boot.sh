#!/bin/bash
set -eu
cat >/etc/systemd/system/sf-hour.service <<'SERVICE'
[Unit]
Description=Stop the classroom EC2 instance
[Service]
Type=oneshot
ExecStart=/usr/bin/systemctl --no-block poweroff
SERVICE
cat >/etc/systemd/system/sf-hour.timer <<'TIMER'
[Unit]
Description=One hour from boot
[Timer]
OnBootSec=60min
AccuracySec=1s
Unit=sf-hour.service
[Install]
WantedBy=timers.target
TIMER
systemctl daemon-reload
systemctl enable --now sf-hour.timer
