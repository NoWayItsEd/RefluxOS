"""A virtual mouse and keyboard driven by the gamepad.

Streaming websites are built for a mouse, and YouTube's TV page only listens
to a keyboard. While a streaming app is open, RefluxOS Home turns controller
input into pointer movement, clicks and a few keys through /dev/uinput.
"""
import fcntl
import os
import struct
import time

EV_SYN, EV_KEY, EV_REL = 0, 1, 2
REL_X, REL_Y, REL_WHEEL = 0, 1, 8
BTN_LEFT, BTN_RIGHT = 0x110, 0x111
KEY_ESC, KEY_BACKSPACE, KEY_ENTER, KEY_LEFTALT, KEY_SPACE, KEY_F = 1, 14, 28, 56, 57, 33
KEY_UP, KEY_LEFT, KEY_RIGHT, KEY_DOWN = 103, 105, 106, 108
KEYS = [BTN_LEFT, BTN_RIGHT, KEY_ESC, KEY_BACKSPACE, KEY_ENTER, KEY_LEFTALT,
        KEY_SPACE, KEY_F, KEY_UP, KEY_LEFT, KEY_RIGHT, KEY_DOWN]

UI_SET_EVBIT, UI_SET_KEYBIT, UI_SET_RELBIT = 0x40045564, 0x40045565, 0x40045566
UI_DEV_SETUP, UI_DEV_CREATE, UI_DEV_DESTROY = 0x405C5503, 0x5501, 0x5502


class VirtualInput:
    def __init__(self):
        self.fd = None
        try:
            fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
            for ev in (EV_KEY, EV_REL):
                fcntl.ioctl(fd, UI_SET_EVBIT, ev)
            for key in KEYS:
                fcntl.ioctl(fd, UI_SET_KEYBIT, key)
            for rel in (REL_X, REL_Y, REL_WHEEL):
                fcntl.ioctl(fd, UI_SET_RELBIT, rel)
            name = b"RefluxOS Controller Pointer"
            setup = struct.pack("<HHHH80sI", 0x06, 0x1209, 0x5246, 1, name, 0)
            fcntl.ioctl(fd, UI_DEV_SETUP, setup)
            fcntl.ioctl(fd, UI_DEV_CREATE)
            self.fd = fd
        except OSError as err:
            print("refluxos-home: no virtual pointer (%s)" % err, flush=True)

    @property
    def ok(self):
        return self.fd is not None

    def _emit(self, kind, code, value):
        if self.fd is None:
            return
        now = time.time()
        try:
            os.write(self.fd, struct.pack("llHHi", int(now), int(now % 1 * 1e6),
                                          kind, code, value))
        except OSError:
            pass

    def sync(self):
        self._emit(EV_SYN, 0, 0)

    def move(self, dx, dy):
        if dx:
            self._emit(EV_REL, REL_X, dx)
        if dy:
            self._emit(EV_REL, REL_Y, dy)
        if dx or dy:
            self.sync()

    def wheel(self, amount):
        if amount:
            self._emit(EV_REL, REL_WHEEL, amount)
            self.sync()

    def key(self, code, down):
        self._emit(EV_KEY, code, 1 if down else 0)
        self.sync()

    def tap(self, *codes):
        for code in codes:
            self.key(code, True)
        for code in reversed(codes):
            self.key(code, False)

    def close(self):
        if self.fd is not None:
            try:
                fcntl.ioctl(self.fd, UI_DEV_DESTROY)
            except OSError:
                pass
            os.close(self.fd)
            self.fd = None
