#!/bin/bash
# Turns the Bazzite base image into Console OS. Runs once, when GitHub builds the image.
set -ouex pipefail

# Copy everything in system_files/ onto the system.
cp -avf "/ctx/system_files"/. /
chmod 0755 /usr/libexec/console-os/*

# The name shown in system information. NAME and ID stay as they are,
# because Bazzite's own tools look for them.
sed -i 's/^PRETTY_NAME=.*/PRETTY_NAME="Console OS"/' /usr/lib/os-release

# Adds the streaming apps to the console menu the first time each person signs in.
systemctl --global enable console-os-first-run.service
