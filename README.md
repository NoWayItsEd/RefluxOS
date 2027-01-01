# RefluxOS

A console-style gaming OS for a living-room PC, built on [Bazzite](https://bazzite.gg).


## What it does

- Starts straight into the controller menu (Steam Gaming Mode), with no desktop in the way.
- Includes the Nvidia driver, Steam and Xbox controller support from Bazzite.
- Keeps the desktop for the owner: switching to it asks for the owner password,
  and goes back to the console menu without it.
- Adds YouTube, Netflix, Prime Video and Disney+ to the menu the first time
  each person signs in to Steam.
- Shows the RefluxOS logo and startup animation in place of Bazzite's.
- Updates itself, and can be rolled back to the previous version from the boot menu.

## How it is built

GitHub builds the OS image every day from the files here and publishes it to
`ghcr.io/nowayitsed/console-os`. Installed PCs update from there.

| File | What it is for |
|---|---|
| `Containerfile` | Picks the Bazzite base image |
| `build_files/build.sh` | The changes made on top of Bazzite |
| `system_files/` | Files copied onto the system as they are |
| `disk_config/iso.toml` | Settings for the installer USB image |
| `.github/workflows/` | The automatic builds |

## Installing

1. Install [Bazzite](https://bazzite.gg) from its own installer USB. Choose Desktop,
   Nvidia (GTX 16xx or RTX series), KDE, and Steam Gaming Mode.
2. On first start, switch to the desktop (Steam button > Power > Switch to Desktop),
   open the Terminal app and run:

   ```
   sudo bootc switch ghcr.io/nowayitsed/console-os:latest
   ```

3. Restart. The PC now runs RefluxOS and updates from this repository.

A RefluxOS installer USB of its own is not available yet: the standard image
builder does not recognise Bazzite-based systems ("Build disk images" fails).

## Turning the desktop lock off

```
sudo touch /etc/refluxos/desktop-unlocked
```

Based on the [Universal Blue image template](https://github.com/ublue-os/image-template).
