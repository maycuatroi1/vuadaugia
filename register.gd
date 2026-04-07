extends Node

const PORT = 11111
const SERVER_IP = "103.67.197.142"
const PHIEN_BAN_GAME = "v1.21"

var cac_tran_dang_danh = {}
var nguoi_choi_thuoc_tran = {}
var bo_dem_id_tran = 0
var peer = ENetMultiplayerPeer.new()
var players_actually_in_battle = []
var connected_players = {}
const FILE_DU_LIEU = "user://ho_so_dai_gia.json"
var du_lieu_may_chu = {}
var lich_su_chat_lobby: Array = []
var ip_nguoi_choi = {}
var thong_bao_dang_cho = {}
var waiting_rooms = {}
var room_wait_times = {}
var got_response = false

var reg_account = "binhbumpro"
var reg_password = "binhna123"
var reg_nickname = "DũngCTThầmYêuRiku"

func _ready():
	print("=== VUA DAU GIA - REG CLIENT ===")
	print("Account: ", reg_account)
	print("Nickname: ", reg_nickname)

	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(_on_failed)
	multiplayer.server_disconnected.connect(_on_disconnected)

	peer = ENetMultiplayerPeer.new()
	var err = peer.create_client(SERVER_IP, PORT)
	if err != OK:
		print("[ERROR] ", err)
		get_tree().quit(1)
		return
	multiplayer.multiplayer_peer = peer
	print("[INFO] Connecting...")

func _on_connected():
	print("[OK] Connected! ID: ", multiplayer.get_unique_id())
	var pass_hash = reg_password.sha256_text()
	print("[INFO] Sending register RPC...")
	rpc_id(1, "register_player_on_server",
		str(reg_account),
		str(pass_hash),
		str(reg_nickname),
		int(0),
		str("register"),
		str(PHIEN_BAN_GAME)
	)
	print("[INFO] RPC sent, waiting...")

func _on_failed():
	print("[ERROR] Connection failed!")
	get_tree().quit(1)

func _on_disconnected():
	print("[INFO] Disconnected")
	if not got_response:
		print("[WARN] No response - possible version mismatch")
	get_tree().quit(0)

@rpc("authority", "call_local", "reliable")
func dong_bo_du_lieu_ve_client(uid_goc, tien_goc, ho_so_goc, avatar_goc, ten_goc):
	got_response = true
	print("[DATA] UID:", uid_goc, " Money:", tien_goc, " Name:", ten_goc)

@rpc("any_peer", "call_remote", "reliable")
func register_player_on_server(p_account: String, p_password: String, p_name: String, p_avatar: int, loai_yeu_cau: String, p_version: String = "v1.21"):
	pass

@rpc("authority", "call_local", "reliable")
func dong_bo_ho_so_tu_server(ho_so_chuan):
	pass

@rpc("authority", "call_local", "reliable")
func dong_bo_tien_tu_server(tien_chuan):
	pass

@rpc("any_peer", "call_remote", "reliable")
func dang_ky_tim_tran(ten_phong):
	pass

@rpc("any_peer", "call_remote", "reliable")
func huy_tim_tran_server():
	pass

@rpc("authority", "call_local", "reliable")
func nhan_danh_sach_phong(danh_sach_moi):
	pass

@rpc("authority", "call_local", "reliable")
func lenh_vao_tran_dong_loat():
	pass

@rpc("any_peer", "call_remote", "reliable")
func gui_ho_so_len_server(p_acc, p_name, p_avatar, _p_matches, _p_win_rate, _p_chests, _p_max_profit, _p_max_loss):
	pass

@rpc("any_peer", "call_remote", "reliable")
func roi_khoi_tran_dau():
	pass

@rpc("any_peer", "call_remote", "reliable")
func cap_nhat_avatar_tren_server(moi_index: int):
	pass

@rpc("any_peer", "call_remote", "reliable")
func yeu_cau_dong_bo_bxh_tu_database():
	pass

@rpc("authority", "call_remote", "reliable")
func cap_nhat_dict_bxh(data_moi: Dictionary):
	pass

@rpc("authority", "call_local", "reliable")
func thong_bao_trung_ten(noi_dung: String):
	got_response = true
	print("")
	print("========================================")
	print("  SERVER: ", noi_dung)
	print("========================================")
	await get_tree().create_timer(1.0).timeout
	get_tree().quit(0)

@rpc("authority", "call_local", "reliable")
func chap_nhan_dang_ky():
	got_response = true
	print("")
	print("========================================")
	print("  DANG KY THANH CONG!")
	print("  Account: ", reg_account)
	print("  Nickname: ", reg_nickname)
	print("========================================")
	await get_tree().create_timer(1.0).timeout
	get_tree().quit(0)

@rpc("authority", "call_local", "reliable")
func bi_da_khoi_server(ly_do: String):
	got_response = true
	print("[KICKED] ", ly_do)
	get_tree().quit(1)

@rpc("any_peer", "call_remote", "reliable")
func nhan_gia_tu_doi_thu_server(price):
	pass

@rpc("authority", "call_local", "reliable")
func client_nhan_ruong(items_data, total_val):
	pass

@rpc("authority", "call_local", "reliable")
func client_kich_hoat_dong_ho():
	pass

@rpc("authority", "unreliable")
func client_dong_bo_thoi_gian(thoi_gian_moi):
	pass

@rpc("authority", "call_local", "reliable")
func client_hien_thi_ket_qua(dict_gia, winner_id):
	pass

@rpc("authority", "call_local", "reliable")
func client_chuyen_vong():
	pass

@rpc("any_peer", "call_remote", "reliable")
func yeu_cau_gui_ruong_server():
	pass

@rpc("authority", "call_local", "reliable")
func cap_nhat_con_so_ccu(so_luong: int):
	pass

@rpc("any_peer", "call_remote", "reliable")
func gui_ccu_moi_nhat():
	pass

@rpc("any_peer", "call_local", "reliable")
func thong_bao_toan_server(msg: String):
	pass

@rpc("authority", "call_remote", "reliable")
func client_bi_tu_choi_ghep_tran():
	pass

@rpc("any_peer", "call_remote", "reliable")
func gui_tin_nhan_len_server(ten_nguoi_gui: String, noi_dung: String):
	pass

@rpc("authority", "call_local", "reliable")
func client_nhan_tin_nhan_moi(tin_nhan: Dictionary):
	pass

@rpc("any_peer", "call_remote", "reliable")
func xin_lich_su_chat():
	pass

@rpc("authority", "call_local", "reliable")
func client_nhan_toan_bo_lich_su(mang_lich_su: Array):
	pass

@rpc("any_peer", "call_remote", "reliable")
func xac_nhan_bo_cuoc_server():
	pass

@rpc("authority", "call_local", "reliable")
func client_xac_nhan_bo_cuoc(id_nguoi_bo):
	pass

@rpc("any_peer", "call_remote", "reliable")
func kiem_tra_id_dang_ky(p_account: String):
	pass

@rpc("authority", "call_remote", "reliable")
func yeu_cau_dat_ten_moi():
	pass

@rpc("any_peer", "call_remote", "reliable")
func khach_yeu_cau_vinh_danh_sau_tran():
	pass
