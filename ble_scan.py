"""周りの BLE 機器を 10 秒スキャンして、名前とサービス UUID を表示する(調査用)"""

import time

import bluetooth
from m5ble import M5BLE

IRQ_SCAN_RESULT = 5
IRQ_SCAN_DONE = 6
SCAN_MS = 10000

found = {}  # アドレス -> [名前, UUID の集合, 電波強度]
done = False


def on_ble(event, data):
    global done
    if event == IRQ_SCAN_RESULT:
        _, addr, _, rssi, adv = data
        info = found.setdefault(bytes(addr), ["", set(), rssi])
        adv = bytes(adv)
        info[0] = M5BLE.decode_name(adv) or info[0]
        info[1].update(str(u) for u in M5BLE.decode_services(adv))
        info[2] = rssi
    elif event == IRQ_SCAN_DONE:
        done = True


ble = bluetooth.BLE()
ble.active(True)
ble.irq(on_ble)

print("scanning...")
ble.gap_scan(SCAN_MS, 30000, 30000, True)
while not done:
    time.sleep_ms(100)

for addr, (name, uuids, rssi) in sorted(found.items(), key=lambda x: -x[1][2]):
    if name or uuids:
        mac = ":".join("%02X" % b for b in addr)
        print(rssi, mac, repr(name), list(uuids))
print("total:", len(found))
ble.active(False)
