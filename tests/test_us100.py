
import time
from gpiozero import Device, DigitalOutputDevice, DigitalInputDevice
from gpiozero.pins.lgpio import LGPIOFactory

# =====================================
# CONFIGURATION RASPBERRY PI 5
# =====================================

TRIG_PIN = 23
ECHO_PIN = 24

TIMEOUT = 0.1
SPEED_SOUND = 34300  # cm/s

# Forcer le pilote lgpio
Device.pin_factory = LGPIOFactory()

trigger = None
echo = None

try:
    print("=" * 45)
    print("       DIAGNOSTIC US-100")
    print("=" * 45)

    print("Pilote GPIO :", type(Device.pin_factory).__name__)

    # Initialisation des GPIO
    trigger = DigitalOutputDevice(
        TRIG_PIN,
        initial_value=False
    )

    echo = DigitalInputDevice(
        ECHO_PIN,
        pull_up=False
    )

    print("TRIG : GPIO", TRIG_PIN)
    print("ECHO : GPIO", ECHO_PIN)
    print("Capteur initialise !")

    time.sleep(0.5)

    print("\nPlace un objet plat devant le capteur.")
    print("Distance recommandee : 15 cm.")
    print("Ctrl+C pour arreter.")

    # =====================================
    # BOUCLE DE TEST
    # =====================================

    while True:

        print("\n" + "-" * 45)

        # 1. Verifier ECHO avant la mesure
        print("1. ECHO initial :", echo.value)

        if echo.value == 1:
            print("ATTENTION : ECHO est deja HIGH")
            time.sleep(0.1)
            continue

        # 2. Envoyer une impulsion TRIG de 10 us
        trigger.off()
        time.sleep(0.000002)

        trigger.on()
        time.sleep(0.00001)
        trigger.off()

        print("2. Impulsion TRIG envoyee")

        # 3. Attendre ECHO HIGH
        start_wait = time.monotonic()

        received_high = echo.wait_for_active(
            timeout=TIMEOUT
        )

        if not received_high:
            print("ERREUR : aucun ECHO HIGH recu")
            print("Verifier capteur, mode et cablage.")
            time.sleep(1)
            continue

        print("3. ECHO HIGH recu !")

        # 4. Mesurer la duree HIGH
        pulse_start = time.monotonic()

        received_low = echo.wait_for_inactive(
            timeout=TIMEOUT
        )

        pulse_end = time.monotonic()

        if not received_low:
            print("ERREUR : ECHO reste HIGH")
            time.sleep(1)
            continue

        print("4. ECHO LOW recu !")

        # 5. Calculer distance
        duration = pulse_end - pulse_start

        distance_cm = (
            duration * SPEED_SOUND
        ) / 2

        print("5. Duree ECHO : {:.6f} s".format(duration))
        print("6. Distance : {:.2f} cm".format(distance_cm))

        if 2 <= distance_cm <= 400:
            print("RESULTAT : MESURE OK")
        else:
            print("RESULTAT : DISTANCE HORS PLAGE")

        time.sleep(1)

except KeyboardInterrupt:
    print("\nTest interrompu par utilisateur.")

except Exception as error:
    print("\nERREUR :", error)

finally:
    if trigger is not None:
        trigger.close()

    if echo is not None:
        echo.close()

    print("GPIO liberes.")
