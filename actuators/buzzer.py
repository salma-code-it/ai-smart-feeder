
import time
from gpiozero import PWMOutputDevice


class BuzzerController:

    def __init__(self, pin=22, frequency=2000):
        self.pin = pin
        self.default_frequency = frequency

        print(f"[BUZZER] Initializing PWM on GPIO {self.pin}...")

        self.buzzer = PWMOutputDevice(
            pin=self.pin,
            active_high=True,
            initial_value=0,
            frequency=self.default_frequency
        )

        print("[BUZZER] Initialized successfully")

    def on(self, duty_cycle=0.5, frequency=None):
        if self.buzzer is None:
            return

        if frequency is not None:
            self.buzzer.frequency = frequency

        self.buzzer.value = duty_cycle

    def off(self):
        if self.buzzer is not None:
            self.buzzer.value = 0

    def beep(self, duration=0.15, frequency=2000, duty_cycle=0.5):
        self.on(duty_cycle=duty_cycle, frequency=frequency)
        time.sleep(duration)
        self.off()

    def cat_detected(self):
        print("[BUZZER] CAT DETECTED - 3 BEEPS")

        for _ in range(3):
            self.beep(0.15, 2000, 0.5)
            time.sleep(0.10)

    def error_sound(self, duration=3.0):
        print("[BUZZER] DOG ALERT - 2000 Hz")

        self.on(duty_cycle=0.5, frequency=2000)
        time.sleep(duration)
        self.off()

        # Restaurer la fréquence normale
        self.buzzer.frequency = self.default_frequency

    def dog_detected(self):
        self.error_sound(duration=3.0)

    def confirm(self):
        self.beep(0.15, 2500, 0.5)

    def meal_ready(self):
        self.cat_detected()

    def success(self):
        self.cat_detected()

    def anomaly(self):
        self.error_sound()

    def alert(self):
        self.error_sound()

    def close(self):
        if self.buzzer is not None:
            self.off()
            self.buzzer.close()
            self.buzzer = None
            print("[BUZZER] Stopped")
