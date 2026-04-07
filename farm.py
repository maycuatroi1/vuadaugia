import subprocess
import sys
import os
import re
import time
import signal
import hashlib
import random
import string
import threading
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich.columns import Columns
from rich.progress import Progress, BarColumn, TextColumn, SpinnerColumn
from rich import box

console = Console()

GODOT_BIN = str(Path.home() / "Godot_v4.5.1-stable_linux.x86_64")
PROJECT_DIR = "/tmp/reg_project"
BOT_SCRIPT = Path(__file__).parent / "vuadaugia_bot.gd"
COLLUDE_SCRIPT = Path(__file__).parent / "puppet_bot.gd"

MAIN_ACCOUNT = "binhbumpro"
MAIN_PASSWORD = "binhna123"
MAIN_NICK = "DũngCTThầmYêuRiku"
TARGET_ROOM = "Vào Nghề"


@dataclass
class BotState:
    name: str
    role: str  # "main" | "puppet"
    account: str
    status: str = "INIT"
    money: int = 0
    start_money: int = 0
    matches: int = 0
    wins: int = 0
    chest_value: int = 0
    current_bid: int = 0
    current_round: int = 0
    last_line: str = ""
    process: Optional[subprocess.Popen] = field(default=None, repr=False)
    pid: int = 0
    uid: str = ""


