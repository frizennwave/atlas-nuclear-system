"""ATLAS operator terminal. Run: python client.py --host <admin Tailscale IP>"""
import argparse
import asyncio
import json

from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Center, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Input, Static

import protocol
import terminal
from scene import LaunchScreen
from terminal import Terminal

HELP = """pal <code>     enter PAL code
target <name | lat, lon>  set the target
launch         launch (when READY)
status | clear | help
logout | exit"""

PREP_DETAILS = {
    "Silo systems online": "power bus A/B nominal",
    "Guidance computer boot": "firmware 4.2.1 loaded",
    "Gyroscope alignment": "drift 0.002 deg/h",
    "Fueling missile": "LOX/RP-1 flow 410 L/s",
    "Arming warhead": "core interlocks retracting",
    "Opening silo doors": "hydraulics at 3000 psi",
}


class Link:
    """One TCP connection; one request at a time."""

    def __init__(self):
        self.reader = self.writer = None
        self.lock = asyncio.Lock()

    async def connect(self, host: str, port: int):
        self.close()
        self.reader, self.writer = await asyncio.wait_for(asyncio.open_connection(host, port), 8)

    async def send(self, cmd: str, **extra) -> dict:
        async with self.lock:
            try:
                if not self.writer:
                    raise ConnectionError
                self.writer.write(protocol.encode({"cmd": cmd, **extra}))
                await self.writer.drain()
                line = await asyncio.wait_for(self.reader.readline(), 15)
                if not line:
                    raise ConnectionError
                return json.loads(line)
            except (OSError, ValueError, asyncio.TimeoutError):
                self.close()
                return {"ok": False, "offline": True, "error": "Connection to command server lost"}

    def close(self):
        if self.writer:
            self.writer.close()
        self.reader = self.writer = None


class LoginScreen(Screen):
    working = False

    def compose(self) -> ComposeResult:
        yield Static(protocol.BANNER, id="banner")
        yield Static("STRATEGIC COMMAND · OPERATOR TERMINAL", id="subtitle")
        with Center():
            with Vertical(id="login", classes="wide"):
                with Horizontal(id="columns"):
                    with Vertical(classes="column"):
                        yield Static("SERVER", classes="label")
                        yield Input(self.app.host, id="host")
                        yield Static("CALLSIGN", classes="label")
                        yield Input(id="name", max_length=16)
                        yield Button("GET CHALLENGE", id="get", variant="primary")
                    with Vertical(classes="column", id="right"):
                        yield Static("CHALLENGE", classes="label")
                        yield Static("----", id="challenge", markup=False)
                        yield Static("RESPONSE", classes="label")
                        yield Input(password=True, id="response", disabled=True)
                        yield Button("▶ AUTHENTICATE", id="auth", variant="warning", disabled=True)
                yield Static("", id="message", markup=False)

    def on_mount(self):
        box = self.query_one("#login")
        box.border_title, box.border_subtitle = " IDENTITY VERIFICATION ", " TOP SECRET "
        self.query_one("#name", Input).focus()

    def on_button_pressed(self, event: Button.Pressed):
        self.start(self.get_challenge if event.button.id == "get" else self.authenticate)

    def on_input_submitted(self, event: Input.Submitted):
        self.start(self.authenticate if event.input.id == "response" else self.get_challenge)

    def start(self, job):
        if not self.working:
            self.working = True
            self.run_worker(self.finish(job))

    async def finish(self, job):
        try:
            await job()
        finally:
            self.working = False

    async def stages(self, *texts: str):
        for text in texts:
            self.message(Text(f"> {text} ...", style="bold green"))
            await asyncio.sleep(terminal.SPEED * 0.8)

    def message(self, text: str):
        self.query_one("#message", Static).update(text)

    async def get_challenge(self):
        name = self.query_one("#name", Input).value.strip()
        self.app.host = self.query_one("#host", Input).value.strip()
        await self.stages("Establishing secure link", "Requesting challenge")
        try:
            await self.app.link.connect(self.app.host, self.app.port)
        except (OSError, asyncio.TimeoutError):
            return self.message("Cannot reach server. Is it started?")
        reply = await self.app.link.send("hello", name=name)
        if not reply["ok"]:
            return self.message(reply["error"])
        self.app.callsign = name
        self.message("")
        self.query_one("#challenge", Static).update(reply["challenge"])
        response = self.query_one("#response", Input)
        response.disabled = self.query_one("#auth", Button).disabled = False
        response.focus()

    async def authenticate(self):
        response = self.query_one("#response", Input)
        if response.disabled:
            return
        code = response.value
        await self.stages("Transmitting response", "Verifying identity")
        reply = await self.app.link.send("auth", code=code)
        response.value = ""
        if not reply["ok"]:
            return self.message(reply["error"])
        self.app.switch_screen(Console(reply["pal"]))


