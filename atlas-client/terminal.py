"""A console where the input line follows the output, like a real terminal."""
import asyncio
import random
import time

from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Input, Static

from protocol import paint

MAX_LINES = 500
SPEED = 1.0  # duration multiplier for command processing
STARTED = time.monotonic()


class Terminal(VerticalScroll, can_focus=False):
    def __init__(self, prompt: str, **kwargs):
        super().__init__(**kwargs)
        self.prompt, self.lines = prompt, []

    def compose(self):
        yield Static(classes="term-out", markup=False)
        with Horizontal(classes="term-line"):
            yield Static(self.prompt, classes="term-prompt", markup=False)
            yield Input(id="command")

    def write(self, text: str):
        self.lines = (self.lines + [[line] for line in text.split("\n")])[-MAX_LINES:]
        self._refresh_output()

    def clear(self):
        self.lines = []
        self._refresh_output()

    def log(self, text: str):
        """A kernel-style line: [seconds since start] text."""
        stamp = f"{time.monotonic() - STARTED:.3f}"[:6].rjust(6)  # always as wide as [  OK  ]
        self.write(f"[{stamp}] {text}")

    async def process(self, *lines: str, delay: float = 0.35):
        """Print output line by line. {hex} {ms} {n} become random values."""
        for line in lines:
            await asyncio.sleep(random.uniform(0.5, 1.6) * delay * SPEED)
            self.log(line.format(hex=f"0x{random.getrandbits(32):08X}", ms=random.randint(8, 240),
                                 n=random.randint(512, 8192)))

    def result(self, ok: bool, text: str):
        self.write(f"{'[  OK  ]' if ok else '[FAILED]'} {text}")

    def busy(self, state: bool):
        field = self.query_one(Input)
        field.disabled = state
        self.query_one(".term-line").display = not state
        if not state:
            field.focus()

    def _refresh_output(self):
        text = "\n".join(entry[0] for entry in self.lines)
        for out in self.query(".term-out"):
            out.display = bool(self.lines)
            out.update(paint(text))
            self.call_after_refresh(self.scroll_end, animate=False)

    def on_mount(self):
        self._refresh_output()

    def on_click(self):
        self.query_one(Input).focus()
