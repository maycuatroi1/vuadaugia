import subprocess
import sys
import os
import re
import time
import hashlib
import random
import string
import threading
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

console = Console()

GODOT_BIN = str(Path.home() / "Godot_v4.5.1-stable_linux.x86_64")

MAIN_ACCOUNT = "binhbumpro"
MAIN_PASSWORD = "binhna123"
MAIN_NICK = "DũngCTThầmYêuRiku"
TARGET_ROOM = "Vào Nghề"

sys.path.insert(0, str(Path(__file__).parent))
from farm import FarmCoordinator

class LogFarm:
    def __init__(self):
        self.coord = FarmCoordinator()
        self.main_money = 0
        self.main_start = 0
        self.main_wins = 0
        self.main_matches = 0
        self.running = True

    def log(self, role, msg, style="white"):
        ts = time.strftime("%H:%M:%S")
        tag = f"[bold cyan]MAIN[/]" if role == "main" else f"[magenta]PUP [/]"
        console.print(f"[dim]{ts}[/] {tag} [{style}]{msg}[/]")

    def run(self):
        console.print(Panel(
            f"[bold red]CHEST VALUE EXPLOIT FARM[/]\n"
            f"Main: [cyan]{MAIN_ACCOUNT}[/] | Room: [yellow]{TARGET_ROOM}[/]\n"
            f"Strategy: puppet bids 100, main bids 55-75% chest value",
            border_style="red"
        ))

        # Phase 1: Register puppet
        console.print("\n[yellow]Registering puppet...[/]")
        puppet = self.coord.gen_puppet_account(1)
        ok = self.coord.register_account(puppet['account'], puppet['password'], puppet['nickname'])
        console.print(f"  Puppet [cyan]{puppet['account']}[/] → {'[green]OK[/]' if ok else '[red]FAIL[/]'}")

        # Phase 2: Generate scripts
        main_script = self.coord.create_puppet_script(MAIN_ACCOUNT, MAIN_PASSWORD, MAIN_NICK, "main")
        puppet_script = self.coord.create_puppet_script(puppet['account'], puppet['password'], puppet['nickname'], "puppet")

        # Phase 3: Launch
        console.print("\n[yellow]Launching bots...[/]")
        main_proc = self._launch("main", MAIN_ACCOUNT, main_script)
        puppet_proc = self._launch("puppet", puppet['account'], puppet_script)
        console.print(f"  Main PID=[green]{main_proc.pid}[/] | Puppet PID=[green]{puppet_proc.pid}[/]")
        console.print("[green]Running! Ctrl+C to stop.[/]\n")

        # Phase 4: Monitor
        mt = threading.Thread(target=self._reader, args=("main", main_proc), daemon=True)
        pt = threading.Thread(target=self._reader, args=("puppet", puppet_proc), daemon=True)
        mt.start(); pt.start()

        try:
            while self.running:
                time.sleep(1)
                if main_proc.poll() is not None and puppet_proc.poll() is not None:
                    console.print("[red]Both bots died![/]")
                    break
        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
            console.print("\n[yellow]Stopping...[/]")
            for p in [main_proc, puppet_proc]:
                if p.poll() is None:
                    p.terminate()
                    try: p.wait(3)
                    except: p.kill()

            profit = self.main_money - self.main_start
            console.print(Panel(
                f"Balance: [bold]{self._fmt(self.main_money)}[/]\n"
                f"Profit:  [{'green' if profit>=0 else 'red'}]{'+' if profit>=0 else ''}{self._fmt(profit)}[/]\n"
                f"Wins:    {self.main_wins}/{self.main_matches}",
                title="[bold]Session End", border_style="cyan"
            ))

    def _launch(self, role, account, script):
        d = f"/tmp/bot_{account}"
        os.makedirs(d, exist_ok=True)
        with open(f"{d}/bot.gd", 'w') as f: f.write(script)
        with open(f"{d}/main.tscn", 'w') as f: f.write('[gd_scene format=4]\n[node name="Main" type="Node"]\n')
        with open(f"{d}/project.godot", 'w') as f:
            f.write('; Engine configuration file.\nconfig_version=5\n\n[application]\nconfig/name="Bot"\nrun/main_scene="res://main.tscn"\n\n[autoload]\nNetworkManager="*res://bot.gd"\n')
        return subprocess.Popen([GODOT_BIN, "--headless"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)

    def _reader(self, role, proc):
        while self.running and proc.poll() is None:
            try:
                line = proc.stdout.readline().strip()
                if not line: continue
                self._parse(role, line)
            except: break

    def _parse(self, role, line):
        if "ERROR" in line and "Parse" in line:
            self.log(role, line, "bold red")
            return
        if "Connecting" in line:
            self.log(role, "Connecting to server...")
        elif "Connected" in line:
            m = re.search(r"ID=(\d+)", line)
            self.log(role, f"Connected (ID={m.group(1) if m else '?'})", "green")
        elif "Logged in" in line:
            self.log(role, "Logged in!", "bold green")
        elif "Synced" in line:
            m = re.search(r"money=(\d+).*name=(.+)", line)
            if m:
                money = int(m.group(1))
                name = m.group(2).strip()
                if role == "main":
                    self.main_money = money
                    if self.main_start == 0: self.main_start = money
                self.log(role, f"Synced: {name} | Money: {self._fmt(money)}", "cyan")
        elif "Money=" in line:
            m = re.search(r"Money=(\d+)", line)
            if m:
                money = int(m.group(1))
                if role == "main":
                    self.main_money = money
                self.log(role, f"Money updated: {self._fmt(money)}")
        elif "Queuing" in line:
            self.log(role, f"Queuing for {TARGET_ROOM}...", "yellow")
        elif "Matched with" in line:
            m = re.search(r"Matched with (\d+)", line)
            self.log(role, f"Matched with {m.group(1) if m else '?'} players!", "blue")
        elif "MATCH START" in line:
            if role == "main": self.main_matches += 1
            self.log(role, f"═══ MATCH #{self.main_matches} STARTED ═══", "bold blue")
        elif "CHEST VALUE" in line or "Chest value" in line:
            m = re.search(r"(?:LEAKED|value):\s*(\d+)", line)
            val = int(m.group(1)) if m else 0
            if role == "main":
                self.log(role, f"★ CHEST VALUE LEAKED: {self._fmt(val)} ★", "bold red")
            else:
                self.log(role, f"Chest value: {self._fmt(val)} → bidding 100 (sacrifice)", "dim magenta")
        elif "BID:" in line:
            m = re.search(r"BID:\s*(\d+).*chest=(\d+)", line)
            if m:
                bid, chest = int(m.group(1)), int(m.group(2))
                if role == "main":
                    profit = chest - bid
                    self.log(role, f"BID {self._fmt(bid)} | chest={self._fmt(chest)} | expected profit: +{self._fmt(profit)}", "bold yellow")
                else:
                    self.log(role, f"BID {self._fmt(bid)} (sacrifice)", "dim")
        elif "Round" in line and role != "puppet":
            m = re.search(r"Round\s*(\d+)", line)
            if m:
                self.log(role, f"── Round {m.group(1)} ──", "blue")
        elif "WON" in line:
            if role == "main":
                self.main_wins += 1
                profit = self.main_money - self.main_start
                self.log(role, f"★★★ WON! Total P/L: {'+' if profit>=0 else ''}{self._fmt(profit)} | W/M: {self.main_wins}/{self.main_matches} ★★★", "bold green")
            else:
                self.log(role, "Won (puppet)", "dim green")
        elif "Lost" in line:
            if role == "main":
                self.log(role, "Lost this match", "red")
        elif "Rejected" in line or "same IP" in line:
            self.log(role, "IP BLOCKED - same IP as other bot!", "bold red")
        elif "KICKED" in line:
            self.log(role, f"KICKED: {line}", "bold red")
        elif "Disconnected" in line or "Failed" in line:
            self.log(role, "Disconnected, reconnecting...", "yellow")
        elif "Online:" in line:
            m = re.search(r"Online:\s*(\d+)", line)
            if m:
                self.log(role, f"Players online: {m.group(1)}", "dim")
        elif "BROADCAST" in line:
            self.log(role, line, "dim")
        elif "Server:" in line:
            self.log(role, line, "yellow")

    def _fmt(self, n):
        n = int(n)
        s = str(abs(n))
        out, c = "", 0
        for i in range(len(s)-1, -1, -1):
            out = s[i] + out; c += 1
            if c == 3 and i > 0: out = "." + out; c = 0
        return ("-" if n < 0 else "") + out


if __name__ == "__main__":
    LogFarm().run()
