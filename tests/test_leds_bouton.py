from gpiozero import LED, Button
from time import sleep

# Déclaration des 3 LED (broches BCM)
led_rouge = LED(17)   # Pin 11
led_jaune = LED(27)   # Pin 13
led_verte = LED(22)   # Pin 15

# Déclaration du bouton poussoir relié entre GPIO 5 (Pin 29) et GND (Pin 30)
bouton = Button(5, pull_up=True, bounce_time=0.05)

leds = [led_rouge, led_jaune, led_verte]

print("Système prêt : appuyez sur le bouton poussoir (Ctrl+C pour quitter)...")

try:
    while True:
        # Attend un clic sur le bouton
        bouton.wait_for_press()
        print("OK")

        # Fait clignoter les LED l'une après l'autre (Rouge -> Jaune -> Verte)
        for led in leds:
            led.on()
            sleep(0.4)
            led.off()

        # Attend le relâchement du bouton avant le prochain clic
        bouton.wait_for_release()

except KeyboardInterrupt:
    print("\nTest arrêté.")
finally:
    for led in leds:
        led.off()
        led.close()
    bouton.close()
