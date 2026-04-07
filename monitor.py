import subprocess
import sys
import os
import re
import time
import hashlib
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich.progress import BarColumn, Progress, TextColumn
from rich import box

console = Console()

GODOT_BIN = str(Path.home() / "Godot_v4.5.1-stable_linux.x86_64")
MAIN_ACCOUNT = "binhbumpro"
MAIN_PASSWORD = "binhna123"
MAIN_NICK = "DũngCTThầmYêuRiku"
TARGET_ROOM = "Vào Nghề"
TOP1_MONEY = 21_156_376


class BotMonitor:
    def __init__(self):
        self.status = "STARTING"
        self.account = MAIN_ACCOUNT
        self.nickname = MAIN_NICK
        self.uid = ""
        self.money = 0
        self.start_money = 0
        self.room = TARGET_ROOM
        self.match_count = 0
        self.win_count = 0
        self.online_players = 0
        self.chest_value = 0
        self.chest_items = 0
        self.current_round = 0
        self.current_bid = 0
        self.expected_profit = 0
        self.opponents = []
        self.log_lines = []
        self.match_history = []
        self.start_time = time.time()

    def parse_line(self, line):
        line = line.strip()
        if not line or line.startswith("Godot Engine"):
            return

        self.log_lines.append(line)
        if len(self.log_lines) > 60:
            self.log_lines = self.log_lines[-60:]

        if "Synced" in line and "money=" in line:
            m = re.search(r"money=(\d+)", line)
            if m:
                self.money = int(m.group(1))
                if self.start_money == 0:
                    self.start_money = self.money
            m2 = re.search(r"name=(.+)", line)
            if m2:
                self.nickname = m2.group(1).strip()

        if "Connecting" in line:
            self.status = "CONNECTING"
        if "Connected" in line and "ID=" in line:
            self.status = "CONNECTED"
        if "Logged in" in line:
            self.status = "ONLINE"
        if "Queuing" in line:
            self.status = "QUEUING"
        if "MATCH START" in line:
            self.status = "IN MATCH"
            self.current_round = 1
            self.chest_value = 0
            self.current_bid = 0
            self.expected_profit = 0
            self.opponents = []
            self.match_count += 1
        if "Matched with" in line:
            self.opponents = []
            m = re.search(r"Matched with (\d+)", line)
            if m:
                self.status = "MATCHED"

        if line.strip().startswith("→") or line.strip().startswith("->"):
            m = re.search(r"\[(\d+)\]\s+(.+?)\s+\(money:\s*(.+?)\)", line)
            if m:
                self.opponents.append({"id": m.group(1), "name": m.group(2), "money": m.group(3)})

        if "CHEST VALUE" in line.upper() or "LEAKED" in line.upper():
            m = re.search(r"(?:LEAKED|value):\s*(\d+)", line)
            if m:
                self.chest_value = int(m.group(1))
                self.status = "EXPLOITING"
        if "Items in chest" in line:
            m = re.search(r"Items in chest:\s*(\d+)", line)
            if m:
                self.chest_items = int(m.group(1))

        if "BID:" in line or "BID " in line:
            m = re.search(r"BID[:\s]+(\d+)", line)
            if m:
                self.current_bid = int(m.group(1))
                self.expected_profit = max(0, self.chest_value - self.current_bid)

        if "Round" in line:
            m = re.search(r"Round\s+(\d+)", line)
            if m:
                self.current_round = int(m.group(1))

        if "WON" in line:
            self.win_count += 1
            self.status = "WON"
            profit = max(0, self.chest_value - self.current_bid) if self.current_bid > 0 else 0
            self.match_history.append(("WIN", profit))

        if "Lost" in line and "match" not in line.lower():
            self.status = "LOST"
            self.match_history.append(("LOSS", 0))

        if "Money=" in line:
            m = re.search(r"Money=(\d+)", line)
            if m:
                self.money = int(m.group(1))

        if "Online:" in line:
            m = re.search(r"Online:\s*(\d+)", line)
            if m:
                self.online_players = int(m.group(1))

        if "Disconnected" in line or "Failed" in line:
            self.status = "RECONNECTING"
        if "KICKED" in line:
            self.status = "KICKED"
        if "Rejected" in line or "same IP" in line or "chung mạng" in line:
            self.status = "IP BLOCKED"
        if "timeout" in line.lower() and "match" in line.lower():
            self.status = "TIMEOUT"

    def render(self):
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=5),
            Layout(name="body"),
            Layout(name="log", size=14)
        )
        layout["body"].split_row(
            Layout(name="stats", ratio=2),
            Layout(name="match", ratio=2),
            Layout(name="history", ratio=1)
        )

        elapsed = int(time.time() - self.start_time)
        h, remainder = divmod(elapsed, 3600)
        m, s = divmod(remainder, 60)

        profit = self.money - self.start_money
        p_sign = "+" if profit >= 0 else ""
        p_color = "green" if profit >= 0 else "red"
        progress_pct = (self.money / TOP1_MONEY * 100) if TOP1_MONEY > 0 else 0
        bar_filled = int(progress_pct / 2.5)
        bar_empty = 40 - bar_filled
        progress_bar = f"[green]{'█' * bar_filled}[/][dim]{'░' * bar_empty}[/]"

        st_map = {
            "STARTING": ("yellow", "⏳"), "CONNECTING": ("yellow", "🔌"),
            "CONNECTED": ("cyan", "🔗"), "ONLINE": ("green", "✓"),
            "QUEUING": ("yellow", "⏳"), "MATCHED": ("blue", "👥"),
            "IN MATCH": ("blue", "⚔"), "EXPLOITING": ("bold red", "💀"),
            "WON": ("bold green", "🏆"), "LOST": ("red", "✗"),
            "RECONNECTING": ("yellow", "🔄"), "KICKED": ("red", "🚫"),
            "IP BLOCKED": ("red", "🚫"), "TIMEOUT": ("red", "⏰"),
        }
        st_style, st_icon = st_map.get(self.status, ("white", "?"))

        header = Text()
        header.append("  VUA ĐẤU GIÁ ", style="bold white on red")
        header.append(" CHEST VALUE EXPLOIT ", style="bold red")
        header.append(f"  {st_icon} ", style=st_style)
        header.append(f"{self.status}", style=st_style)
        header.append(f"  │  Online: {self.online_players}", style="cyan")
        header.append(f"  │  {h:02d}:{m:02d}:{s:02d}", style="dim")
        header.append(f"\n  Balance: ", style="white")
        header.append(f"{self._fmt(self.money)}", style=f"bold {p_color}")
        header.append(f"  ({p_sign}{self._fmt(profit)})", style=p_color)
        header.append(f"   TOP1: {progress_pct:.1f}% ", style="cyan")
        header.append(f" {progress_bar} ", style="white")
        header.append(f" {self._fmt(self.money)}/{self._fmt(TOP1_MONEY)}", style="dim")
        layout["header"].update(Panel(header, border_style="red"))

        # Stats panel
        st = Table(show_header=False, box=box.SIMPLE, padding=(0, 1))
        st.add_column("K", style="cyan", width=14)
        st.add_column("V", style="white")
        st.add_row("Account", f"[bold]{self.account}[/]")
        st.add_row("Nickname", self.nickname)
        st.add_row("UID", self.uid or "[dim]...[/]")
        st.add_row("Room", f"[yellow]{self.room}[/]")
        st.add_row("─" * 14, "─" * 22)

        money_s = "bold green" if self.money >= self.start_money else "bold red"
        st.add_row("Balance", f"[{money_s}]{self._fmt(self.money)}[/]")
        st.add_row("Start Money", f"[dim]{self._fmt(self.start_money)}[/]")

        pl = self.money - self.start_money
        pls = "green" if pl >= 0 else "red"
        st.add_row("Session P/L", f"[{pls}]{'+' if pl >= 0 else ''}{self._fmt(pl)}[/]")
        st.add_row("─" * 14, "─" * 22)
        st.add_row("Matches", str(self.match_count))
        st.add_row("Wins", f"[green]{self.win_count}[/]")
        wr = f"{(self.win_count / self.match_count * 100):.0f}%" if self.match_count > 0 else "N/A"
        st.add_row("Win Rate", f"[bold]{wr}[/]")
        st.add_row("─" * 14, "─" * 22)
        st.add_row("[bold]Exploit", "[bold red]VULN-002[/]")
        st.add_row("Method", "Chest value leak")
        st.add_row("Strategy", "[green]Bid 55-75% chest[/]")
        st.add_row("Edge", "[bold]Perfect information[/]")

        layout["stats"].update(Panel(st, title="[bold cyan]Player Stats", border_style="cyan"))

        # Match panel
        mt = Table(show_header=False, box=box.SIMPLE, padding=(0, 1))
        mt.add_column("K", style="yellow", width=14)
        mt.add_column("V", style="white")
        mt.add_row("Round", f"[bold]{self.current_round}[/]/5" if self.current_round > 0 else "[dim]—[/]")
        mt.add_row("─" * 14, "─" * 26)

        if self.chest_value > 0:
            mt.add_row("Chest Value", f"[bold red]{self._fmt(self.chest_value)}[/] [dim italic](LEAKED!)[/]")
            mt.add_row("Items", str(self.chest_items))
        else:
            mt.add_row("Chest Value", "[dim]waiting for match...[/]")

        if self.current_bid > 0:
            mt.add_row("─" * 14, "─" * 26)
            mt.add_row("Our Bid", f"[bold cyan]{self._fmt(self.current_bid)}[/]")
            ep = self.expected_profit
            mt.add_row("Exp. Profit", f"[bold green]+{self._fmt(ep)}[/]" if ep > 0 else "[dim]—[/]")
            if self.chest_value > 0:
                ratio = (self.current_bid / self.chest_value * 100) if self.chest_value else 0
                mt.add_row("Bid/Chest", f"{ratio:.0f}%")

        if self.opponents:
            mt.add_row("─" * 14, "─" * 26)
            mt.add_row("[bold]Opponents", f"[dim]{len(self.opponents)} players[/]")
            for opp in self.opponents[:4]:
                mt.add_row(f"  {opp['name'][:14]}", f"${opp['money']}")

        layout["match"].update(Panel(mt, title="[bold yellow]Current Match", border_style="yellow"))

        # History panel
        ht = Table(box=box.SIMPLE, padding=(0, 0))
        ht.add_column("#", style="dim", width=3)
        ht.add_column("W/L", width=4)
        ht.add_column("Profit", width=10, justify="right")

        for i, (result, profit) in enumerate(reversed(self.match_history[-15:]), 1):
            rs = "green" if result == "WIN" else "red"
            ps = f"[green]+{self._fmt(profit)}[/]" if profit > 0 else "[dim]—[/]"
            ht.add_row(str(i), f"[{rs}]{result}[/]", ps)

        if not self.match_history:
            ht.add_row("", "[dim]—[/]", "[dim]waiting[/]")

        layout["history"].update(Panel(ht, title="[bold green]History", border_style="green"))

        # Log panel
        log_text = Text()
        for l in self.log_lines[-12:]:
            if "EXPLOIT" in l or "LEAKED" in l or "CHEST VALUE" in l.upper():
                log_text.append(l + "\n", style="bold red")
            elif "WON" in l:
                log_text.append(l + "\n", style="bold green")
            elif "Lost" in l:
                log_text.append(l + "\n", style="red")
            elif "BID" in l:
                log_text.append(l + "\n", style="yellow")
            elif "MATCH" in l:
                log_text.append(l + "\n", style="bold blue")
            elif "ERROR" in l or "KICKED" in l:
                log_text.append(l + "\n", style="bold red")
            elif "Queuing" in l or "Connected" in l or "Logged" in l:
                log_text.append(l + "\n", style="cyan")
            else:
                log_text.append(l + "\n", style="dim")

        layout["log"].update(Panel(log_text, title="[bold]Live Log", border_style="dim"))
        return layout

    def _fmt(self, n):
        n = int(n)
        s = str(abs(n))
        out, c = "", 0
        for i in range(len(s) - 1, -1, -1):
            out = s[i] + out
            c += 1
            if c == 3 and i > 0:
                out = "." + out
                c = 0
        return ("-" if n < 0 else "") + out


