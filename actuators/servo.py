import time
import lgpio


class ServoController:

    def __init__(self, pin=18, closed_angle=0, open_angle=90):
        self.pin = pin
        self.closed_angle = closed_angle
        self.open_angle = open_angle
        self.is_open = False
        self._initialized = False

        self.chip = lgpio.gpiochip_open(0)
        lgpio.gpio_claim_output(self.chip, self.pin)

        print(f"[SERVO] Initializing SG90 on GPIO {self.pin} ({self.closed_angle}° <-> {self.open_angle}°)...")
        self.close_gate()
        self._initialized = True
        print("[SERVO] SG90 initialized")

    def _angle_to_duty(self, angle):
        # 50 Hz (20 ms) : 0° = 0.6 ms (3.0%), 90° = 1.5 ms (7.5%), 180° = 2.4 ms (12.0%)
        clamped = max(0.0, min(180.0, float(angle)))
        pulse_ms = 0.6 + (clamped / 180.0) * 1.8
        return (pulse_ms / 20.0) * 100.0

    def open_gate(self):
        """Tourner le SG90 de 90° (0° -> 90°)."""
        if self.chip is None or self.is_open:
            return
        print(f"[SERVO] Rotation -> {self.open_angle}° (OUVERT)")
        lgpio.tx_pwm(self.chip, self.pin, 50, self._angle_to_duty(self.open_angle))
        self.is_open = True
        time.sleep(0.8)
        self.release()

    def close_gate(self):
        """Retourner le SG90 à sa position initiale (90° -> 0°)."""
        if self.chip is None:
            return
        if self._initialized and not self.is_open:
            return
        print(f"[SERVO] Rotation -> {self.closed_angle}° (FERME)")
        lgpio.tx_pwm(self.chip, self.pin, 50, self._angle_to_duty(self.closed_angle))
        self.is_open = False
        time.sleep(0.8)
        self.release()

    def toggle_gate(self):
        if self.is_open:
            self.close_gate()
        else:
            self.open_gate()
        return self.is_open

    def release(self):
        """Couper le signal PWM une fois en position pour éviter les vibrations."""
        if self.chip is not None:
            lgpio.tx_pwm(self.chip, self.pin, 50, 0)

    def close(self):
        if self.chip is not None:
            if self.is_open:
                self.close_gate()
            self.release()
            lgpio.gpiochip_close(self.chip)
            self.chip = None
            print("[SERVO] Controller stopped")


if __name__ == "__main__":
    s = ServoController(pin=18, closed_angle=0, open_angle=90)
    time.sleep(1)
    s.open_gate()
    time.sleep(2)
    s.close_gate()
    s.close()