class FarmCoordinator:
    def __init__(self):
        self.bots: list[BotState] = []
        self.main_bot: Optional[BotState] = None
        self.puppet_accounts: list[dict] = []
        self.log_lines: list[str] = []
        self.start_time = time.time()
        self.total_sessions_profit = 0
        self.running = True

    def gen_puppet_account(self, index: int) -> dict:
        suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        account = f"pup{index:02d}{suffix}"
        password = f"puppet{suffix}x"
        nickname = f"Bot{index:02d}_{suffix[:3]}"
        return {"account": account, "password": password, "nickname": nickname}

    def register_account(self, acc: str, pwd: str, nick: str) -> bool:
        reg_script = PROJECT_DIR + "/register_tmp.gd"
        pwd_hash = hashlib.sha256(pwd.encode()).hexdigest()

        with open(reg_script, 'w') as f:
            f.write(f'''extends Node

const PORT = 11111
const SERVER_IP = "103.67.197.142"
var peer: ENetMultiplayerPeer

func _ready():
    multiplayer.connected_to_server.connect(_on_ok)
    multiplayer.connection_failed.connect(func(): print("FAIL"); get_tree().quit(1))
    peer = ENetMultiplayerPeer.new()
    peer.create_client(SERVER_IP, PORT)
    multiplayer.multiplayer_peer = peer

func _on_ok():
    rpc_id(1, "register_player_on_server", "{acc}", "{pwd_hash}", "{nick}", 0, "register", "v1.21")

''' + self._get_rpc_stubs_register() + '''
@rpc("authority","call_local","reliable")
func chap_nhan_dang_ky():
    print("REG_OK")
    await get_tree().create_timer(1.0).timeout
    get_tree().quit(0)

@rpc("authority","call_local","reliable")
func thong_bao_trung_ten(msg: String):
    print("REG_MSG:" + msg)
    await get_tree().create_timer(0.5).timeout
    get_tree().quit(0)

@rpc("authority","call_local","reliable")
func dong_bo_du_lieu_ve_client(a,b,c,d,e):
    pass
''')

        proj = PROJECT_DIR + "/project.godot"
        with open(proj, 'w') as f:
            f.write('; Engine configuration file.\nconfig_version=5\n\n[application]\nconfig/name="Reg"\nrun/main_scene="res://main.tscn"\n\n[autoload]\nNetworkManager="*res://register_tmp.gd"\n')

        result = subprocess.run(
            [GODOT_BIN, "--headless", "--quit-after", "15"],
            cwd=PROJECT_DIR, capture_output=True, text=True, timeout=20
        )
        output = result.stdout + result.stderr
        if "REG_OK" in output:
            return True
        if "đã tồn tại" in output:
            return True
        return False

    def _get_rpc_stubs_register(self):
        return '''
@rpc("any_peer","call_remote","reliable")
func register_player_on_server(a:String,b:String,c:String,d:int,e:String,f:String="v1.21"):
    pass
@rpc("authority","call_local","reliable")
func dong_bo_ho_so_tu_server(a):
    pass
@rpc("authority","call_local","reliable")
func dong_bo_tien_tu_server(a):
    pass
@rpc("any_peer","call_remote","reliable")
func dang_ky_tim_tran(a):
    pass
@rpc("any_peer","call_remote","reliable")
func huy_tim_tran_server():
    pass
@rpc("authority","call_local","reliable")
func nhan_danh_sach_phong(a):
    pass
@rpc("authority","call_local","reliable")
func lenh_vao_tran_dong_loat():
    pass
@rpc("any_peer","call_remote","reliable")
func gui_ho_so_len_server(a,b,c,d,e,f,g,h):
    pass
@rpc("any_peer","call_remote","reliable")
func roi_khoi_tran_dau():
    pass
@rpc("any_peer","call_remote","reliable")
func cap_nhat_avatar_tren_server(a:int):
    pass
@rpc("any_peer","call_remote","reliable")
func yeu_cau_dong_bo_bxh_tu_database():
    pass
@rpc("authority","call_remote","reliable")
func cap_nhat_dict_bxh(a:Dictionary):
    pass
@rpc("authority","call_local","reliable")
func bi_da_khoi_server(a:String):
    pass
@rpc("any_peer","call_remote","reliable")
func nhan_gia_tu_doi_thu_server(a):
    pass
@rpc("authority","call_local","reliable")
func client_nhan_ruong(a,b):
    pass
@rpc("authority","call_local","reliable")
func client_kich_hoat_dong_ho():
    pass
@rpc("authority","unreliable")
func client_dong_bo_thoi_gian(a):
    pass
@rpc("authority","call_local","reliable")
func client_hien_thi_ket_qua(a,b):
    pass
@rpc("authority","call_local","reliable")
func client_chuyen_vong():
    pass
@rpc("any_peer","call_remote","reliable")
func yeu_cau_gui_ruong_server():
    pass
@rpc("authority","call_local","reliable")
func cap_nhat_con_so_ccu(a:int):
    pass
@rpc("any_peer","call_remote","reliable")
func gui_ccu_moi_nhat():
    pass
@rpc("any_peer","call_local","reliable")
func thong_bao_toan_server(a:String):
    pass
@rpc("authority","call_remote","reliable")
func client_bi_tu_choi_ghep_tran():
    pass
@rpc("any_peer","call_remote","reliable")
func gui_tin_nhan_len_server(a:String,b:String):
    pass
@rpc("authority","call_local","reliable")
func client_nhan_tin_nhan_moi(a:Dictionary):
    pass
@rpc("any_peer","call_remote","reliable")
func xin_lich_su_chat():
    pass
@rpc("authority","call_local","reliable")
func client_nhan_toan_bo_lich_su(a:Array):
    pass
@rpc("any_peer","call_remote","reliable")
func xac_nhan_bo_cuoc_server():
    pass
@rpc("authority","call_local","reliable")
func client_xac_nhan_bo_cuoc(a):
    pass
@rpc("any_peer","call_remote","reliable")
func kiem_tra_id_dang_ky(a:String):
    pass
@rpc("authority","call_remote","reliable")
func yeu_cau_dat_ten_moi():
    pass
@rpc("any_peer","call_remote","reliable")
func khach_yeu_cau_vinh_danh_sau_tran():
    pass
'''

    def _get_rpc_stubs_bot(self):
        return '''
@rpc("any_peer","call_remote","reliable")
func register_player_on_server(a:String,b:String,c:String,d:int,e:String,f:String="v1.21"):
    pass
@rpc("any_peer","call_remote","reliable")
func dang_ky_tim_tran(a):
    pass
@rpc("any_peer","call_remote","reliable")
func huy_tim_tran_server():
    pass
@rpc("any_peer","call_remote","reliable")
func gui_ho_so_len_server(a,b,c,d,e,f,g,h):
    pass
@rpc("any_peer","call_remote","reliable")
func roi_khoi_tran_dau():
    pass
@rpc("any_peer","call_remote","reliable")
func cap_nhat_avatar_tren_server(a:int):
    pass
@rpc("any_peer","call_remote","reliable")
func yeu_cau_dong_bo_bxh_tu_database():
    pass
@rpc("any_peer","call_remote","reliable")
func nhan_gia_tu_doi_thu_server(a):
    pass
@rpc("any_peer","call_remote","reliable")
func yeu_cau_gui_ruong_server():
    pass
@rpc("any_peer","call_remote","reliable")
func gui_ccu_moi_nhat():
    pass
@rpc("any_peer","call_remote","reliable")
func gui_tin_nhan_len_server(a:String,b:String):
    pass
@rpc("any_peer","call_remote","reliable")
func xin_lich_su_chat():
    pass
@rpc("any_peer","call_remote","reliable")
func xac_nhan_bo_cuoc_server():
    pass
@rpc("any_peer","call_remote","reliable")
func kiem_tra_id_dang_ky(a:String):
    pass
@rpc("any_peer","call_remote","reliable")
func khach_yeu_cau_vinh_danh_sau_tran():
    pass
@rpc("authority","call_local","reliable")
func dong_bo_ho_so_tu_server(a):
    pass
@rpc("authority","call_local","reliable")
func client_nhan_tin_nhan_moi(a:Dictionary):
    pass
@rpc("authority","call_local","reliable")
func client_nhan_toan_bo_lich_su(a:Array):
    pass
@rpc("authority","call_remote","reliable")
func yeu_cau_dat_ten_moi():
    pass
'''

    def create_puppet_script(self, account: str, password: str, nickname: str, role: str = "puppet"):
        pwd_hash = hashlib.sha256(password.encode()).hexdigest()

        bid_logic = ""
        if role == "puppet":
            bid_logic = '''
func _calc_bid() -> int:
    return 100

func _on_chest(items, val):
    chest_val = int(val)
    print("[PUPPET] Chest value: ", chest_val, " → will bid minimum 100")
    await get_tree().create_timer(randf_range(3.0, 8.0)).timeout
    if not bid_done and playing:
        bid_done = true
        rpc_id(1, "nhan_gia_tu_doi_thu_server", 100)
        print("[PUPPET] Bid: 100 (sacrifice for main)")
'''
        else:
            bid_logic = '''
func _calc_bid() -> int:
    if chest_val <= 0:
        return 500
    var r = 0.0
    match vong:
        1: r = 0.55
        2: r = 0.60
        3: r = 0.65
        4: r = 0.70
        _: r = 0.75
    var b = int(chest_val * r)
    if b > money: b = int(money * 0.8)
    b = int(b / 100) * 100
    if b <= 0: b = 100
    return b

func _on_chest(items, val):
    chest_val = int(val)
    print("[MAIN] CHEST VALUE LEAKED: ", chest_val)
    await get_tree().create_timer(randf_range(2.0, 4.0)).timeout
    _do_bid()
'''

        return f'''extends Node

const PORT = 11111
const SERVER_IP = "103.67.197.142"
var peer: ENetMultiplayerPeer
var logged = false
var playing = false
var queued = false
var bid_done = false
var money = 0
var chest_val = 0
var vong = 1
var wins = 0
var matches = 0
var requeue_t = 0.0
var match_t = 0.0
var account = "{account}"
var pwd_hash = "{pwd_hash}"
var nick = "{nickname}"
var role = "{role}"
var room = "{TARGET_ROOM}"

func _ready():
    multiplayer.connected_to_server.connect(_on_conn)
    multiplayer.connection_failed.connect(_on_fail)
    multiplayer.server_disconnected.connect(_on_disc)
    _connect()

func _connect():
    if peer != null: peer.close()
    peer = ENetMultiplayerPeer.new()
    var e = peer.create_client(SERVER_IP, PORT)
    if e != OK:
        print("[%s] Connect error, retry 5s" % role.to_upper())
        await get_tree().create_timer(5.0).timeout
        _connect()
        return
    multiplayer.multiplayer_peer = peer
    print("[%s] Connecting..." % role.to_upper())

func _on_conn():
    print("[%s] Connected ID=%d" % [role.to_upper(), multiplayer.get_unique_id()])
    rpc_id(1, "register_player_on_server", account, pwd_hash, nick, 0, "login", "v1.21")

func _on_fail():
    print("[%s] Failed, retry 5s" % role.to_upper())
    await get_tree().create_timer(5.0).timeout
    _connect()

func _on_disc():
    print("[%s] Disconnected, retry 3s" % role.to_upper())
    logged = false; playing = false; queued = false
    await get_tree().create_timer(3.0).timeout
    _connect()

func _queue():
    if playing or queued or not logged: return
    print("[%s] Queuing: %s" % [role.to_upper(), room])
    queued = true; requeue_t = 0.0
    rpc_id(1, "dang_ky_tim_tran", room)

func _do_bid():
    if bid_done or not playing: return
    var b = _calc_bid()
    bid_done = true
    rpc_id(1, "nhan_gia_tu_doi_thu_server", b)
    print("[%s] BID: %d (chest=%d)" % [role.to_upper(), b, chest_val])

func _end_match():
    rpc_id(1, "roi_khoi_tran_dau")
    playing = false; queued = false; bid_done = false
    chest_val = 0; vong = 1; match_t = 0.0; requeue_t = 0.0
    await get_tree().create_timer(3.0).timeout
    _queue()

func _process(delta):
    if not logged: return
    if not playing and not queued:
        requeue_t += delta
        if requeue_t > 6.0:
            requeue_t = 0.0
            _queue()
    if playing:
        match_t += delta
        if match_t > 300.0:
            print("[%s] Match timeout" % role.to_upper())
            _end_match()

{bid_logic}

''' + self._get_rpc_stubs_bot() + f'''

@rpc("authority","call_local","reliable")
func chap_nhan_dang_ky():
    logged = true
    print("[%s] Logged in OK!" % role.to_upper())
    await get_tree().create_timer(2.0).timeout
    _queue()

@rpc("authority","call_local","reliable")
func thong_bao_trung_ten(msg: String):
    print("[%s] Server: %s" % [role.to_upper(), msg])

@rpc("authority","call_local","reliable")
func dong_bo_du_lieu_ve_client(uid, tien, ho_so, ava, ten):
    money = int(tien)
    print("[%s] Synced: money=%d name=%s" % [role.to_upper(), money, str(ten)])

@rpc("authority","call_local","reliable")
func dong_bo_tien_tu_server(t):
    money = int(t)
    print("[%s] Money=%d" % [role.to_upper(), money])

@rpc("authority","call_local","reliable")
func nhan_danh_sach_phong(d):
    print("[%s] Matched with %d players" % [role.to_upper(), d.size()])

@rpc("authority","call_local","reliable")
func lenh_vao_tran_dong_loat():
    print("[%s] MATCH START!" % role.to_upper())
    playing = true; queued = false; bid_done = false; vong = 1; match_t = 0.0
    matches += 1
    await get_tree().create_timer(1.5).timeout
    rpc_id(1, "yeu_cau_gui_ruong_server")

@rpc("authority","call_local","reliable")
func client_nhan_ruong(items, val):
    _on_chest(items, val)

@rpc("authority","call_local","reliable")
func client_kich_hoat_dong_ho():
    if not bid_done and playing:
        await get_tree().create_timer(randf_range(2.0, 6.0)).timeout
        _do_bid()

@rpc("authority","unreliable")
func client_dong_bo_thoi_gian(t):
    if int(t) <= 8 and not bid_done and playing:
        _do_bid()

@rpc("authority","call_local","reliable")
func client_hien_thi_ket_qua(prices, winner):
    var my_id = multiplayer.get_unique_id()
    if winner == my_id:
        wins += 1
        print("[%s] WON! chest=%d" % [role.to_upper(), chest_val])
    elif winner > 0:
        print("[%s] Lost. winner=%d" % [role.to_upper(), winner])
    else:
        print("[%s] No winner yet" % role.to_upper())
    if winner > 0:
        await get_tree().create_timer(5.0).timeout
        _end_match()

@rpc("authority","call_local","reliable")
func client_chuyen_vong():
    vong += 1; bid_done = false
    print("[%s] Round %d" % [role.to_upper(), vong])
    if vong > 5:
        await get_tree().create_timer(3.0).timeout
        _end_match()
        return
    await get_tree().create_timer(randf_range(2.0, 5.0)).timeout
    if not bid_done and playing:
        _do_bid()

@rpc("authority","call_remote","reliable")
func cap_nhat_dict_bxh(d: Dictionary):
    pass

@rpc("authority","call_local","reliable")
func cap_nhat_con_so_ccu(n: int):
    print("[%s] Online: %d" % [role.to_upper(), n])

@rpc("any_peer","call_local","reliable")
func thong_bao_toan_server(m: String):
    print("[%s] BROADCAST: %s" % [role.to_upper(), m])

@rpc("authority","call_remote","reliable")
func client_bi_tu_choi_ghep_tran():
    print("[%s] Rejected (same IP?)" % role.to_upper())
    queued = false
    await get_tree().create_timer(15.0).timeout
    _queue()

@rpc("authority","call_local","reliable")
func client_xac_nhan_bo_cuoc(id):
    print("[%s] Player %s forfeited" % [role.to_upper(), str(id)])

@rpc("authority","call_local","reliable")
func bi_da_khoi_server(msg: String):
    print("[%s] KICKED: %s" % [role.to_upper(), msg])
    logged = false; playing = false
'''

    def launch_bot(self, script_content: str, bot_state: BotState) -> subprocess.Popen:
        bot_dir = f"/tmp/bot_{bot_state.account}"
        os.makedirs(bot_dir, exist_ok=True)

        with open(f"{bot_dir}/bot.gd", 'w') as f:
            f.write(script_content)

        with open(f"{bot_dir}/main.tscn", 'w') as f:
            f.write('[gd_scene format=4]\n[node name="Main" type="Node"]\n')

        with open(f"{bot_dir}/project.godot", 'w') as f:
            f.write('; Engine configuration file.\nconfig_version=5\n\n[application]\nconfig/name="Bot"\nrun/main_scene="res://main.tscn"\n\n[autoload]\nNetworkManager="*res://bot.gd"\n')

        proc = subprocess.Popen(
            [GODOT_BIN, "--headless"],
            cwd=bot_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        bot_state.process = proc
        bot_state.pid = proc.pid
        return proc

    def parse_bot_output(self, bot: BotState, line: str):
        line = line.strip()
        if not line:
            return
        bot.last_line = line

        self.log_lines.append(f"[{bot.name}] {line}")
        if len(self.log_lines) > 80:
            self.log_lines = self.log_lines[-80:]

        if "Connecting" in line:
            bot.status = "CONNECTING"
        if "Connected" in line:
            bot.status = "CONNECTED"
        if "Logged in" in line:
            bot.status = "ONLINE"
        if "Queuing" in line:
            bot.status = "QUEUING"
        if "MATCH START" in line:
            bot.status = "FIGHTING"
            bot.current_round = 1
        if "Matched with" in line:
            bot.status = "MATCHED"
        if "CHEST VALUE" in line or "Chest value:" in line:
            m = re.search(r"(?:LEAKED|value):\s*(\d+)", line)
            if m:
                bot.chest_value = int(m.group(1))
            bot.status = "EXPLOITING" if bot.role == "main" else "SACRIFICING"
        if "BID:" in line:
            m = re.search(r"BID:\s*(\d+)", line)
            if m:
                bot.current_bid = int(m.group(1))
        if "Round" in line:
            m = re.search(r"Round\s*(\d+)", line)
            if m:
                bot.current_round = int(m.group(1))
        if "WON" in line:
            bot.wins += 1
            bot.status = "WON"
        if "Lost" in line:
            bot.status = "LOST"
        if "Money=" in line or "money=" in line:
            m = re.search(r"[Mm]oney=(\d+)", line)
            if m:
                bot.money = int(m.group(1))
                if bot.start_money == 0:
                    bot.start_money = bot.money
        if "Synced" in line and "money=" in line:
            m = re.search(r"money=(\d+)", line)
            if m:
                bot.money = int(m.group(1))
                if bot.start_money == 0:
                    bot.start_money = bot.money
        if "Online:" in line:
            m = re.search(r"Online:\s*(\d+)", line)
            if m:
                pass
        if "Disconnected" in line or "Failed" in line:
            bot.status = "RECONNECTING"
        if "KICKED" in line:
            bot.status = "KICKED"
        if "Rejected" in line or "same IP" in line:
            bot.status = "IP BLOCKED"
        if "timeout" in line.lower() and "Match" in line:
            bot.status = "TIMEOUT"
            bot.matches += 1

    def render(self):
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=5),
            Layout(name="body"),
            Layout(name="log", size=14)
        )
        layout["body"].split_row(
            Layout(name="bots", ratio=3),
            Layout(name="stats", ratio=2)
        )

        elapsed = int(time.time() - self.start_time)
        mins = elapsed // 60
        secs = elapsed % 60

        main_money = self.main_bot.money if self.main_bot else 0
        main_start = self.main_bot.start_money if self.main_bot else 0
        profit = main_money - main_start
        p_sign = "+" if profit >= 0 else ""
        p_color = "green" if profit >= 0 else "red"

        top1_need = 21_156_376
        progress_pct = (main_money / top1_need * 100) if top1_need > 0 else 0

        header = Text()
        header.append("  VUA ĐẤU GIÁ - COLLUDING FARM BOT ", style="bold white on red")
        header.append(f"\n  Runtime: {mins:02d}:{secs:02d}", style="dim")
        header.append(f"  │  Main Balance: ", style="white")
        header.append(f"{self._fmt(main_money)}", style=f"bold {p_color}")
        header.append(f"  │  Session: ", style="white")
        header.append(f"{p_sign}{self._fmt(profit)}", style=p_color)
        header.append(f"  │  Top1 Progress: ", style="white")
        header.append(f"{progress_pct:.1f}%", style="cyan")
        header.append(f" ({self._fmt(main_money)}/{self._fmt(top1_need)})", style="dim")
        layout["header"].update(Panel(header, style="red"))

        bot_table = Table(box=box.ROUNDED, show_lines=True)
        bot_table.add_column("Role", style="bold", width=8)
        bot_table.add_column("Account", width=16)
        bot_table.add_column("Status", width=14)
        bot_table.add_column("Money", width=14, justify="right")
        bot_table.add_column("P/L", width=12, justify="right")
        bot_table.add_column("W/M", width=8)
        bot_table.add_column("Chest", width=12, justify="right")
        bot_table.add_column("Bid", width=10, justify="right")
        bot_table.add_column("Rnd", width=4)

        status_styles = {
            "CONNECTING": "yellow", "CONNECTED": "cyan", "ONLINE": "green",
            "QUEUING": "yellow", "MATCHED": "blue", "FIGHTING": "blue",
            "EXPLOITING": "bold red", "SACRIFICING": "bold magenta",
            "WON": "bold green", "LOST": "red", "RECONNECTING": "yellow",
            "KICKED": "bold red", "IP BLOCKED": "bold red", "TIMEOUT": "red"
        }

        for bot in self.bots:
            role_style = "bold cyan" if bot.role == "main" else "dim"
            st = status_styles.get(bot.status, "white")
            pl = bot.money - bot.start_money if bot.start_money > 0 else 0
            pl_s = f"[green]+{self._fmt(pl)}[/]" if pl >= 0 else f"[red]{self._fmt(pl)}[/]"
            chest_s = f"[bold red]{self._fmt(bot.chest_value)}[/]" if bot.chest_value > 0 else "[dim]-[/]"
            bid_s = self._fmt(bot.current_bid) if bot.current_bid > 0 else "[dim]-[/]"

            bot_table.add_row(
                f"[{role_style}]{bot.role.upper()}[/]",
                bot.account,
                f"[{st}]{bot.status}[/]",
                self._fmt(bot.money),
                pl_s,
                f"{bot.wins}/{bot.matches}",
                chest_s,
                bid_s,
                str(bot.current_round) if bot.current_round > 0 else "-"
            )

        layout["bots"].update(Panel(bot_table, title="[bold]Bot Fleet", border_style="cyan"))

        info_table = Table(show_header=False, box=box.SIMPLE, padding=(0, 1))
        info_table.add_column("K", style="cyan", width=16)
        info_table.add_column("V", style="white")
        info_table.add_row("Target", "TOP 1")
        info_table.add_row("Current #1", f"NamẾch ({self._fmt(top1_need)})")
        info_table.add_row("Our Balance", f"[bold]{self._fmt(main_money)}[/]")
        info_table.add_row("Gap to #1", f"[yellow]{self._fmt(top1_need - main_money)}[/]")
        info_table.add_row("─" * 16, "─" * 20)
        info_table.add_row("[bold]Exploit", "[bold red]VULN-002[/]")
        info_table.add_row("Method", "Chest value leak")
        info_table.add_row("Edge", "Perfect information")
        info_table.add_row("─" * 16, "─" * 20)
        info_table.add_row("[bold]Strategy", "Colluding bots")
        info_table.add_row("Main bids", "[green]55-75% chest[/]")
        info_table.add_row("Puppets bid", "[red]100 (minimum)[/]")
        info_table.add_row("Win rate", "[bold green]~100%[/]")

        total_wins = sum(b.wins for b in self.bots if b.role == "main")
        total_matches = sum(b.matches for b in self.bots if b.role == "main")
        if total_matches > 0:
            info_table.add_row("Actual WR", f"{total_wins}/{total_matches} ({total_wins/total_matches*100:.0f}%)")

        layout["stats"].update(Panel(info_table, title="[bold yellow]Mission", border_style="yellow"))

        log_text = Text()
        for l in self.log_lines[-12:]:
            if "EXPLOIT" in l or "LEAKED" in l or "CHEST" in l.upper():
                log_text.append(l + "\n", style="bold red")
            elif "WON" in l:
                log_text.append(l + "\n", style="bold green")
            elif "Lost" in l:
                log_text.append(l + "\n", style="red")
            elif "MAIN" in l:
                log_text.append(l + "\n", style="cyan")
            elif "PUPPET" in l:
                log_text.append(l + "\n", style="dim magenta")
            elif "BID" in l:
                log_text.append(l + "\n", style="yellow")
            else:
                log_text.append(l + "\n", style="dim")

        layout["log"].update(Panel(log_text, title="[bold]Live Feed", border_style="dim"))
        return layout

    def _fmt(self, n):
        n = int(n)
        s = str(abs(n))
        out = ""
        c = 0
        for i in range(len(s) - 1, -1, -1):
            out = s[i] + out
            c += 1
            if c == 3 and i > 0:
                out = "." + out
                c = 0
        return ("-" if n < 0 else "") + out


