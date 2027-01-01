#!/bin/bash
# Turns the Bazzite base image into RefluxOS. Runs once, when GitHub builds the image.
set -ouex pipefail

# Copy everything in system_files/ onto the system. This includes the boot logo.
cp -avf "/ctx/system_files"/. /
chmod 0755 /usr/libexec/refluxos/*

# The name shown in system information, and its color in the terminal.
# NAME and ID stay as they are, because Bazzite's own tools look for them.
sed -i -e 's/^PRETTY_NAME=.*/PRETTY_NAME="RefluxOS"/' \
       -e 's/^ANSI_COLOR=.*/ANSI_COLOR="0;38;2;224;86;196"/' /usr/lib/os-release

# Adds the streaming apps to the console menu the first time each person signs in.
systemctl --global enable refluxos-first-run.service

# The boot logo lives inside the early-boot image, so that has to be rebuilt.
# This is the same command Bazzite uses for its own builds.
KERNELS=(/usr/lib/modules/*/initramfs.img)
if (( ${#KERNELS[@]} != 1 )) || [[ ! -f "${KERNELS[0]}" ]]; then
    echo "Expected exactly one kernel, found: ${KERNELS[*]}" >&2
    exit 1
fi
INITRAMFS="${KERNELS[0]}"
KERNEL_VERSION="$(basename "$(dirname "${INITRAMFS}")")"
DRACUT_NO_XATTR=1 /usr/bin/dracut \
    --no-hostonly \
    --kver "${KERNEL_VERSION}" \
    --reproducible \
    --add fido2 \
    -f "${INITRAMFS}"
chmod 0600 "${INITRAMFS}"
