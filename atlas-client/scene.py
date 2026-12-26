"""Full-screen launch animation (terminal art, shared by both apps)."""
import math
import random
import time

from rich.text import Text
from textual.screen import ModalScreen
from textual.widgets import Static

import protocol

DIGITS = {
    "0": ["█████", "█   █", "█   █", "█   █", "█████"], "1": ["  ██ ", "   █ ", "   █ ", "   █ ", "  ███"],
    "2": ["█████", "    █", "█████", "█    ", "█████"], "3": ["█████", "    █", " ████", "    █", "█████"],
    "4": ["█   █", "█   █", "█████", "    █", "    █"], "5": ["█████", "█    ", "█████", "    █", "█████"],
    "6": ["█████", "█    ", "█████", "█   █", "█████"], "7": ["█████", "    █", "   █ ", "  █  ", "  █  "],
    "8": ["█████", "█   █", "█████", "█   █", "█████"], "9": ["█████", "█   █", "█████", "    █", "█████"],
}
ROCKET = ["    ▲    ", "   ╱ ╲   ", "  │ ☢ │  ", "  │   │  ", "  │ A │  ", " ╱│___│╲ ", "╱_┘ ‖ └_╲"]
FLAMES = ["(((|)))", " )|||( ", " (\\|/) ", "  )|(  ", "   V   "]
EXPLOSION_COLORS = ["bold bright_white", "bold bright_yellow", "bold yellow", "bold dark_orange", "bold red"]


