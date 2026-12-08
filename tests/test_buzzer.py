from gpiozero import Buzzer, TonalBuzzer
from time import sleep

PIN_BUZZER = 22  # Pin 32 (GPIO 12)

print("=== TEST 1 : Mode Buzzer ACTIF ===")
buzzer_actif = Buzzer(PIN_BUZZER)
for i in range(2):
    print("Bip actif...")
    buzzer_actif.on()
    sleep(0.4)
    buzzer_actif.off()
    sleep(0.4)
buzzer_actif.close()

sleep(1)

print("=== TEST 2 : Mode Buzzer PASSIF (notes) ===")
buzzer_passif = TonalBuzzer(PIN_BUZZER)
for note in ["C4", "E4", "G4"]:
    print(f"Note : {note}")
    buzzer_passif.play(note)
    sleep(0.4)
buzzer_passif.stop()
buzzer_passif.close()

print("Test terminé.")
