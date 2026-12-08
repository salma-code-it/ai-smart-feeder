from gpiozero import DigitalInputDevice
from datetime import datetime
from time import sleep

# Capteur SW-420 : broche DO reliée à GPIO 26 (Pin 37)
capteur_vib = DigitalInputDevice(26, pull_up=False)
sleep(0.5)

etat_repos = capteur_vib.value
print(f"Test SW-420 démarré | État lu au repos : {etat_repos}")
print("Tapotez doucement le capteur pour tester (Ctrl+C pour arrêter)...")

compteur = 0

try:
    while True:
        etat_actuel = capteur_vib.value
        if etat_actuel != etat_repos:
            compteur += 1
            heure = datetime.now().strftime("%H:%M:%S")
            print(f"[{heure}] ALERTE #{compteur} : Secousse détectée ! ({etat_repos} -> {etat_actuel})")
            sleep(0.3)
        sleep(0.02)

except KeyboardInterrupt:
    print("\nTest SW-420 arrêté.")
finally:
    capteur_vib.close()
