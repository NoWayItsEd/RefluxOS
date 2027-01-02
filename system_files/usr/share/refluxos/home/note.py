#!/usr/bin/python3
"""A short note shown over whatever is on screen, a running game included.

usage: note.py SECONDS "first line" ["second line"]
"""
import os
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import splash  # noqa: E402
import theme  # noqa: E402


def main():
    try:
        seconds = float(sys.argv[1])
    except (IndexError, ValueError):
        seconds = 5
    lines = sys.argv[2:4] or ["RefluxOS"]
    colours = theme.current()
    pygame.display.init()
    pygame.font.init()
    shot = os.environ.get("REFLUXOS_HOME_SCREENSHOT")
    if shot:
        screen = pygame.display.set_mode((1920, 1080))
    else:
        screen = pygame.display.set_mode((0, 0), pygame.NOFRAME)
        pygame.mouse.set_visible(False)
        try:
            window = pygame.display.get_wm_info()["window"]
            if not splash.mark_as_overlay(window):
                return
            # Let the game show through a little, where gamescope supports it.
            splash.set_property(window, b"_NET_WM_WINDOW_OPACITY", int(0xFFFFFFFF * 0.86))
        except Exception as err:
            print("refluxos-note: %s" % err, flush=True)
            return
    w, h = screen.get_size()
    here = os.path.dirname(os.path.abspath(__file__))
    big = pygame.font.Font(os.path.join(here, "fonts", "Inter-SemiBold.otf"), h // 20)
    small = pygame.font.Font(os.path.join(here, "fonts", "Inter-Regular.otf"), h // 32)
    clock = pygame.time.Clock()
    start = time.time()
    while time.time() - start < seconds:
        pygame.event.pump()
        screen.fill(colours["bg"])
        box = pygame.Rect(0, 0, int(w * 0.62), int(h * 0.3))
        box.center = (w // 2, h // 2)
        pygame.draw.rect(screen, colours["card"], box, border_radius=h // 36)
        pygame.draw.rect(screen, colours["b"], (box.x, box.y, h // 90, box.h),
                         border_top_left_radius=h // 36, border_bottom_left_radius=h // 36)
        title = big.render(lines[0][:44], True, (245, 242, 250))
        y = box.centery - title.get_height() // 2 - (h // 40 if len(lines) > 1 else 0)
        screen.blit(title, (box.centerx - title.get_width() // 2, y))
        if len(lines) > 1:
            more = small.render(lines[1][:70], True, (190, 184, 206))
            screen.blit(more, (box.centerx - more.get_width() // 2, y + title.get_height() + h // 60))
        pygame.display.flip()
        if shot:
            pygame.image.save(screen, shot)
            break
        clock.tick(20)
    pygame.quit()


if __name__ == "__main__":
    main()
