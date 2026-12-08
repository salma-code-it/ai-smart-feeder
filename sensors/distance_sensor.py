import statistics
import time
from gpiozero import Device, DigitalInputDevice, DigitalOutputDevice
from gpiozero.pins.lgpio import LGPIOFactory

SPEED_SOUND = 34300.0  # cm/s


class DistanceSensor:

    def __init__(
        self,
        trig_pin=23,
        echo_pin=24,
        threshold_cm=20.0,
        timeout=0.05
    ):
        self.trig_pin = trig_pin
        self.echo_pin = echo_pin
        self.threshold_cm = threshold_cm
        self.timeout = timeout
        self.last_error = ""

        # S'assurer que gpiozero utilise LGPIOFactory sur Raspberry Pi 5
        if not isinstance(Device.pin_factory, LGPIOFactory):
            Device.pin_factory = LGPIOFactory()

        self.trigger = DigitalOutputDevice(
            self.trig_pin,
            initial_value=False
        )
        self.echo = DigitalInputDevice(
            self.echo_pin,
            pull_up=False
        )

        time.sleep(0.1)

        print("[US100] Capteur initialise")
        print(f"[US100] Pilote : {type(Device.pin_factory).__name__}")
        print(f"[US100] TRIG : GPIO{self.trig_pin}")
        print(f"[US100] ECHO : GPIO{self.echo_pin}")
        print(f"[US100] Detection : {self.threshold_cm} cm maximum")

    def _single_measure(self):
        if self.echo.value == 1:
            self.last_error = "ECHO deja HIGH"
            return None

        # Impulsion TRIG de 10 microsecondes
        self.trigger.off()
        time.sleep(0.000002)
        self.trigger.on()
        time.sleep(0.00001)
        self.trigger.off()

        # Attendre le front montant ECHO HIGH
        if not self.echo.wait_for_active(timeout=self.timeout):
            self.last_error = "Aucun ECHO HIGH recu"
            return None

        pulse_start = time.monotonic()

        # Attendre le front descendant ECHO LOW
        if not self.echo.wait_for_inactive(timeout=self.timeout):
            self.last_error = "ECHO reste HIGH"
            return None

        pulse_end = time.monotonic()

        duration = pulse_end - pulse_start
        distance_cm = (duration * SPEED_SOUND) / 2.0

        # Ignorer les parasites acoustiques (< 2 cm) et valeurs hors portee (> 400 cm)
        if distance_cm < 2.0 or distance_cm > 400.0:
            self.last_error = f"Distance hors plage ({distance_cm:.2f} cm)"
            return None

        self.last_error = ""
        return distance_cm

    def get_distance(self, samples_count=3):
        """
        Prend plusieurs mesures rapides et retourne la mediane en cm,
        ou None si aucune mesure valide n'est obtenue.
        """
        valid_samples = []
        max_attempts = samples_count + 3

        for _ in range(max_attempts):
            dist = self._single_measure()
            if dist is not None:
                valid_samples.append(dist)
                if len(valid_samples) >= samples_count:
                    break
            time.sleep(0.02)

        if not valid_samples:
            return None

        self.last_error = ""
        return round(statistics.median(valid_samples), 1)

    def is_object_near(self, threshold_cm=None, distance=None):
        limit = (
            self.threshold_cm
            if threshold_cm is None
            else threshold_cm
        )

        if distance is None:
            distance = self.get_distance()

        if distance is None:
            return False

        return distance <= limit

    def is_cat_near(self, distance=None, threshold_cm=None):
        return self.is_object_near(
            threshold_cm=threshold_cm,
            distance=distance
        )

    def close(self):
        try:
            if self.trigger is not None:
                self.trigger.close()
                self.trigger = None
            if self.echo is not None:
                self.echo.close()
                self.echo = None
        except Exception:
            pass

        print("[US100] Capteur ferme")


if __name__ == "__main__":
    sensor = DistanceSensor(
        trig_pin=23,
        echo_pin=24,
        threshold_cm=20.0
    )

    print("\n================================")
    print("       TEST CAPTEUR US-100")
    print("================================")
    print("Place un objet devant le capteur.")
    print("Distance maximale : 20.0 cm")
    print("CTRL + C pour arreter.\n")

    try:
        while True:
            distance = sensor.get_distance()

            if distance is None:
                print("ERREUR :", sensor.last_error)
            elif sensor.is_object_near(distance=distance):
                print(f"OBJET DETECTE : {distance:.1f} cm (<= 20.0 cm)")
            else:
                print(f"OBJET TROP LOIN : {distance:.1f} cm (> 20.0 cm)")

            time.sleep(0.3)

    except KeyboardInterrupt:
        print("\nTest arrete.")

    finally:
        sensor.close()