
from smbus2 import SMBus
import time

ADDRESS = 0x3C
bus = SMBus(1)

def command(value):
    bus.write_byte_data(ADDRESS, 0x00, value)

def data(values):
    bus.write_i2c_block_data(ADDRESS, 0x40, values)

try:
    # Initialisation SSD1306
    commands = [
        0xAE, 0xD5, 0x80, 0xA8, 0x3F,
        0xD3, 0x00, 0x40, 0x8D, 0x14,
        0x20, 0x00, 0xA1, 0xC8, 0xDA,
        0x12, 0x81, 0x7F, 0xD9, 0xF1,
        0xDB, 0x40, 0xA4, 0xA6, 0xAF
    ]

    for c in commands:
        command(c)

    # Effacer l'ecran
    for page in range(8):
        command(0xB0 + page)
        command(0x00)
        command(0x10)
        for _ in range(8):
            data([0x00] * 16)

    # Position du texte : page 3, colonne 50
    command(0xB3)
    command(0x02)
    command(0x13)

    # Lettre H
    data([0x7F, 0x08, 0x08, 0x08, 0x7F, 0x00])

    # Lettre I
    data([0x00, 0x41, 0x7F, 0x41, 0x00])

    print("HI envoye a l'ecran !")
    time.sleep(20)

except Exception as e:
    print("ERREUR :", repr(e))

finally:
    bus.close()
