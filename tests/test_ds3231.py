import smbus2
from datetime import datetime
from time import sleep

DS3231_ADDR = 0x68


def dec_to_bcd(val):
    return ((val // 10) << 4) + (val % 10)


def bcd_to_dec(val):
    return ((val >> 4) * 10) + (val & 0x0F)


def find_ds3231_bus():
    for bus_num in (1, 3):
        try:
            bus = smbus2.SMBus(bus_num)
            bus.read_byte(DS3231_ADDR)
            return bus, bus_num
        except Exception:
            continue
    return None, None


def set_ds3231_time(bus, dt):
    data = [
        dec_to_bcd(dt.second),
        dec_to_bcd(dt.minute),
        dec_to_bcd(dt.hour),
        dec_to_bcd(dt.isoweekday()),
        dec_to_bcd(dt.day),
        dec_to_bcd(dt.month),
        dec_to_bcd(dt.year - 2000),
    ]
    bus.write_i2c_block_data(DS3231_ADDR, 0x00, data)


def read_ds3231_status(bus):
    data = bus.read_i2c_block_data(DS3231_ADDR, 0x00, 7)
    sec = bcd_to_dec(data[0] & 0x7F)
    minute = bcd_to_dec(data[1] & 0x7F)
    hour = bcd_to_dec(data[2] & 0x3F)
    day = bcd_to_dec(data[4] & 0x3F)
    month = bcd_to_dec(data[5] & 0x1F)
    year = 2000 + bcd_to_dec(data[6])

    temp_data = bus.read_i2c_block_data(DS3231_ADDR, 0x11, 2)
    msb = temp_data[0] - 256 if (temp_data[0] & 0x80) else temp_data[0]
    temp_c = msb + (temp_data[1] >> 6) * 0.25

    return f"{day:02d}/{month:02d}/{year} {hour:02d}:{minute:02d}:{sec:02d}", temp_c


bus, bus_num = find_ds3231_bus()

if bus is None:
    print("ERREUR : Module DS3231 (0x68) introuvable sur les bus I2C 1 et 3.")
    exit(1)

print(f"SUCCÈS : Module DS3231 détecté sur le bus I2C {bus_num} (adresse 0x68).")

now = datetime.now()
set_ds3231_time(bus, now)
print(f"Heure synchronisée : {now.strftime('%d/%m/%Y %H:%M:%S')}\n")

try:
    while True:
        heure_rtc, temp = read_ds3231_status(bus)
        print(f"Heure DS3231 : {heure_rtc} | Température puce : {temp:.2f} °C")
        sleep(1)
except KeyboardInterrupt:
    print("\nTest DS3231 arrêté.")
finally:
    bus.close()
