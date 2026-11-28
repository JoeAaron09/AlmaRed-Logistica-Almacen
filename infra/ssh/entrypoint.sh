#!/bin/sh
set -eu
mkdir -p /hostkeys /home/ops/.ssh /run/sshd
if [ ! -f /hostkeys/ssh_host_ed25519_key ]; then
    ssh-keygen -q -t ed25519 -f /hostkeys/ssh_host_ed25519_key -N ''
fi
cp /run/secrets/ssh_authorized_keys /home/ops/.ssh/authorized_keys
chown -R ops:ops /home/ops/.ssh
chmod 700 /home/ops/.ssh
chmod 600 /home/ops/.ssh/authorized_keys /hostkeys/ssh_host_ed25519_key
exec /usr/sbin/sshd -D -e
