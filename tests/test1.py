
import lgpio
import time

CHIP = 0
ECHO = 24

chip = lgpio.gpiochip_open(CHIP)
lgpio.gpio_claim_input(chip, ECHO)

print("TEST GPIO24")
print("GPIO24 doit afficher 1 avec le fil relié au 3.3V.")
print("GPIO24 doit afficher 0 avec le fil relié au GND.")
print("CTRL+C pour arrêter.\n")

try:
    while True:
        valeur = lgpio.gpio_read(chip, ECHO)
        print("GPIO24 =", valeur)
        time.sleep(0.5)

except KeyboardInterrupt:
    print("\nTest arrêté.")

finally:
    lgpio.gpiochip_close(chip)
