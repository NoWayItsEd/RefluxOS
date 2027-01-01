# RefluxOS installer.
# Added to a Fedora network-install disc by .github/workflows/build-installer.yml.
# The installer still asks for language, disk and user; this file only tells
# it what to install: the RefluxOS image, downloaded during installation.
ostreecontainer --url=ghcr.io/nowayitsed/console-os:latest --transport=registry --no-signature-verification

%post --erroronfail
# Keep following the same image for updates.
bootc switch --mutate-in-place --transport registry ghcr.io/nowayitsed/console-os:latest
%end

%post
# With Secure Boot on, the Nvidia driver needs this key enrolled. The next
# start shows a blue "MOK" screen: Enroll MOK, Continue, Yes, password
# "universalblue", Reboot.
for key in /etc/pki/akmods/certs/akmods-ublue.der /usr/share/ublue-os/sb_pubkey.der; do
    if [ -f "$key" ]; then
        mokutil --timeout -1 || :
        printf 'universalblue\nuniversalblue\n' | mokutil --import "$key" || :
        break
    fi
done
%end
