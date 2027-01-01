#!/usr/bin/python3
"""The RefluxOS menu shown by the Xbox button, drawn on top of everything.

Gets its input from the guide-button service on stdin (u, d, a, b) because it
never has keyboard focus. Prints the chosen item's number, or -1.
"""
import os
import selectors
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import splash  # noqa: E402  (for mark_as_overlay)

BG = (16, 14, 26)
CARD = (34, 30, 52)
PURPLE = (150, 84, 255)
PINK = (238, 86, 196)
WHITE = (245, 242, 250)
MUTED = (160, 152, 180)
IDLE_SECONDS = 20


def main():
    shot = os.environ.get("REFLUXOS_HOME_SCREENSHOT")
    pygame.display.init()
    pygame.font.init()
    items = sys.argv[1:]
    if not items and not shot:
        # Started ahead of time so the menu appears at once: everything slow is
        # loaded, and the window opens when the item list arrives on stdin.
        line = sys.stdin.buffer.readline().decode("utf-8", "ignore").strip()
        if not line:
            return
        items = line.split("|")
    items = items or ["Resume"]
    if shot:
        screen = pygame.display.set_mode((1920, 1080))
    else:
        screen = pygame.display.set_mode((0, 0), pygame.NOFRAME)
        pygame.mouse.set_visible(False)
        try:
            if not splash.mark_as_overlay(pygame.display.get_wm_info()["window"]):
                print(-1)
                return
        except Exception:
            print(-1)
            return
    w, h = screen.get_size()
    u = h / 1080.0
    bold = os.path.join(HERE, "fonts", "Inter-SemiBold.otf")
    f_title = pygame.font.Font(bold, int(44 * u))
    f_item = pygame.font.Font(bold, int(36 * u))
    f_hint = pygame.font.Font(os.path.join(HERE, "fonts", "Inter-Regular.otf"), int(24 * u))
    logo = None
    try:
        logo = pygame.image.load("/usr/share/pixmaps/refluxos-logo.png").convert_alpha()
        logo = pygame.transform.smoothscale(logo, (int(64 * u), int(64 * u)))
    except (pygame.error, FileNotFoundError):
        pass

    selector = selectors.DefaultSelector()
    if not shot:
        os.set_blocking(sys.stdin.fileno(), False)
        selector.register(sys.stdin.fileno(), selectors.EVENT_READ)
    focus, choice, last_input = 0, None, time.time()
    clock = pygame.time.Clock()
    dirty = True
    while choice is None:
        pygame.event.pump()
        if not shot:
            for _ in selector.select(timeout=0):
                try:
                    data = os.read(sys.stdin.fileno(), 256)
                except BlockingIOError:
                    data = b"x"
                if not data:          # the service went away
                    choice = -1
                for char in data.decode("ascii", "ignore"):
                    last_input = time.time()
                    dirty = True
                    if char == "u":
                        focus = (focus - 1) % len(items)
                    elif char == "d":
                        focus = (focus + 1) % len(items)
                    elif char == "a":
                        choice = focus
                    elif char == "b":
                        choice = -1
            if time.time() - last_input > IDLE_SECONDS:
                choice = -1
        if dirty:
            screen.fill(BG)
            pw, row = int(680 * u), int(84 * u)
            ph = int(150 * u) + row * len(items) + int(70 * u)
            panel = pygame.Rect((w - pw) // 2, (h - ph) // 2, pw, ph)
            pygame.draw.rect(screen, CARD, panel, border_radius=int(28 * u))
            x = panel.x + int(40 * u)
            y = panel.y + int(40 * u)
            if logo:
                screen.blit(logo, (x, y))
                x += int(84 * u)
            name = f_title.render("Reflux", True, WHITE)
            screen.blit(name, (x, y + int(6 * u)))
            screen.blit(f_title.render("OS", True, PINK), (x + name.get_width(), y + int(6 * u)))
            y = panel.y + int(140 * u)
            for i, label in enumerate(items):
                rect = pygame.Rect(panel.x + int(28 * u), y + i * row, pw - int(56 * u), row - int(12 * u))
                if i == focus:
                    strip = pygame.Surface((2, 1))
                    strip.set_at((0, 0), PURPLE)
                    strip.set_at((1, 0), PINK)
                    bar = pygame.transform.smoothscale(strip, rect.size).convert_alpha()
                    mask = pygame.Surface(rect.size, pygame.SRCALPHA)
                    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=int(16 * u))
                    bar.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                    screen.blit(bar, rect)
                text = f_item.render(label, True, WHITE if i == focus else MUTED)
                screen.blit(text, (rect.x + int(24 * u), rect.centery - text.get_height() // 2))
            hint = f_hint.render("A  Select     B  Close     Hold Xbox button: Steam", True, MUTED)
            screen.blit(hint, (panel.centerx - hint.get_width() // 2, panel.bottom - int(54 * u)))
            pygame.display.flip()
            dirty = False
        if shot:
            pygame.image.save(screen, shot)
            return
        clock.tick(60)
    pygame.quit()
    print(choice)


if __name__ == "__main__":
    main()
