from gpiozero import Button


class PushButton:

    def __init__(self, pin=27, bounce_time=0.05):
        self.pin = pin
        self._pressed_flag = False
        self.button = Button(pin, pull_up=True, bounce_time=bounce_time)
        self.button.when_pressed = self._handle_press
        print(f"[BUTTON] Push button initialized on GPIO {self.pin} (pull-up)")

    def _handle_press(self):
        self._pressed_flag = True

    def consume_press(self):
        """Retourne True une seule fois si le bouton a été pressé depuis le dernier contrôle."""
        if self._pressed_flag:
            self._pressed_flag = False
            return True
        return False

    def is_pressed(self):
        if self.button is None:
            return False
        return bool(self.button.is_pressed)

    def close(self):
        if self.button is not None:
            self.button.close()
            self.button = None
            print("[BUTTON] Controller stopped")