
from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306
from PIL import Image, ImageDraw, ImageFont
import time

# Adresse I2C habituelle : 0x3C
serial = i2c(port=1, address=0x3C)

# Ecran OLED 128 x 64
device = ssd1306(serial, width=128, height=64)

# Creation de l'image
image = Image.new("1", (128, 64))
draw = ImageDraw.Draw(image)

# Effacer l'ecran
draw.rectangle((0, 0, 128, 64), outline=0, fill=0)

# Afficher du texte
draw.text((5, 5), "SMART PET FEEDER", fill=255)
draw.text((5, 25), "OLED TEST", fill=255)
draw.text((5, 45), "RASPBERRY PI 5", fill=255)

# Envoyer l'image a l'ecran
device.display(image)

print("OLED fonctionne !")

# Garder l'affichage pendant 30 secondes
time.sleep(30)

# Eteindre l'ecran
device.clear()
