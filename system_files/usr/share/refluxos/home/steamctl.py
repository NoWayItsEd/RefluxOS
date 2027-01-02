"""Runs Steam from the outside, so RefluxOS Home needs Steam's own screens less.

Steam's interface is a web page inside Steam. With the file
~/.local/share/Steam/.cef-enable-remote-debugging in place, Steam opens a
developer port on this PC (8080) through which that page can be given
commands; the Decky Loader add-on works the same way. Everything here fails
quietly (returns None or False), and callers then fall back to asking Steam
to show its own screen.

On unless ~/.config/refluxos/home.json has "steam_channel": false. The port is
closed to the network by refluxos-steam-port.service.
"""
import base64
import json
import os
import socket
import struct
import urllib.request

STEAM_ROOT = os.path.expanduser("~/.local/share/Steam")
FLAG = os.path.join(STEAM_ROOT, ".cef-enable-remote-debugging")
CONFIG = os.path.expanduser("~/.config/refluxos/home.json")
PORT = 8080
# Names Steam has given the page that holds its client functions.
PAGES = ("SharedJSContext", "Steam Shared Context presented by Valve™", "Steam", "SP")


def wanted():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f).get("steam_channel") is not False
    except (OSError, ValueError, AttributeError):
        return True


def prepare():
    """Put the switch file where Steam looks for it when it starts, or take it
    away when the channel is not wanted. Run before Steam starts."""
    try:
        if wanted():
            if os.path.isdir(STEAM_ROOT) and not os.path.exists(FLAG):
                open(FLAG, "w").close()
        elif os.path.exists(FLAG) and os.path.exists(FLAG + ".refluxos"):
            os.remove(FLAG)
            os.remove(FLAG + ".refluxos")
            return
        if wanted() and os.path.exists(FLAG):
            open(FLAG + ".refluxos", "w").close()      # marks the file as ours to remove later
    except OSError:
        pass


def _page_address():
    with urllib.request.urlopen("http://127.0.0.1:%d/json" % PORT, timeout=3) as response:
        pages = json.load(response)
    for name in PAGES:
        for page in pages:
            if page.get("title") == name and page.get("webSocketDebuggerUrl"):
                return page["webSocketDebuggerUrl"]
    return None


class _Socket:
    """Just enough of the WebSocket protocol to send one command and read its answer."""

    def __init__(self, address, timeout=10):
        rest = address.split("://", 1)[1]
        host, path = rest.split("/", 1)
        name, _, port = host.partition(":")
        self.sock = socket.create_connection((name, int(port or 80)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(("GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\n"
                           "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
                           "Sec-WebSocket-Version: 13\r\n\r\n" % (path, host, key)).encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(1)
            if not chunk:
                raise OSError("closed during handshake")
            head += chunk
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise OSError("not a WebSocket: %r" % head[:60])

    def _read(self, count):
        data = b""
        while len(data) < count:
            chunk = self.sock.recv(count - len(data))
            if not chunk:
                raise OSError("closed")
            data += chunk
        return data

    def send(self, text):
        data = text.encode()
        head = b"\x81"
        if len(data) < 126:
            head += bytes([0x80 | len(data)])
        elif len(data) < 65536:
            head += bytes([0x80 | 126]) + struct.pack(">H", len(data))
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", len(data))
        mask = os.urandom(4)
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def receive(self):
        """The next whole text message."""
        message = b""
        while True:
            first, second = self._read(2)
            length = second & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if second & 0x80 else None
            data = self._read(length)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            opcode = first & 0x0F
            if opcode == 8:
                raise OSError("closed by Steam")
            if opcode in (9, 10):
                continue                      # ping, pong
            message += data
            if first & 0x80:
                return message.decode("utf-8", "replace")

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def run(script, timeout=12):
    """Run JavaScript in Steam's page and return its value, or None on any failure.
    The script should end in a value that JSON can carry."""
    connection = None
    try:
        address = _page_address()
        if not address:
            return None
        connection = _Socket(address, timeout)
        connection.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {
            "expression": script, "awaitPromise": True, "returnByValue": True}}))
        while True:
            answer = json.loads(connection.receive())
            if answer.get("id") == 1:
                result = answer.get("result", {})
                if "exceptionDetails" in result:
                    return None
                return result.get("result", {}).get("value")
    except Exception:
        return None
    finally:
        if connection:
            connection.close()


