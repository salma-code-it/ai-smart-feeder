from gpiozero import DigitalOutputDevice
from time import sleep

# GPIO 22 (Pin physique 15) relié à la base du transistor
buzzer = DigitalOutputDevice(22, active_high=True, initial_value=False)

try:
    print("1. Test continu (3 secondes)...")
    buzzer.on()
    sleep(3)
    buzzer.off()
    sleep(1)

    print("2. Signal repas chat (1 bip court)...")
    buzzer.on()
    sleep(0.3)
    buzzer.off()
    sleep(1)

    print("3. Alarme chien (3 bips rapides)...")
    for _ in range(3):
        buzzer.on()
        sleep(0.15)
        buzzer.off()
        sleep(0.15)

finally:
    buzzer.off()
    buzzer.close()
    print("Test terminé.")
EOF
