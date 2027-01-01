#!/bin/bash
# Turns the Bazzite base image into RefluxOS. Runs once, when GitHub builds the image.
set -ouex pipefail

# Copy everything in system_files/ onto the system. This includes the boot logo.
cp -avf "/ctx/system_files"/. /
chmod 0755 /usr/libexec/refluxos/* /usr/bin/refluxos-power-button

# The name shown in system information, the boot menu and on the network.
# NAME and ID stay as they are, because Bazzite's own tools look for them.
sed -i -e 's/^PRETTY_NAME=.*/PRETTY_NAME="RefluxOS"/' \
       -e 's/^ANSI_COLOR=.*/ANSI_COLOR="0;38;2;224;86;196"/' \
       -e 's/^DEFAULT_HOSTNAME=.*/DEFAULT_HOSTNAME="refluxos"/' \
       -e 's/^BOOTLOADER_NAME="Bazzite/BOOTLOADER_NAME="RefluxOS/' /usr/lib/os-release
if [[ -e /etc/system-release ]]; then
    sed -i --follow-symlinks 's/^Bazzite/RefluxOS/' /etc/system-release
fi

# Startup and sleep animations. To change them, replace the two files in
# system_files/usr/share/refluxos/animations/ (startup.webm and sleep.webm).
ANIMATIONS=/usr/share/refluxos/animations
install -Dm0644 "${ANIMATIONS}/startup.webm" /usr/share/ublue-os/bazzite/bazzite.webm
install -Dm0644 "${ANIMATIONS}/startup.webm" /usr/share/ublue-os/bazzite/bazzite-oled.webm
install -Dm0644 "${ANIMATIONS}/sleep.webm" /usr/share/ublue-os/bazzite/bazzite-suspend.webm
install -Dm0644 "${ANIMATIONS}/sleep.webm" /usr/share/ublue-os/bazzite/bazzite-suspend-oled.webm

# Adds the streaming apps to the console menu the first time each person signs in.
systemctl --global enable refluxos-first-run.service
systemctl --global enable refluxos-animations.service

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