def available():
    """True when the channel answers and Steam's client functions are there."""
    return wanted() and run("typeof SteamClient === 'object' && !!SteamClient.Installs") is True


def install(appid):
    """Start downloading a game to the default drive, without Steam's question."""
    return run("""(async () => {
        SteamClient.Installs.OpenInstallWizard([%d]);
        await new Promise(done => setTimeout(done, 1500));
        SteamClient.Installs.ContinueInstall();
        return true;
    })()""" % int(appid), timeout=15) is True


def uninstall(appid):
    """Remove a game without Steam's question. Ask the person first."""
    return run("(SteamClient.Installs.OpenUninstallWizard([%d], true), true)" % int(appid)) is True


def library():
    """Every game of the signed-in account as Steam itself sees it:
    [{appid, name, installed, rating}] with rating 3 Verified, 2 Playable,
    1 Unsupported, 0 Unknown. None when Steam's page does not offer it."""
    found = run("""(() => {
        const apps = (typeof appStore === 'object' && appStore.allApps) || [];
        const games = [];
        for (const app of apps) {
            if (app.app_type !== 1) continue;
            games.push({appid: String(app.appid), name: String(app.display_name || ''),
                        installed: !!app.installed,
                        rating: Number(app.steam_deck_compat_category || 0)});
        }
        return JSON.stringify(games);
    })()""")
    try:
        games = json.loads(found)
    except (TypeError, ValueError):
        return None
    games = [g for g in games if isinstance(g, dict) and g.get("appid") and g.get("name")]
    return games or None


def friends():
    """Friends with what they are doing: [{id, name, rank, text}], rank 0 playing,
    1 online, 2 offline. None when Steam's page does not offer it."""
    found = run("""(() => {
        const list = (typeof friendStore === 'object' && friendStore.allFriends) || [];
        const out = [];
        for (const friend of list) {
            const persona = friend.persona || friend.m_persona || {};
            let game = '';
            try { game = persona.GetCurrentGameName ? persona.GetCurrentGameName() : ''; } catch (e) {}
            let id = '';
            try { id = friend.steamid64 || friend.steamid.ConvertTo64BitString(); } catch (e) {}
            out.push({id: String(id), name: String(persona.m_strPlayerName || friend.display_name || ''),
                      state: Number(persona.m_ePersonaState || 0),
                      playing: !!(persona.m_gameid && persona.m_gameid !== '0'), game: String(game || '')});
        }
        return JSON.stringify(out);
    })()""")
    try:
        people = json.loads(found)
    except (TypeError, ValueError):
        return None
    out = []
    for person in people:
        if not isinstance(person, dict) or not person.get("name") or not person.get("id"):
            continue
        if person.get("playing"):
            rank, text = 0, ("Playing " + person["game"])[:34] if person.get("game") else "In a game"
        elif person.get("state"):
            rank, text = 1, "Online"
        else:
            rank, text = 2, "Offline"
        out.append({"id": person["id"], "name": person["name"], "rank": rank, "text": text})
    return out or None


def open_to_network():
    """True when the developer port also answers on this PC's network address,
    which would let other devices at home control Steam."""
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("10.255.255.255", 1))
        address = probe.getsockname()[0]
        probe.close()
        if address.startswith("127."):
            return False
        socket.create_connection((address, PORT), timeout=1).close()
        return True
    except OSError:
        return False


if __name__ == "__main__":
    prepare()