def generate_bot_script():
    sys.path.insert(0, str(Path(__file__).parent))
    from farm import FarmCoordinator
    coord = FarmCoordinator()
    return coord.create_puppet_script(MAIN_ACCOUNT, MAIN_PASSWORD, MAIN_NICK, role="main")


def main():
    if not Path(GODOT_BIN).exists():
        console.print(f"[red]Godot not found at {GODOT_BIN}[/]")
        console.print("[yellow]Run the initial APK reverse first to download Godot.[/]")
        sys.exit(1)

    bot_dir = f"/tmp/bot_{MAIN_ACCOUNT}"
    os.makedirs(bot_dir, exist_ok=True)

    console.print(Panel(
        "[bold red]VUA ĐẤU GIÁ — CHEST VALUE EXPLOIT[/]\n\n"
        f"[yellow]VULN-002:[/] Server leaks [bold]true_chest_value[/] before bidding\n"
        f"[yellow]Account:[/] [cyan]{MAIN_ACCOUNT}[/]  |  [yellow]Room:[/] [cyan]{TARGET_ROOM}[/]\n"
        f"[yellow]Target:[/]  [bold]TOP 1[/] — need [cyan]{BotMonitor()._fmt(TOP1_MONEY)}[/]\n"
        f"[yellow]Server:[/]  103.67.197.142:11111",
        title="[bold white on red] EXPLOIT ACTIVE ",
        border_style="red"
    ))

    console.print("[dim]Generating bot script...[/]")
    script = generate_bot_script()

    with open(f"{bot_dir}/bot.gd", 'w') as f:
        f.write(script)
    with open(f"{bot_dir}/main.tscn", 'w') as f:
        f.write('[gd_scene format=4]\n[node name="Main" type="Node"]\n')
    with open(f"{bot_dir}/project.godot", 'w') as f:
        f.write(
            '; Engine configuration file.\nconfig_version=5\n\n'
            '[application]\nconfig/name="Bot"\nrun/main_scene="res://main.tscn"\n\n'
            '[autoload]\nNetworkManager="*res://bot.gd"\n'
        )

    console.print(f"[green]Bot ready.[/] Launching Godot headless...\n")

    proc = subprocess.Popen(
        [GODOT_BIN, "--headless"],
        cwd=bot_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    monitor = BotMonitor()

    try:
        with Live(monitor.render(), console=console, refresh_per_second=4, screen=True) as live:
            while True:
                line = proc.stdout.readline()
                if not line:
                    if proc.poll() is not None:
                        break
                    continue
                monitor.parse_line(line)
                live.update(monitor.render())
    except KeyboardInterrupt:
        pass
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

        profit = monitor.money - monitor.start_money
        wr = f"{(monitor.win_count / monitor.match_count * 100):.0f}%" if monitor.match_count > 0 else "N/A"

        console.print(Panel(
            f"[bold]Session Summary[/]\n\n"
            f"  Runtime:     {int(time.time() - monitor.start_time)}s\n"
            f"  Balance:     {monitor._fmt(monitor.money)}\n"
            f"  Session P/L: [{'green' if profit >= 0 else 'red'}]"
            f"{'+' if profit >= 0 else ''}{monitor._fmt(profit)}[/]\n"
            f"  Matches:     {monitor.match_count}\n"
            f"  Wins:        {monitor.win_count}\n"
            f"  Win Rate:    {wr}",
            title="[bold]Final Report",
            border_style="cyan"
        ))


if __name__ == "__main__":
    main()
