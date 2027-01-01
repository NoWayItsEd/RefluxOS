"""RefluxOS profiles: the Steam accounts remembered on this PC, and their PINs.

Switching profile means starting Steam as another remembered account. Steam
only reads who to sign in when it starts, so a switch is written down as
"pending", Steam is closed, and the pending switch is applied before Steam
starts again (see /usr/libexec/refluxos/apply-profile).
"""
import hashlib
import json
import os
import re
import shutil

STEAM_ROOT = os.path.expanduser("~/.local/share/Steam")
LOGIN_USERS = os.path.join(STEAM_ROOT, "config", "loginusers.vdf")
REGISTRY = os.path.expanduser("~/.steam/registry.vdf")
AVATARS = os.path.join(STEAM_ROOT, "config", "avatarcache")
CONFIG_DIR = os.path.expanduser("~/.config/refluxos")
PENDING = os.path.join(CONFIG_DIR, "next-account")
PINS = os.path.join(CONFIG_DIR, "profiles.json")


def chosen_flag():
    """Exists once someone picked a profile since the PC was turned on."""
    name = "profile-chosen-%d" % os.getuid()
    if os.access("/run/refluxos", os.W_OK):
        return os.path.join("/run/refluxos", name)
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "refluxos-" + name)


# ---- Valve's text format ----------------------------------------------------

TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])')


def parse_vdf(text):
    """Nested dicts from Valve's text format. Keys keep their order."""
    root = {}
    stack = [root]
    key = None
    for match in TOKEN.finditer(text):
        brace = match.group(2)
        if brace == "{":
            child = {}
            stack[-1][key] = child
            stack.append(child)
            key = None
        elif brace == "}":
            if len(stack) > 1:
                stack.pop()
            key = None
        elif key is None:
            key = match.group(1)
        else:
            stack[-1][key] = match.group(1)
            key = None
    return root


def dump_vdf(data, depth=0):
    tabs = "\t" * depth
    out = []
    for key, value in data.items():
        if isinstance(value, dict):
            out.append('%s"%s"\n%s{\n%s%s}\n' % (tabs, key, tabs, dump_vdf(value, depth + 1), tabs))
        else:
            out.append('%s"%s"\t\t"%s"\n' % (tabs, key, value))
    return "".join(out)


def find_key(data, name):
    """The real spelling of a key, ignoring upper and lower case."""
    for key in data:
        if key.lower() == name.lower():
            return key
    return None


def read_vdf(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return parse_vdf(f.read())


def write_vdf(path, data):
    if os.path.exists(path) and not os.path.exists(path + ".refluxos-backup"):
        shutil.copy2(path, path + ".refluxos-backup")
    tmp = path + ".refluxos-new"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(dump_vdf(data))
    os.replace(tmp, path)


# ---- accounts ---------------------------------------------------------------

def accounts():
    """The Steam accounts remembered here: [{id, account, name, current, avatar}]."""
    try:
        data = read_vdf(LOGIN_USERS)
    except OSError:
        return []
    users = data.get(find_key(data, "users") or "users", {})
    found = []
    for steamid, user in users.items():
        if not isinstance(user, dict):
            continue
        get = lambda name: user.get(find_key(user, name) or name, "")  # noqa: E731
        if not get("AccountName") or get("RememberPassword") == "0":
            continue
        avatar = os.path.join(AVATARS, steamid + ".png")
        found.append({"id": steamid, "account": get("AccountName"),
                      "name": (get("PersonaName") or get("AccountName")).replace('\\"', '"'),
                      "current": get("MostRecent") == "1",
                      "avatar": avatar if os.path.exists(avatar) else None})
    return found


def request_switch(account):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(PENDING, "w") as f:
        f.write(account)


def pending():
    try:
        with open(PENDING) as f:
            return f.read().strip()
    except OSError:
        return ""


def clear_pending():
    try:
        os.remove(PENDING)
    except OSError:
        pass


def apply_pending():
    """Make Steam sign in as the pending account. Only safe while Steam is closed."""
    account = pending()
    if not account:
        return False
    clear_pending()
    data = read_vdf(LOGIN_USERS)
    users = data.get(find_key(data, "users") or "users", {})
    names = [u.get(find_key(u, "AccountName") or "AccountName") for u in users.values()
             if isinstance(u, dict)]
    if account not in names:
        return False
    for user in users.values():
        if not isinstance(user, dict):
            continue
        mine = user.get(find_key(user, "AccountName") or "AccountName") == account
        user[find_key(user, "MostRecent") or "MostRecent"] = "1" if mine else "0"
        if mine:
            user[find_key(user, "AllowAutoLogin") or "AllowAutoLogin"] = "1"
    write_vdf(LOGIN_USERS, data)
    try:
        registry = read_vdf(REGISTRY)
        node = registry
        for name in ("Registry", "HKCU", "Software", "Valve", "Steam"):
            key = find_key(node, name) or name
            if not isinstance(node.get(key), dict):
                node[key] = {}
            node = node[key]
        node[find_key(node, "AutoLoginUser") or "AutoLoginUser"] = account
        write_vdf(REGISTRY, registry)
    except OSError:
        pass
    return True


# ---- PINs -------------------------------------------------------------------

def _pins():
    try:
        with open(PINS) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _hash(steamid, pin):
    return hashlib.sha256(("refluxos:%s:%s" % (steamid, pin)).encode()).hexdigest()


def has_pin(steamid):
    return steamid in _pins()


def check_pin(steamid, pin):
    return _pins().get(steamid) == _hash(steamid, pin)


def set_pin(steamid, pin):
    """Set a profile's PIN, or remove it with an empty one."""
    pins = _pins()
    if pin:
        pins[steamid] = _hash(steamid, pin)
    else:
        pins.pop(steamid, None)
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(PINS, "w") as f:
        json.dump(pins, f)
    os.chmod(PINS, 0o600)


if __name__ == "__main__":
    print("switched" if apply_pending() else "nothing to do")
