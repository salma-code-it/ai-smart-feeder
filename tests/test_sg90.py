from gpiozero import AngularServo
from time import sleep

# Configuration du servomoteur SG90 sur GPIO 18 (Pin 12)
# Les largeurs d'impulsion 0.5 ms à 2.5 ms permettent d'utiliser toute la plage 0° à 180°
servo = AngularServo(
    18,
    min_angle=0,
    max_angle=180,
    min_pulse_width=0.5 / 1000,
    max_pulse_width=2.5 / 1000
)

print("Test du servomoteur SG90 démarré (Ctrl+C pour arrêter)...")

try:
    while True:
        print("Position : 0° (trappe fermée)")
        servo.angle = 0
        sleep(1.5)

        print("Position : 90° (ouverture partielle)")
        servo.angle = 90
        sleep(1.5)

        print("Position : 180° (ouverture complète)")
        servo.angle = 180
        sleep(1.5)

except KeyboardInterrupt:
    print("\nTest arrêté.")
finally:
    # Remet à 0° puis coupe le signal PWM pour éviter que le moteur vibre au repos
    servo.angle = 0
    sleep(0.5)
    servo.value = None
    servo.close()