class Canvas:
    def __init__(self, width: int, height: int):
        self.w, self.h = max(width, 20), max(height, 10)
        self.cells = [[(" ", "")] * self.w for _ in range(self.h)]

    def put(self, x: int, y: int, text: str, style: str = "", solid: bool = False):
        for i, char in enumerate(text):
            if 0 <= y < self.h and 0 <= x + i < self.w and (solid or char != " "):
                self.cells[y][x + i] = (char, style)

    def center(self, y: int, text: str, style: str = ""):
        self.put((self.w - len(text)) // 2, y, text, style, solid=True)

    def render(self) -> Text:
        out = Text(no_wrap=True, overflow="crop")
        for y, row in enumerate(self.cells):
            run, current = "", row[0][1]
            for char, style in row:
                if style != current:
                    out.append(run, current)
                    run, current = "", style
                run += char
            out.append(run, current)
            if y < self.h - 1:
                out.append("\n")
        return out


def rocket(c: Canvas, x: int, y: int, flame: int, frame: int):
    for i, line in enumerate(ROCKET):
        c.put(x - 4, y + i, line, "bold white")
    for i in range(flame):
        line = FLAMES[min(i * len(FLAMES) // max(flame, 1), len(FLAMES) - 1)]
        jitter = random.choice((-1, 0, 0, 1))
        c.put(x - 3 + jitter, y + len(ROCKET) + i, line, EXPLOSION_COLORS[1 + (i + frame) % 4])


def smoke(c: Canvas, x: int, spread: int, depth: int):
    for row in range(depth):
        y = c.h - 3 - row
        half = max(spread - row * 3, 0)
        for dx in range(-half, half + 1):
            if random.random() < 0.75:
                c.put(x + dx, y, random.choice("░▒▓@o"), random.choice(("grey50", "grey70", "white")))


def stars(c: Canvas, offset: int):
    rng = random.Random(7)
    for _ in range(c.w * c.h // 45):
        x, y, speed = rng.randrange(c.w), rng.randrange(c.h), rng.choice((1, 1, 2, 3))
        c.put(x, (y + offset * speed) % c.h, "|" if speed == 3 else "·", "grey62")


def frame(elapsed: float, width: int, height: int, target: str, operator: str, tick: int,
          address: str = "") -> Text:
    phase, t, length = protocol.flight_phase(elapsed)
    c = Canvas(width, height)
    mid, blink = c.w // 2, tick % 6 < 3
    part = t / length if length else 1.0

    if phase == "COUNTDOWN":
        number = str(max(1, math.ceil(length - t)))
        top = max(3, c.h // 2 - 3)
        glyph_x = mid - (len(number) * 7 - 2) // 2
        for i, digit in enumerate(number):
            for row, line in enumerate(DIGITS[digit]):
                wide = "".join(ch * 2 for ch in line)
                c.put(glyph_x + i * 13 - len(number) * 3, top + row, wide, "bold red" if blink else "bold bright_yellow")
        stripe = "▞▞▞▚▚▚" * (c.w // 6 + 2)
        for y in (0, c.h - 3):
            c.put(0, y, stripe[tick % 6:][:c.w], "bold yellow" if blink else "bold red")
        c.center(2, " ⚠  NUCLEAR LAUNCH DETECTED  ⚠ ", "bold white on red" if blink else "bold red")
        c.center(top + 7, f" LAUNCH AUTHORIZED BY {operator.upper()} ", "bold yellow")
    elif phase == "IGNITION":
        shake = random.choice((-1, 0, 1))
        rocket(c, mid + shake, c.h - 15, 1 + int(part * 4), tick)
        smoke(c, mid, int(6 + part * c.w / 2.5), 2 + int(part * 4))
        c.center(1, "  🔥 MAIN ENGINE IGNITION 🔥  ", "bold black on yellow" if blink else "bold yellow")
    elif phase == "LIFTOFF":
        y = int(c.h - 15 - (part ** 2) * (c.h + 4))
        smoke(c, mid, int(c.w / 2.5 + part * c.w / 5), 6)
        rocket(c, mid + random.choice((-1, 0, 0, 1)), y, 6, tick)
        c.center(1, "  ▲ ▲ ▲  WE HAVE LIFTOFF  ▲ ▲ ▲  ", "bold white on red" if blink else "bold red")
    elif phase == "ASCENT":
        stars(c, tick)
        rocket(c, mid + int(math.sin(tick / 4) * 2), max(3, c.h // 2 - 6), 5, tick)
        c.center(1, "  STAGE SEPARATION  " if 0.45 < part < 0.65 else "  CLIMBING THROUGH ATMOSPHERE  ", "bold cyan")
        if 0.45 < part < 0.65:
            for i in range(8):
                c.put(mid - 14 + i * 4, c.h // 2 + 4 + int((part - 0.45) * 30), "✶", "bold yellow")
    elif phase == "MIDCOURSE":
        base, peak = c.h - 5, c.h - 9
        left, right = 6, c.w - 8
        for x in range(left, right + 1):
            u = (x - left) / max(right - left, 1)
            y = int(base - math.sin(u * math.pi) * peak)
            c.put(x, y, "•" if u <= part else "·", "bold red" if u <= part else "grey42")
            if abs(u - part) < 0.5 / max(right - left, 1) + 0.004:
                c.put(x, y, "◆", "bold bright_yellow")
        c.put(left - 3, base + 1, "▟█▙ SILO", "green")
        label = f"✛ {target}"
        c.put(max(c.w - len(label) - 3, 0), base + 1, label, "bold red" if blink else "red")
        c.center(1, "  MIDCOURSE FLIGHT  ", "bold black on cyan")
        c.center(c.h // 2 + 1, f" DISTANCE TO TARGET: {int((1 - part) * 9400):>5} km ", "bold white")
    elif phase == "REENTRY":
        stars(c, -tick)
        y = int(part * (c.h - 8))
        for i in range(1, 9):
            c.put(mid - i // 2 + random.choice((-1, 0, 1)), y - i, "▓▒░"[min(i // 3, 2)] * (i + 1),
                  EXPLOSION_COLORS[min(1 + i // 2, 4)])
        c.put(mid - 1, y, "╲█╱", "bold white")
        c.put(mid, y + 1, "▼", "bold white")
        c.put(0, c.h - 3, "▁▂▄▆▅▃▂▁▃▅▇▆▄▂▁" * (c.w // 16 + 1), "green")
        c.center(1, "  ⚠ WARHEAD REENTRY ⚠  ", "bold white on red" if blink else "bold red")
    else:
        explosion(c, t if phase == "DETONATION" else 99, mid, tick)
        if phase == "IMPACT" or part > 0.6:
            c.center(1, "  ☢  TARGET DESTROYED  ☢  ", "bold white on red")
            c.center(2, f"  {target.upper()}  ", "bold yellow")
            if address:
                c.center(3, f"  {address}  ", "bold white")
    if phase == "DETONATION" and t < 0.8:
        flash = Canvas(c.w, c.h)
        for y in range(flash.h):
            flash.put(0, y, "█" * flash.w, "bright_white" if blink else "bright_yellow")
        return flash.render()
    countdown = protocol.FLIGHT[0][1]
    seconds = elapsed / protocol.TIME_SCALE - countdown
    clock = f"T-{math.ceil(-seconds)}" if seconds < 0 else f"T+{int(seconds)}"
    footer = f" {phase} │ {clock} │ TARGET: {target} │ PRIORITY: FLASH "
    if phase == "IMPACT":
        footer = " STRIKE CONFIRMED │ press ESC to return "
    done = int(min(elapsed / protocol.flight_total(), 1) * c.w)
    c.put(0, c.h - 2, "━" * done + "─" * (c.w - done), "red")
    c.center(c.h - 1, footer, "bold yellow")
    return c.render()


def explosion(c: Canvas, t: float, mid: int, tick: int):
    ground = c.h - 4
    grow = min(t / 4, 1.0)
    c.put(0, ground + 1, "▀" * c.w, "dark_orange")
    if t < 5:  # shockwave
        radius = int(t * c.w / 7) + 2
        for side in (-1, 1):
            for i in range(3):
                c.put(mid + side * (radius - i * 3), ground, "≋≋", EXPLOSION_COLORS[i + 1])
                c.put(mid + side * (radius - i * 3), ground - 1, ")" if side > 0 else "(", EXPLOSION_COLORS[i + 1])
    cap_h = max(2, int(grow * c.h * 0.22))
    cap_w = max(4, int(grow * min(c.w * 0.28, 34)))
    cap_y = ground - int(grow * (c.h - 9))
    for y in range(cap_y + cap_h, ground + 1):  # stem
        half = max(2, cap_w // 5 + (y > ground - 2) * cap_w // 3)
        for dx in range(-half, half + 1):
            c.put(mid + dx, y, random.choice("▓▒█"), EXPLOSION_COLORS[2 + (y + tick // 2) % 3])
    for dy in range(-cap_h, cap_h + 1):  # cap
        half = int(cap_w * math.sqrt(max(0, 1 - (dy / (cap_h + 0.5)) ** 2)))
        for dx in range(-half, half + 1):
            heat = int(math.hypot(dx / cap_w, dy / cap_h) * 4 + random.random())
            c.put(mid + dx, cap_y + dy, random.choice("█▓▓▒@"), EXPLOSION_COLORS[min(heat, 4)])


class LaunchScreen(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Close")]
    CSS = "LaunchScreen { background: black; } #scene { width: 100%; height: 100%; background: black; }"

    def __init__(self, elapsed: float, target: str, operator: str, address: str = ""):
        super().__init__()
        self.start = time.monotonic() - elapsed
        self.target, self.operator, self.address = target, operator, address
        self.tick = 0

    def compose(self):
        yield Static(id="scene")

    def on_mount(self):
        self.draw()
        self.set_interval(0.1, self.draw)

    def draw(self):
        elapsed = time.monotonic() - self.start
        self.tick += 1
        self.query_one("#scene", Static).update(
            frame(elapsed, self.size.width, self.size.height, self.target, self.operator, self.tick, self.address))
