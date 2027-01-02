"""Which app gamescope shows right now.

Gamescope keeps the Steam id of the app in front in the GAMESCOPE_FOCUSED_APP
property of its root window (769 is Steam's own interface). `xprop -spy`
prints that property every time it changes; a thread keeps the last value.
"""
import os
import re
import subprocess
import threading
import time

STEAM_UI = 769


class FocusWatcher:
    def __init__(self, env=None):
        self.env = env
        self.app = None          # id of the app in front; None when unknown
        self.changed_at = 0
        self.works = False       # True once xprop reported a value
        self.process = None
        self.started_at = 0
        self.start()

    def start(self):
        self.started_at = time.time()
        try:
            self.process = subprocess.Popen(
                ["xprop", "-spy", "-root", "GAMESCOPE_FOCUSED_APP"], env=self.env,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True)
        except OSError:
            self.process = None
            return
        threading.Thread(target=self.read, args=(self.process,), daemon=True).start()

    def read(self, process):
        for line in process.stdout:
            match = re.search(r"=\s*(\d+)", line)
            self.app = int(match.group(1)) if match else None
            self.changed_at = time.time()
            if match:
                self.works = True
        if process is self.process:
            self.app = None

    def alive(self):
        """Restart xprop when it ended (for example with the session), at most every 5 s."""
        if self.process is not None and self.process.poll() is None:
            return True
        if time.time() - self.started_at > 5:
            self.start()
        return False

    def game_in_front(self):
        self.alive()
        return self.app not in (None, 0, STEAM_UI)

    def stop(self):
        if self.process is not None:
            try:
                self.process.terminate()
            except OSError:
                pass


def game_running(appid):
    """True when Steam has started this game: one of our processes carries its id.

    Steam starts games through "reaper SteamLaunch AppId=<id>" and gives every
    process of the game SteamAppId=<id>."""
    in_command = ("AppId=%s" % appid).encode()
    in_env = (b"SteamAppId=" + str(appid).encode(), b"SteamGameId=" + str(appid).encode())
    me = os.getuid()
    try:
        pids = [name for name in os.listdir("/proc") if name.isdigit()]
    except OSError:
        return False
    for pid in pids:
        base = "/proc/" + pid
        try:
            if os.stat(base).st_uid != me:
                continue
            with open(base + "/cmdline", "rb") as f:
                if in_command in f.read().split(b"\0"):
                    return True
            with open(base + "/environ", "rb") as f:
                env = f.read().split(b"\0")
            if any(item in env for item in in_env):
                return True
        except OSError:
            continue
    return False
