
from gpiozero import PWMOutputDevice 
from time import sleep

# GPIO22 commande la base du transistor
buzzer = PWMOutputDevice(
    pin=22,
    active_high=True,
    initial_value=0,
    frequency=2000
)

def stop():
    buzzer.value = 0

try:
    # TEST 1 : activation continue
    print("TEST 1 : activation continue pendant 3 secondes")
    buzzer.value = 1
    sleep(3)
    stop()
    sleep(1)

    # TEST 2 : bips courts
    print("TEST 2 : 5 bips courts")
    for i in range(5):
        buzzer.value = 1
        sleep(0.3)
        stop()
        sleep(0.3)

    # TEST 3 : différentes fréquences
    print("TEST 3 : test des frequences PWM")

    frequencies = [500, 800, 1000, 1500, 2000, 2500, 3000, 4000]

    for freq in frequencies:
        print(f"Frequence : {freq} Hz")
        buzzer.frequency = freq
        buzzer.value = 0.5
        sleep(1)
        stop()
        sleep(0.5)

    print("Tous les tests sont termines.")

except KeyboardInterrupt:
    print("Test interrompu.")

finally:
    stop()
    buzzer.close()
    print("Buzzer arrete.")
