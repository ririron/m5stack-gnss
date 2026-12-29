import M5
import time
from m5ble import M5BLE

DEVICE_NAME = "M5Basic-BLE"

# Nordic UART Service (スマホの BLE アプリが認識しやすい UUID)
UUID_SERVICE = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
UUID_RX = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"  # スマホ -> M5
UUID_TX = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"  # M5 -> スマホ


def show(msg):
    print(msg)
    M5.Lcd.fillScreen(0x000000)
    M5.Lcd.setCursor(0, 0)
    M5.Lcd.print(msg)


def on_connected(args):
    server, client = args
    # TODO(ステップ2): つながったことが分かるようにする
    show("on connectded")


def on_disconnected(args):
    server, client = args
    # TODO(ステップ2): 切れたことが分かるようにする
    show("on disconnected")


def on_receive(args):
    server, client = args
    # TODO(ステップ3): スマホから届いたデータを読んで、表示して、返事をする
    if client.any(UUID_RX):
        data = client.read(UUID_RX)
        client.write(data, UUID_TX)
        show("on receive \n" + data.decode("utf-8"))


M5.begin()
M5.Lcd.setTextSize(2)

ble = M5BLE.Device(name=DEVICE_NAME, verbose=True)

# TODO(ステップ1): サービスを 1 つ登録する
#   - どの特性(characteristic)が必要?
#   - それぞれに read / write / notify のどれを許可する?
ble.server.add_service(
    UUID_SERVICE,
    [
        ble.server.create_characteristic(UUID_TX, notify=True, read=True),
        ble.server.create_characteristic(UUID_RX, write=True),
    ],
)

ble.server.on_connected(on_connected)
ble.server.on_disconnected(on_disconnected)
ble.server.on_receive(on_receive)
ble.server.start()

show("advertising...\n" + DEVICE_NAME)

while True:
    M5.update()
    time.sleep_ms(50)
