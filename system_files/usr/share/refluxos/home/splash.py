#!/usr/bin/python3
"""RefluxOS loading screen: covers Steam until RefluxOS Home is on screen.

Gamescope draws any window carrying the GAMESCOPE_EXTERNAL_OVERLAY property
above everything else, so this window hides Steam without taking input.
It always closes by itself after a short time, whatever happens.
"""
import ctypes
import ctypes.util
import os
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

RUNTIME = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
PID_FILE = os.path.join(RUNTIME, "refluxos-home.pid")
MAX_SECONDS = 30
BG = (16, 14, 26)


def set_property(window, name, number):
    """Set a whole-number property on one of our windows. True when it worked."""
    x11 = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XInternAtom.restype = ctypes.c_ulong
    x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    x11.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong,
                                    ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                    ctypes.POINTER(ctypes.c_ulong), ctypes.c_int]
    x11.XFlush.argtypes = [ctypes.c_void_p]
    display = x11.XOpenDisplay(None)
    if not display:
        return False
    atom = x11.XInternAtom(display, name, 0)
    value = (ctypes.c_ulong * 1)(number)
    x11.XChangeProperty(display, window, atom, 6, 32, 0, value, 1)  # 6 = CARDINAL
    x11.XFlush(display)
    return True


def mark_as_overlay(window):
    return set_property(window, b"GAMESCOPE_EXTERNAL_OVERLAY", 1)


def main():
    global BG
    accent = (238, 86, 196)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import theme
        colours = theme.current()
        BG, accent = colours["bg"], colours["b"]
    except Exception:
        pass
    pygame.display.init()
    pygame.font.init()
    shot = os.environ.get("REFLUXOS_HOME_SCREENSHOT")
    if shot:
        screen = pygame.display.set_mode((1920, 1080))
    else:
        screen = pygame.display.set_mode((0, 0), pygame.NOFRAME)
        pygame.mouse.set_visible(False)
        try:
            if not mark_as_overlay(pygame.display.get_wm_info()["window"]):
                return
        except Exception as err:
            print("refluxos-splash: %s" % err, flush=True)
            return
    w, h = screen.get_size()
    here = os.path.dirname(os.path.abspath(__file__))
    logo = None
    try:
        logo = pygame.image.load("/usr/share/pixmaps/refluxos-logo.png").convert_alpha()
        size = h // 4
        logo = pygame.transform.smoothscale(logo, (size, size))
    except (pygame.error, FileNotFoundError):
        pass
    font = pygame.font.Font(os.path.join(here, "fonts", "Inter-SemiBold.otf"), h // 18)
    name = font.render("Reflux", True, (245, 242, 250))
    os_part = font.render("OS", True, accent)
    clock = pygame.time.Clock()
    start = time.time()
    limit = MAX_SECONDS
    if "--max" in sys.argv:
        try:
            limit = float(sys.argv[sys.argv.index("--max") + 1])
        except (IndexError, ValueError):
            pass
    home_seen = None
    while True:
        now = time.time()
        pygame.event.pump()
        if os.path.exists(PID_FILE):
            home_seen = home_seen or now
        # Give Home a moment to draw its first frame before uncovering it.
        if (home_seen and now - home_seen > 2.0) or now - start > limit:
            break
        screen.fill(BG)
        cy = h // 2 - h // 12
        if logo:
            screen.blit(logo, ((w - logo.get_width()) // 2, cy - logo.get_height() // 2))
        tx = (w - name.get_width() - os_part.get_width()) // 2
        ty = cy + h // 6
        screen.blit(name, (tx, ty))
        screen.blit(os_part, (tx + name.get_width(), ty))
        # three pulsing dots
        for i in range(3):
            phase = (now * 1.6 - i * 0.25) % 1.0
            glow = 0.35 + 0.65 * max(0.0, 1 - abs(phase - 0.5) * 2)
            color = tuple(int(BG[c] + (accent[c] - BG[c]) * glow) for c in range(3))
            pygame.draw.circle(screen, color, (w // 2 + (i - 1) * (h // 30), ty + h // 7), h // 120)
        pygame.display.flip()
        if shot:
            pygame.image.save(screen, shot)
            break
        clock.tick(30)
    pygame.quit()


if __name__ == "__main__":
    main()
