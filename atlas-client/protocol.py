"""Shared by server and client: wire format, timings, status board, theme."""
import json
import re

from rich.text import Text

PORT = 5000
MAX_LINE = 4096
TIME_SCALE = 1.0  # raise to slow everything down, lower to speed up

PREP_STEPS = [  # (name, seconds)
    ("Silo systems online", 8),
    ("Guidance computer boot", 10),
    ("Gyroscope alignment", 9),
    ("Fueling missile", 16),
    ("Arming warhead", 14),
    ("Opening silo doors", 10),
]
LINGER = 5  # seconds the launch result stays on operator screens
FLIGHT = [("COUNTDOWN", 10), ("IGNITION", 5), ("LIFTOFF", 7), ("ASCENT", 10),
          ("MIDCOURSE", 12), ("REENTRY", 8), ("DETONATION", 10)]


def prep_total() -> float:
    return sum(s for _, s in PREP_STEPS) * TIME_SCALE


def flight_total() -> float:
    return sum(s for _, s in FLIGHT) * TIME_SCALE


def prep_step(elapsed: float) -> tuple[int, int]:
    """(current step index, percent of that step). Index == len(steps) means ready."""
    for i, (_, seconds) in enumerate(PREP_STEPS):
        length = seconds * TIME_SCALE
        if elapsed < length:
            return i, int(elapsed / length * 100)
        elapsed -= length
    return len(PREP_STEPS), 100


def flight_phase(elapsed: float) -> tuple[str, float, float]:
    """(phase, seconds into phase, phase length), in unscaled seconds."""
    t = elapsed / TIME_SCALE
    for name, seconds in FLIGHT:
        if t < seconds:
            return name, t, seconds
        t -= seconds
    return "IMPACT", t, 0


def encode(msg: dict) -> bytes:
    return (json.dumps(msg) + "\n").encode()


def status_board(status: dict) -> str:
    """Text for the warhead status panel (used by both apps)."""
    phase, progress = status.get("phase", "STANDBY"), status.get("progress", 0)
    step, percent = status.get("step", -1), status.get("step_percent", 0)
    lines = []
    for i, (name, _) in enumerate(PREP_STEPS):
        if i < step:
            lines.append(f"✔ {name}")
        elif i == step:
            lines.append(f"▶ {name} {percent}%")
        else:
            lines.append(f"○ {name}")
    filled = progress // 5
    lines.append("━" * filled + "─" * (20 - filled) + f" {progress}%")
    lines.append(f"{phase}" + (f" → {status['target']}" if status.get("target") else ""))
    if status.get("address"):
        lines.append(f"⌖ {status['address']}")
    return "\n".join(lines)


PAINT_RULES = [(re.compile(pattern, re.M), style) for pattern, style in (
    (r"^[ \t]*[A-Za-z][A-Za-z ]*?[ \t]*:(?!~)", "bold cyan"),
    (r"^\[\d\d:\d\d:\d\d\]", "grey50"),
    (r"^✔.*$", "green"),
    (r"^▶.*$", "bold yellow"),
    (r"^○.*$", "grey50"),
    (r"━+", "bold dark_orange"),
    (r"─{3,}", "grey35"),
    (r"\d+%", "bold bright_white"),
    (r"\b(GRANTED|VALID|RELEASED|ONLINE|AVAILABLE|READY|TARGET LOCKED|verified|Unlocked)\b", "bold green"),
    (r"\b(STANDBY|PREPARING|ENGAGED|COUNTDOWN|IGNITION|LIFTOFF|ASCENT|MIDCOURSE|REENTRY)\b", "bold yellow"),
    (r"\b(OFFLINE|DENIED|USED|DETONATION|IMPACT|LAUNCHED)\b", "bold red"),
    (r"^.*(WRONG|wrong|LOCKED until|Cannot|unavailable|aborted|Unknown|Usage:|Need:|not READY|lost).*$", "bold red"),
    (r"^.*(\*\*\*|>>>|LAUNCH SEQUENCE).*$", "bold white on dark_red"),
    (r"\b\d{4}-\d{4}-\d{4}\b", "bold bright_yellow"),
    (r"-?\d+\.\d+, -?\d+\.\d+", "bold magenta"),
    (r"\b\d{4}-\d\d-\d\d(\.png)?", "bright_cyan"),
    (r"^(⌖|ADDRESS:).*$", "bold bright_cyan"),
    (r"^\(.*\)$", "grey50"),
    (r"^atlas(-server)?:~\$", "bold green"),
    (r"\[  OK  \]", "bold green"),
    (r"^\[ *\d+(\.\d*)?\]", "grey50"),
    (r"(?<=[\d.]\] )[a-z][a-z0-9-]*:", "cyan"),
    (r"\[FAILED\]", "bold red"),
    (r"^cards/$", "bold blue"),
)]


def paint(text: str) -> Text:
    """Colour plain text. Never parses markup, so typed input stays literal."""
    out = Text(text)
    for pattern, style in PAINT_RULES:
        for match in pattern.finditer(text):
            out.stylize(style, *match.span())
    return out


THEME_CSS = """
* { scrollbar-size-vertical: 1; scrollbar-size-horizontal: 1;
    scrollbar-background: $background; scrollbar-color: $warning 40%; }
Input, Input:focus { border: none; height: 1; padding: 0 1; }
Input { background: $surface; }
Input:focus { background: $primary 30%; }
Button, Button:hover, Button:focus { border: none; height: 1; min-width: 26; }
.panel { border: round $warning; border-title-style: bold; padding: 0 1; }
Terminal .term-out { height: auto; }
Terminal .term-line { height: 1; }
Terminal .term-prompt { width: auto; color: $success; text-style: bold; }
Terminal Input, Terminal Input:focus { width: 1fr; padding: 0; background: transparent; }
LoginScreen { align: center middle; }
#banner { width: 100%; text-align: center; color: $warning; text-style: bold; }
#subtitle { width: 100%; text-align: center; color: $text-muted; margin-bottom: 1; }
#login { width: 58; height: auto; border: heavy $warning; border-title-align: center;
         border-subtitle-align: center; border-subtitle-color: $error; padding: 1 3 0 3; }
.row { height: 1; margin-bottom: 1; }
.label { width: 12; color: $warning; text-style: bold; }
.row Input, .row #challenge { width: 1fr; }
#login.wide { width: 100; max-width: 96%; }
#columns { height: auto; }
.column { width: 1fr; height: auto; padding: 0 2; }
#right { border-left: vkey $warning; }
.column .label { width: 100%; }
.column Input, .column #challenge { width: 100%; height: 1; margin-bottom: 1; }
#challenge { color: $warning; text-style: bold; }
.column Button { width: 100%; min-width: 10; }
#message { width: 100%; text-align: center; color: $error; height: 1; }
"""

BANNER = """ █████╗ ████████╗██╗      █████╗ ███████╗
██╔══██╗╚══██╔══╝██║     ██╔══██╗██╔════╝
███████║   ██║   ██║     ███████║███████╗
██╔══██║   ██║   ██║     ██╔══██║╚════██║
██║  ██║   ██║   ███████╗██║  ██║███████║
╚═╝  ╚═╝   ╚═╝   ╚══════╝╚═╝  ╚═╝╚══════╝"""
