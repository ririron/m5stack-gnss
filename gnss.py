"""Drogger RWS.DC に BLE で接続して、受信データを処理する"""

import time

import bluetooth
import M5
from m5ble import M5BLE

DEVICE_PREFIX = "RWS.DC"

# Nordic UART Service(受信機が BLE 版ファームのときに使える)
UUID_SERVICE = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
UUID_TX = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"  # 受信機 -> M5

connected = False

chunk_buff = b""


def show(msg):
    print(msg)
    M5.Lcd.fillScreen(0x000000)
    M5.Lcd.setCursor(0, 0)
    M5.Lcd.print(msg)


def find_receiver(timeout_ms=10000):
    """名前で受信機を探して (アドレス種別, アドレス) を返す。なければ None。

    m5ble のスキャンは受信機の名前を拾えなかったので、自前で行う。
    """
    result = None
    done = False

    def on_scan(event, data):
        nonlocal result, done
        if event == 5:  # スキャン結果
            addr_type, addr, _, _, adv = data
            if M5BLE.decode_name(bytes(adv)).startswith(DEVICE_PREFIX):
                result = (addr_type, bytes(addr))
                raw.gap_scan(None)
        elif event == 6:  # スキャン終了
            done = True

    raw = bluetooth.BLE()
    raw.active(True)
    raw.irq(on_scan)
    raw.gap_scan(timeout_ms, 30000, 30000, True)
    while result is None and not done:
        time.sleep_ms(100)
    time.sleep_ms(200)
    return result


def handle_line(line):
    """1 行分(改行を除いた bytes)を受け取る"""
    print("line:", line)
    sep_line = line.split(b",")

    lat_dmm = float(sep_line[2])
    lat = (lat_dmm // 100) + (lat_dmm % 100) / 60

    lon_dmm = float(sep_line[4])
    lon = (lon_dmm // 100) + (lon_dmm % 100) / 60

    show("lat:" + str(lat) + "\nlon:" + str(lon))


def on_data(chunk):
    """受信機から届いた bytes を受け取る。1 回分が 1 行とは限らない"""
    # TODO(段階2): ここを自分で書く(届いた順につなぎ、1 行そろうたびに handle_line を呼ぶ)
    global chunk_buff
    chunk_buff = chunk_buff + chunk
    sep_list = chunk_buff.split(b"\r\n", 1)
    while len(sep_list) > 1:
        handle_line(sep_list[0])
        chunk_buff = sep_list[1]
        sep_list = chunk_buff.split(b"\r\n", 1)


def on_connected(client):
    global connected
    for service in client.get_services():
        print(service, list(client.get_characteristics(service)))
    connected = True


def on_disconnected(args):
    global connected
    connected = False
    show("disconnected")


def subscribe(client):
    """通知を有効にする(m5ble は自動でやらないので、CCCD に直接書く)"""
    handle = client._get_value_handle(UUID_TX, UUID_SERVICE)
    client._ble.gattc_write(client._server_conn_handle, handle + 1, b"\x01\x00", 1)


M5.begin()
M5.Lcd.setTextSize(2)

show("scanning...")
target = find_receiver()
while target is None:
    show("not found, retry...")
    target = find_receiver()

ble = M5BLE.Device()
ble.client.on_connected(on_connected)
ble.client.on_disconnected(on_disconnected)

show("connecting...")
ble.client.connect(*target)

try:
    while not connected:
        M5.update()
        time.sleep_ms(100)

    time.sleep_ms(500)
    subscribe(ble.client)
    show("connected")

    while connected:
        M5.update()
        if ble.client.any(UUID_TX, UUID_SERVICE):
            on_data(ble.client.read(UUID_TX, UUID_SERVICE))
        time.sleep_ms(20)
finally:
    ble.client.close()
    time.sleep_ms(200)
    ble.deinit()
