import time
from datetime import datetime
from sensors.camera import CameraSensor
from sensors.distance_sensor import DistanceSensor
from sensors.rtc import RTC
from ai.cat_classifier import CatClassifier
from actuators.servo import ServoController
from actuators.led import LEDController
from actuators.buzzer import BuzzerController
from display.oled import OLEDDisplay
from utils import config


def run_full_test():
    print("\n==================================================")
    print("   DIAGNOSTIC & TEST COMPLET - SMART PET FEEDER")
    print("==================================================\n")

    camera = None
    classifier = None
    distance_sensor = None
    rtc = None
    servo = None
    leds = None
    buzzer = None
    oled = None

    try:
        # --------------------------------------------------
        # PHASE 1 : TEST INDIVIDUEL DE CHAQUE COMPOSANT
        # --------------------------------------------------
        oled = OLEDDisplay(port=config.I2C_BUS, address=config.OLED_ADDRESS)

        # 1. Test des 3 LEDs une par une
        leds = LEDController(
            red_pin=config.LED_RED_PIN,
            yellow_pin=config.LED_YELLOW_PIN,
            green_pin=config.LED_GREEN_PIN,
        )
        print("\n[TEST 1/5] Verification des 3 LEDs (regarder la breadboard) :")
        oled.show_message("TEST 1/5 : LEDs", "1. LED ROUGE", "Pin 29 (GPIO 5)", "")
        leds.error()
        time.sleep(1.2)

        oled.show_message("TEST 1/5 : LEDs", "2. LED JAUNE", "Pin 31 (GPIO 6)", "")
        leds.waiting()
        time.sleep(1.2)

        oled.show_message("TEST 1/5 : LEDs", "3. LED VERTE", "Pin 33 (GPIO 13)", "")
        leds.ready()
        time.sleep(1.2)
        leds.waiting()

        # 2. Test du Buzzer SFM-27
        buzzer = BuzzerController(pin=config.BUZZER_PIN)
        print("\n[TEST 2/5] Verification du Buzzer SFM-27 (Pin 15 / GPIO 22) :")
        oled.show_message("TEST 2/5 : BUZZER", "Buzzer SFM-27", "Emission 2 bips...", "")
        buzzer.success()
        time.sleep(0.5)

        # 3. Test du Servomoteur SG90 (180°)
        servo = ServoController(
            pin=config.SERVO_PIN,
            closed_angle=config.SERVO_CLOSED_ANGLE,
            open_angle=config.SERVO_OPEN_ANGLE,
        )
        print("\n[TEST 3/5] Verification rotation 180° du SG90 (Pin 12 / GPIO 18) :")
        oled.show_message("TEST 3/5 : SG90", "Ouverture 180 deg", "Puis fermeture...", "")
        servo.open_gate()
        time.sleep(0.8)
        servo.close_gate()

        # 4. Synchronisation forcée de l'horloge RTC DS3231
        rtc = RTC(bus_number=config.I2C_BUS)
        print("\n[TEST 4/5] Mise a l'heure exacte du module RTC DS3231 :")
        rtc.set_datetime(datetime.now())
        repas_minutes = rtc.create_test_schedule((1, 2, 3))
        repas_str = ", ".join(f"{h:02d}:{m:02d}" for h, m in repas_minutes)
        print(f"[RTC] Heure synchronisee : {rtc.get_time_string()} | Repas test : {repas_str}")

        # 5. Test du capteur ultrason US-100
        distance_sensor = DistanceSensor(
            trig_pin=config.US100_TRIG_PIN,
            echo_pin=config.US100_ECHO_PIN,
        )
        d_test = distance_sensor.get_distance()
        print(f"\n[TEST 5/5] Lecture US-100 : {d_test if d_test is not None else 'INVALIDE (verifier jumper arriere)'}")

        # Chargement Caméra & IA YOLO
        camera = CameraSensor(width=config.CAMERA_WIDTH, height=config.CAMERA_HEIGHT)
        classifier = CatClassifier(
            model_path=config.MODEL_PATH,
            confidence=config.AI_CONFIDENCE,
            image_size=config.AI_IMAGE_SIZE,
        )

        # --------------------------------------------------
        # PHASE 2 : FONCTIONNEMENT RAPIDE EN DIRECT
        # --------------------------------------------------
        print("\n==================================================")
        print("   SYSTEME EN DIRECT ACTIF (Ctrl+C pour arreter)")
        print("   - Chat + Dist <= 40cm -> LED Verte + SG90 OUVRE")
        print("   - Pas de chat / Loin   -> LED Jaune + SG90 FERME")
        print("   - Chien / Erreur       -> LED Rouge + BUZZER AUTO")
        print("==================================================\n")

        last_error_beep = 0

        while True:
            heure_actuelle = rtc.get_time_string()
            frame = camera.capture_frame()
            distance = distance_sensor.get_distance()

            # Erreur caméra
            if frame is None:
                if servo.is_open:
                    servo.close_gate()
                leds.error()
                oled.show_alert("ERREUR CAMERA", "Image absente", "Verifier nappe CSI")
                if time.monotonic() - last_error_beep > 4:
                    buzzer.beep(0.3)
                    last_error_beep = time.monotonic()
                time.sleep(0.2)
                continue

            result = classifier.predict(frame)
            animal = result.get("animal", "no_animal")
            dist_txt = f"{distance:.1f} cm" if distance is not None else "Invalide"
            dist_ok = distance is not None and distance <= config.DISTANCE_THRESHOLD_CM

            print(
                f"[{heure_actuelle}] IA={animal.upper()} | Dist={dist_txt} | "
                f"SG90={'OUVERT' if servo.is_open else 'FERME'}"
            )

            # CAS 1 : Chien détecté -> LED Rouge + Alerte Buzzer automatique + SG90 fermé
            if animal in ("dog", "cat_and_dog"):
                if servo.is_open:
                    servo.close_gate()
                leds.error()
                oled.show_alert("CHIEN DETECTE", f"Dist: {dist_txt}", "Distribution bloquee")
                if time.monotonic() - last_error_beep > 3:
                    buzzer.alert()
                    last_error_beep = time.monotonic()

            # CAS 2 : Chat détecté ET distance valide <= 40 cm -> OUVERTURE RAPIDE + LED VERTE
            elif animal == "cat" and dist_ok:
                leds.dispensing()
                if not servo.is_open:
                    servo.open_gate()
                    buzzer.beep(0.15)
                oled.update_status(
                    time_str=heure_actuelle,
                    state="VERT:SG90 OUVERT",
                    bowl_pct=100,
                    cat_present=True,
                    next_meal=f"Dist: {dist_txt}",
                )

            # CAS 3 : Erreur capteur US-100 (Distance Invalide) -> LED Rouge + Bip automatique
            elif distance is None:
                if servo.is_open:
                    servo.close_gate()
                leds.error()
                oled.show_alert("ERREUR US-100", "Distance invalide", "Retirer jumper US100")
                if time.monotonic() - last_error_beep > 4:
                    buzzer.beep(0.25)
                    last_error_beep = time.monotonic()

            # CAS 4 : Pas de chat OU chat trop loin (> 40 cm) -> FERMETURE RAPIDE + LED JAUNE
            else:
                if servo.is_open:
                    servo.close_gate()
                leds.waiting()
                etat_oled = "CHAT LOIN (>40)" if animal == "cat" else "ATTENTE CHAT"
                oled.update_status(
                    time_str=heure_actuelle,
                    state=etat_oled,
                    bowl_pct=100,
                    cat_present=(animal == "cat"),
                    next_meal=f"Dist: {dist_txt}",
                )

            time.sleep(0.15)

    except KeyboardInterrupt:
        print("\n[TEST] Arret demande par l'utilisateur.")

    finally:
        for comp in (servo, camera, classifier, distance_sensor, rtc, leds, buzzer, oled):
            if comp is not None:
                comp.close()
        print("[TEST] Tous les composants sont fermes proprement.")


if __name__ == "__main__":
    run_full_test()