def reader_thread(bot: BotState, coordinator: FarmCoordinator):
    while coordinator.running and bot.process and bot.process.poll() is None:
        try:
            line = bot.process.stdout.readline()
            if line:
                coordinator.parse_bot_output(bot, line)
        except Exception:
            break


def main():
    if not Path(GODOT_BIN).exists():
        console.print("[red]Godot not found![/] Run the registration script first.")
        sys.exit(1)

    coord = FarmCoordinator()

    console.print(Panel(
        "[bold red]COLLUDING FARM STRATEGY[/]\n\n"
        "[yellow]Phase 1:[/] Register 1 puppet account\n"
        "[yellow]Phase 2:[/] Launch main + puppet bots\n"
        "[yellow]Phase 3:[/] Both queue same room\n"
        "[yellow]Phase 4:[/] Puppet bids 100, main bids optimal\n"
        "[yellow]Phase 5:[/] Main wins every match → climb to TOP 1\n\n"
        f"[cyan]Main account:[/] {MAIN_ACCOUNT}\n"
        f"[cyan]Target:[/] TOP 1 (need 21.156.376)\n"
        f"[cyan]Room:[/] {TARGET_ROOM}\n\n"
        "[dim]Note: Same IP → puppet may get blocked in same room.\n"
        "If blocked, main still farms with chest value exploit vs real players.[/]",
        title="[bold white on red] EXPLOIT FARM ",
        border_style="red"
    ))

    # Phase 1: Register puppet
    console.print("\n[yellow]Phase 1: Registering puppet account...[/]")
    puppet_info = coord.gen_puppet_account(1)
    console.print(f"  Account: [cyan]{puppet_info['account']}[/] Nick: [cyan]{puppet_info['nickname']}[/]")

    ok = coord.register_account(puppet_info['account'], puppet_info['password'], puppet_info['nickname'])
    if ok:
        console.print("  [green]Puppet registered OK![/]")
    else:
        console.print("  [yellow]Puppet reg failed, will use main bot only with chest exploit[/]")

    time.sleep(1)

    # Phase 2: Launch bots
    console.print("\n[yellow]Phase 2: Launching bots...[/]")

    main_state = BotState(name="MAIN", role="main", account=MAIN_ACCOUNT)
    coord.bots.append(main_state)
    coord.main_bot = main_state

    main_script = coord.create_puppet_script(MAIN_ACCOUNT, MAIN_PASSWORD, MAIN_NICK, role="main")
    coord.launch_bot(main_script, main_state)
    console.print(f"  [green]Main bot launched (PID {main_state.pid})[/]")

    puppet_state = BotState(name="PUP01", role="puppet", account=puppet_info['account'])
    coord.bots.append(puppet_state)

    puppet_script = coord.create_puppet_script(
        puppet_info['account'], puppet_info['password'], puppet_info['nickname'], role="puppet"
    )
    coord.launch_bot(puppet_script, puppet_state)
    console.print(f"  [magenta]Puppet bot launched (PID {puppet_state.pid})[/]")

    # Start reader threads
    threads = []
    for bot in coord.bots:
        t = threading.Thread(target=reader_thread, args=(bot, coord), daemon=True)
        t.start()
        threads.append(t)

    console.print("\n[green]All bots launched! Starting monitor...[/]")
    time.sleep(2)

    # Phase 3: Live monitor
    try:
        with Live(coord.render(), console=console, refresh_per_second=3, screen=True) as live:
            while coord.running:
                time.sleep(0.3)
                live.update(coord.render())

                all_dead = all(b.process.poll() is not None for b in coord.bots if b.process)
                if all_dead:
                    coord.log_lines.append("[SYSTEM] All bots died! Restarting...")
                    break

    except KeyboardInterrupt:
        pass
    finally:
        coord.running = False
        console.print("\n[yellow]Shutting down bots...[/]")
        for bot in coord.bots:
            if bot.process and bot.process.poll() is None:
                bot.process.terminate()
                try:
                    bot.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    bot.process.kill()

        main_money = coord.main_bot.money if coord.main_bot else 0
        main_start = coord.main_bot.start_money if coord.main_bot else 0
        profit = main_money - main_start

        console.print(Panel(
            f"[bold]Final Report[/]\n\n"
            f"Runtime: {int(time.time() - coord.start_time)}s\n"
            f"Main Balance: {coord._fmt(main_money)}\n"
            f"Session P/L: {'+'if profit>=0 else ''}{coord._fmt(profit)}\n"
            f"Main Wins: {coord.main_bot.wins if coord.main_bot else 0}\n",
            title="[bold]Session End",
            border_style="cyan"
        ))


if __name__ == "__main__":
    main()
