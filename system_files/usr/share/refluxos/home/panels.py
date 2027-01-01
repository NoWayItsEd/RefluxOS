"""The Update and Settings panels of RefluxOS Home."""
import os
import re
import subprocess
import time

UPDATE_REQUEST = "/run/refluxos/update-request"
UPDATE_STATUS = "/run/refluxos/update-status"


def run(args, timeout=4):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


# ---- update ----------------------------------------------------------------

class UpdatePanel:
    title = "Update"

    def __init__(self):
        self.started = time.time()
        self.asked = False
        try:
            os.remove(UPDATE_STATUS)
        except OSError:
            pass
        try:
            open(UPDATE_REQUEST, "w").close()
            self.asked = True
        except OSError:
            pass

    def status(self):
        if not self.asked:
            return "failed"
        try:
            with open(UPDATE_STATUS) as f:
                return f.read().strip() or "checking"
        except OSError:
            # No answer at all after a while means the update service is missing.
            return "checking" if time.time() - self.started < 20 else "failed"

    def lines(self):
        status = self.status()
        waited = int(time.time() - self.started)
        clock = "%d:%02d" % (waited // 60, waited % 60)
        if status == "checking":
            return ["Checking and downloading…  " + clock,
                    "A big update can take a while.",
                    "You can press B and keep playing."], "B  Hide"
        if status == "ready":
            return ["The update is downloaded.", "Restart to finish installing it."], \
                "A  Restart now        B  Later"
        if status == "uptodate":
            return ["RefluxOS is up to date."], "B  Close"
        return ["The update did not work.", "Check the internet connection and try again."], \
            "B  Close"

    def select(self):
        if self.status() == "ready":
            subprocess.Popen(["systemctl", "reboot"])
        return True      # keep the panel open

    def move(self, dx, dy):
        pass

    animated = True


# ---- settings --------------------------------------------------------------

def get_volume():
    match = re.search(r"([0-9.]+)", run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]))
    return int(round(float(match.group(1)) * 100)) if match else None


def list_outputs():
    """[(name, label)] of sound outputs, and the current one's name."""
    outputs = []
    name = None
    for line in run(["pactl", "list", "sinks"]).splitlines():
        line = line.strip()
        if line.startswith("Name:"):
            name = line.split(":", 1)[1].strip()
        elif line.startswith("Description:") and name:
            outputs.append((name, line.split(":", 1)[1].strip()))
            name = None
    return outputs, run(["pactl", "get-default-sink"]).strip()


class SettingsPanel:
    title = "Settings"
    animated = False

    def __init__(self, home):
        self.home = home
        self.focus = 0
        self.refresh()

    def refresh(self):
        self.volume = get_volume()
        self.outputs, self.current = list_outputs()

    def rows(self):
        rows = []
        if self.volume is not None:
            rows.append(("volume", "Volume", "◀  %d%%  ▶" % self.volume))
        if self.outputs:
            label = dict(self.outputs).get(self.current, "Default")
            rows.append(("output", "Sound output", label[:34]))
        rows.append(("steam", "Wi-Fi, Bluetooth and more", "Open Steam settings"))
        return rows

    def lines(self):
        return self.rows(), "A  Change        B  Back"

    def move(self, dx, dy):
        rows = self.rows()
        if dy:
            self.focus = max(0, min(len(rows) - 1, self.focus + dy))
        if dx and rows[self.focus][0] == "volume":
            run(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@",
                 "5%+" if dx > 0 else "5%-"])
            self.volume = get_volume()
        elif dx and rows[self.focus][0] == "output":
            self.next_output(dx)

    def next_output(self, step=1):
        if not self.outputs:
            return
        names = [name for name, _ in self.outputs]
        index = names.index(self.current) if self.current in names else 0
        self.current = names[(index + step) % len(names)]
        run(["pactl", "set-default-sink", self.current])
        self.volume = get_volume()

    def select(self):
        kind = self.rows()[self.focus][0]
        if kind == "output":
            self.next_output()
        elif kind == "steam":
            self.home.open_steam("steam://open/settings")
            return False
        return True