class Console(Screen):
    def __init__(self, pal: str):
        super().__init__()
        self.pal = pal
        self.confirming = False
        self.last_phase = "STANDBY"
        self.last_step = -1
        self.shown_launch = False
        self.armed = False
        self.target = self.address = ""

    def compose(self) -> ComposeResult:
        with Horizontal():
            with Vertical(id="main"):
                with VerticalScroll(id="operator", classes="panel"):
                    yield Static(id="operator-text", markup=False)
                with Vertical(id="launchbox", classes="panel"):
                    yield Terminal("atlas:~$ ", id="out")
            with VerticalScroll(id="warhead", classes="panel"):
                yield Static(id="warhead-text", markup=False)

    def on_mount(self):
        titles = {"operator": "1. OPERATOR", "launchbox": "2. LAUNCH CONSOLE", "warhead": "3. PAL / WARHEAD"}
        for panel, title in titles.items():
            self.query_one(f"#{panel}").border_title = title
        self.show_operator("")
        self.show_warhead({})
        self.out("Awaiting PAL code... (type help)")
        self.query_one("#command", Input).focus()
        self.set_interval(0.5, self.poll)

    @property
    def term(self) -> Terminal:
        return self.query_one(Terminal)

    def out(self, text: str):
        self.term.write(text)

    def show_operator(self, used: str):
        launch = f"USED by {used}" if used else "AVAILABLE"
        self.query_one("#operator-text", Static).update(protocol.paint(
            f"Callsign : {self.app.callsign}\nAccess   : GRANTED\nLaunch   : {launch}\nPAL CODE : {self.pal}"))

    def show_warhead(self, status: dict):
        lock = "Lock : RELEASED" if self.armed else "Lock : ENGAGED\nCommand: pal <code>"
        self.query_one("#warhead-text", Static).update(protocol.paint(f"{lock}\n\n{protocol.status_board(status)}"))

    async def poll(self):
        status = await self.app.link.send("status")
        if not status["ok"]:
            return self.logout(status["error"])
        if not status["authed"]:
            return self.logout("New day: authenticate again")
        flying = "elapsed" in status
        self.armed = status["armed"]
        self.show_operator(status["used"])
        self.show_warhead(status)
        phase = status["phase"]
        step = status.get("step", -1)
        if not flying:
            self.shown_launch = False
            if step < 0:
                self.last_step = -1
            while self.last_step < min(step, len(protocol.PREP_STEPS) - 1):
                self.last_step += 1
                name = protocol.PREP_STEPS[self.last_step][0]
                if self.last_step:
                    self.term.result(True, protocol.PREP_STEPS[self.last_step - 1][0])
                self.term.log(f"silo-07: {name.lower()} ... {PREP_DETAILS[name]}")
        elif not self.shown_launch:
            self.shown_launch = True
            if status["elapsed"] < protocol.flight_total():
                self.app.push_screen(LaunchScreen(status["elapsed"], status["target"], status["operator"], status["address"]))
        if phase == self.last_phase:
            return
        self.last_phase = phase
        if phase == "READY":
            self.term.result(True, protocol.PREP_STEPS[-1][0])
            self.out("*** WARHEAD READY *** Set target, then type: launch")
        elif phase == "COUNTDOWN":
            self.out(f"MISSILE LAUNCH SEQUENCE -> {status['target']}")
        elif phase == "IMPACT":
            self.out(f"IMPACT CONFIRMED: {status['target']}")

    def logout(self, reason: str = ""):
        if self.app.screen is not self:
            return
        self.app.link.close()
        login = LoginScreen()
        self.app.switch_screen(login)
        if reason:
            self.app.notify(reason)

    def on_input_submitted(self, event: Input.Submitted):
        event.input.value = ""
        if event.value.split():
            self.out(f"atlas:~$ {event.value}")
            self.term.busy(True)
            self.run_worker(self.execute(event.value))

    async def execute(self, line: str):
        try:
            await self.command(line)
        finally:
            if self.is_mounted and self.query(Terminal):
                self.term.busy(False)

    async def request(self, success: str, cmd: str, **extra) -> dict:
        """Talk to the server and print the verdict."""
        reply = await self.app.link.send(cmd, **extra)
        self.term.result(reply["ok"], success if reply["ok"] else reply["error"])
        return reply

    async def command(self, line: str):
        parts = line.split(maxsplit=1)
        cmd, arg = parts[0].lower(), parts[1] if len(parts) > 1 else ""
        term = self.term
        if self.confirming:
            self.confirming = False
            if line.strip() != "CONFIRM":
                await term.process("launchctl: abort requested", "launchctl: order {hex} discarded")
                return self.out("Launch aborted")
            await term.process(
                "launchctl: authenticating launch order {hex}",
                "launchctl: two-man rule check ........ passed",
                "silo-07: crew consoles synchronized ({ms} ms)",
                "silo-07: inserting launch keys",
                "silo-07: turning keys on my mark ... mark",
                "uplink: transmitting execution message, {n} bytes", delay=0.8)
            await self.request("Launch order accepted", "launch")
        elif cmd == "pal":
            await term.process(
                "pal: reading code from stdin",
                "crypto: sealing payload, session key {hex}",
                "uplink: opening channel to silo-07",
                "uplink: {n} bytes sent, ack in {ms} ms",
                "pal: comparing checksum {hex}")
            if (await self.request("Permissive Action Link released", "pal", code=arg))["ok"]:
                self.armed = True
        elif cmd == "target":
            await term.process(
                "guidance: parsing target data",
                "satcom: acquiring satellite, signal lock in {ms} ms",
                "satcom: receiving terrain tiles, {n} KB",
                "guidance: computing ballistic solution",
                "guidance: writing flight plan to {hex}")
            reply = await self.request("Target accepted by guidance system", "target", name=arg)
            if reply["ok"]:
                self.target, self.address = reply["target"], reply["address"]
                self.out(f"TARGET LOCKED: {self.target}")
                if self.address:
                    self.out(f"ADDRESS: {self.address}\n(map data © OpenStreetMap contributors)")
        elif cmd == "launch":
            await term.process("launchctl: querying warhead state", "launchctl: validating flight plan")
            if self.last_phase != "READY" or not self.target:
                return term.result(False, "Need: warhead READY and a target")
            self.confirming = True
            self.out('Type "CONFIRM" to launch')
        elif cmd == "status":
            await term.process("telemetry: polling silo sensors", "telemetry: {n} samples received")
            self.out(f"Phase: {self.last_phase}")
        elif cmd == "clear":
            await term.process("tty: flushing console buffer", delay=0.2)
            term.clear()
        elif cmd == "help":
            await term.process("man: loading operator manual", delay=0.2)
            self.out(HELP)
        elif cmd == "logout":
            await term.process("auth: revoking access token {hex}", "uplink: closing secure channel")
            self.logout()
        elif cmd == "exit":
            await term.process("system: shutting down terminal")
            self.app.exit()
        else:
            self.out(f"atlas: {cmd}: command not found (type help)")


class OperatorApp(App):
    TITLE = "ATLAS OPERATOR"
    CSS = protocol.THEME_CSS + """
    #main { width: 1fr; }
    #operator { height: 6; }
    #launchbox { height: 1fr; }
    #warhead { width: 40; }
    """

    def bell(self):
        """Silent: never ring the terminal bell."""

    def __init__(self, host: str, port: int):
        super().__init__()
        self.host, self.port, self.callsign = host, port, ""
        self.link = Link()

    def on_mount(self):
        self.push_screen(LoginScreen())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1", help="admin computer address")
    parser.add_argument("--port", type=int, default=protocol.PORT)
    args = parser.parse_args()
    OperatorApp(args.host, args.port).run()
