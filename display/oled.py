
from smbus2 import SMBus
from PIL import Image, ImageDraw, ImageFont
import time


class OLEDDisplay:

    def __init__(self, port=1, address=0x3C,
                 width=128, height=64, driver="auto"):

        self.port = port
        self.address = address
        self.width = width
        self.height = height

        self.bus = None
        self.device = None
        self.font = ImageFont.load_default()

        try:
            self.bus = SMBus(self.port)

            # Initialisation directe SSD1306
            commands = [
                0xAE,
                0xD5, 0x80,
                0xA8, 0x3F,
                0xD3, 0x00,
                0x40,
                0x8D, 0x14,
                0x20, 0x02,
                0xA1,
                0xC8,
                0xDA, 0x12,
                0x81, 0x7F,
                0xD9, 0xF1,
                0xDB, 0x40,
                0xA4,
                0xA6,
                0xAF
            ]

            for cmd in commands:
                self._command(cmd)

            self.device = self

            self.clear()

            print(
                f"[OLED] SSD1306 initialise "
                f"(I2C {self.port}, adresse 0x{self.address:02X})"
            )

            self.show_boot("SMART PET FEEDER", "Initialisation OK")

        except Exception as e:
            print("[OLED ERROR]", type(e).__name__, str(e))

            if self.bus is not None:
                self.bus.close()

            self.bus = None
            self.device = None

    # Envoyer une commande
    def _command(self, value):
        for attempt in range(3):
            try:
                self.bus.write_byte_data(
                    self.address, 0x00, value
                )
                return
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(0.01)

    # Envoyer des donnees
    def _data(self, values):
        values = list(values)

        for i in range(0, len(values), 16):
            chunk = values[i:i + 16]

            for attempt in range(3):
                try:
                    self.bus.write_i2c_block_data(
                        self.address, 0x40, chunk
                    )
                    break

                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(0.01)

    # Afficher une image PIL sur le SSD1306
    def _display_image(self, image):

        if self.bus is None:
            return

        image = image.convert("1")

        for page in range(8):

            self._command(0xB0 + page)
            self._command(0x00)
            self._command(0x10)

            page_data = []

            for x in range(self.width):

                byte = 0

                for bit in range(8):
                    y = page * 8 + bit

                    if image.getpixel((x, y)):
                        byte |= (1 << bit)

                page_data.append(byte)

            self._data(page_data)

    # Creer une image vide
    def _new_image(self):
        image = Image.new(
            "1",
            (self.width, self.height),
            0
        )

        draw = ImageDraw.Draw(image)

        return image, draw

    # Affichage de demarrage
    def show_boot(self, title="SMART PET FEEDER",
                  subtitle="Initialisation..."):

        if self.device is None:
            return

        try:
            image, draw = self._new_image()

            draw.rectangle(
                (0, 0, 127, 63),
                outline=1
            )

            draw.text(
                (8, 16),
                str(title)[:20],
                font=self.font,
                fill=1
            )

            draw.text(
                (8, 36),
                str(subtitle)[:20],
                font=self.font,
                fill=1
            )

            self._display_image(image)

        except Exception as e:
            print("[OLED] Erreur show_boot:", e)

    # Afficher un message
    def show_message(self, line1="", line2="",
                     line3="", line4=""):

        if self.device is None:
            return

        try:
            image, draw = self._new_image()

            lines = [line1, line2, line3, line4]

            for i, line in enumerate(lines):
                draw.text(
                    (2, 2 + i * 16),
                    str(line)[:21],
                    font=self.font,
                    fill=1
                )

            self._display_image(image)

        except Exception as e:
            print("[OLED] Erreur show_message:", e)

    # Afficher une alerte
    def show_alert(self, title="ALERTE",
                   line1="", line2=""):

        if self.device is None:
            return

        try:
            image, draw = self._new_image()

            draw.rectangle(
                (0, 0, 127, 15),
                outline=1,
                fill=1
            )

            draw.text(
                (4, 3),
                ("! " + str(title))[:20],
                font=self.font,
                fill=0
            )

            draw.text(
                (4, 24),
                str(line1)[:20],
                font=self.font,
                fill=1
            )

            draw.text(
                (4, 42),
                str(line2)[:20],
                font=self.font,
                fill=1
            )

            self._display_image(image)

        except Exception as e:
            print("[OLED] Erreur show_alert:", e)

    # Mettre a jour les informations du distributeur
    def update_status(self, time_str, state,
                      bowl_pct=100, cat_present=False,
                      next_meal="--:--"):

        if self.device is None:
            return

        try:
            image, draw = self._new_image()

            draw.text(
                (2, 0),
                f"H:{time_str} R:{next_meal}"[:21],
                font=self.font,
                fill=1
            )

            draw.line(
                (0, 12, 127, 12),
                fill=1
            )

            draw.text(
                (2, 18),
                f"ETAT: {state}"[:21],
                font=self.font,
                fill=1
            )

            draw.text(
                (2, 34),
                f"CHAT: {'OUI' if cat_present else 'NON'}",
                font=self.font,
                fill=1
            )

            draw.text(
                (2, 50),
                f"GAMELLE: {bowl_pct}%",
                font=self.font,
                fill=1
            )

            self._display_image(image)

        except Exception as e:
            print("[OLED] Erreur update_status:", e)

    # Effacer l'ecran
    def clear(self):

        if self.bus is None:
            return

        try:
            image = Image.new(
                "1",
                (self.width, self.height),
                0
            )

            self._display_image(image)

        except Exception as e:
            print("[OLED] Erreur clear:", e)

    # Fermer proprement
    def close(self):

        if self.bus is not None:

            try:
                self.clear()
                self._command(0xAE)
                self.bus.close()

            except Exception as e:
                print("[OLED] Erreur fermeture:", e)

            self.bus = None
            self.device = None

            print("[OLED] Display closed")


# TEST AUTONOME
if __name__ == "__main__":

    print("=== TEST OLED SMART PET FEEDER ===")

    oled = OLEDDisplay(
        port=1,
        address=0x3C,
        driver="ssd1306"
    )

    if oled.device is not None:

        oled.show_boot(
            "SMART PET FEEDER",
            "OLED fonctionne !"
        )

        time.sleep(3)

        oled.show_message(
            "SMART PET FEEDER",
            "SYSTEME PRET",
            "CHAT: NON",
            "GAMELLE: 100%"
        )

        time.sleep(5)

        oled.show_alert(
            "TEST ALERTE",
            "Ecran fonctionne",
            "SSD1306 OK"
        )

        time.sleep(3)

        oled.close()
