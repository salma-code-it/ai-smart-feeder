from gpiozero import LED


class LEDController:

    def __init__(self, red_pin=5, yellow_pin=6, green_pin=13):
        print(f"[LED] Initializing LEDs (R=GPIO{red_pin}, Y=GPIO{yellow_pin}, G=GPIO{green_pin})...")
        self.red = LED(red_pin)
        self.yellow = LED(yellow_pin)
        self.green = LED(green_pin)
        self.current_state = "off"
        self.all_off()
        print("[LED] LEDs initialized")

    def all_off(self):
        self.red.off()
        self.yellow.off()
        self.green.off()
        self.current_state = "off"

    def waiting(self):
        """LED Jaune ON : système en attente / surveillance."""
        if self.current_state == "yellow":
            return
        self.all_off()
        self.yellow.on()
        self.current_state = "yellow"
        print("[LED] YELLOW ON (Attente)")

    def ready(self):
        """LED Verte ON : prêt."""
        if self.current_state == "green":
            return
        self.all_off()
        self.green.on()
        self.current_state = "green"
        print("[LED] GREEN ON (Pret)")

    def dispensing(self):
        """LED Verte ON : distribution en cours."""
        if self.current_state == "green":
            return
        self.all_off()
        self.green.on()
        self.current_state = "green"
        print("[LED] GREEN ON (Distribution)")

    def completed(self):
        """LED Verte ON : distribution terminée."""
        if self.current_state == "green":
            return
        self.all_off()
        self.green.on()
        self.current_state = "green"
        print("[LED] GREEN ON (Termine)")

    def error(self):
        """LED Rouge ON : erreur ou animal non autorisé."""
        if self.current_state == "red":
            return
        self.all_off()
        self.red.on()
        self.current_state = "red"
        print("[LED] RED ON (Alerte/Erreur)")

    def close(self):
        self.all_off()
        self.red.close()
        self.yellow.close()
        self.green.close()
        print("[LED] Controller stopped")