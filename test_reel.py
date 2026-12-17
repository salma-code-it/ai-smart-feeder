import json
import time
from datetime import datetime, timedelta

from gpiozero import Device
from gpiozero.pins.lgpio import LGPIOFactory

# Raspberry Pi 5 : initialiser une seule fois
Device.pin_factory = LGPIOFactory()

from actuators.buzzer import BuzzerController
from actuators.led import LEDController
from actuators.servo import ServoController

from ai.cat_classifier import CatClassifier
from display.oled import OLEDDisplay

from sensors.button import PushButton
from sensors.camera import CameraSensor
from sensors.distance_sensor import DistanceSensor
from sensors.rtc import RTC

from utils import config
from utils.logger import FeedingLogger
from decision import FeedingDecisionEngine


# =========================================================
# PARAMETRES PROPRES A CHAQUE MODE DE TEST
# =========================================================

MODE = "TEST_REEL"

DISTANCE_LIMIT_CM = 40.0
GATE_OPEN_SECONDS = getattr(config, 'DISPENSE_DURATION_SEC', 2.5)
COOLDOWN_SECONDS = 30.0

CAT_CONFIRM_FRAMES = 2
NO_ANIMAL_CONFIRM_FRAMES = 3

LOOP_DELAY = 0.25
OLED_REFRESH_SECONDS = 1.0

BUZZER_FREQUENCY = getattr(config, "BUZZER_FREQUENCY", 2000)
DOG_BUZZER_DURATION = 3.0

# Horaires utilisés uniquement par test_reel.py.
# Une fenêtre de 10 minutes après chaque horaire est acceptée.
REAL_MEAL_TIMES = [(8, 0), (10, 0), (12, 0), (14, 0)]


def normalize_animal(prediction):
    if isinstance(prediction, dict):
        animal = prediction.get("animal", "no_animal")
    else:
        animal = prediction

    animal = str(animal).strip().lower().replace(" ", "_")

    if animal in ("cat", "chat"):
        return "cat"
    if animal in ("dog", "chien"):
        return "dog"
    if animal in ("cat_and_dog", "dog_and_cat", "cat+dog"):
        return "cat_and_dog"
    return "no_animal"


def meal_slot(now_dt):
    """Retourne l'identifiant du créneau si l'heure est dans sa fenêtre."""
    for hour, minute in REAL_MEAL_TIMES:
        start = now_dt.replace(hour=hour, minute=minute, second=0, microsecond=0)
        end = start + timedelta(minutes=10)
        if start <= now_dt < end:
            return f"{now_dt.date()}_{hour:02d}:{minute:02d}"
    return None


def buzzer_beep(buzzer, duration=0.15):
    if buzzer is None:
        return
    try:
        buzzer.beep(duration=duration, frequency=BUZZER_FREQUENCY, duty_cycle=0.5)
    except TypeError:
        try:
            buzzer.beep(duration=duration)
        except Exception as exc:
            print("[BUZZER] Erreur:", exc)
    except Exception as exc:
        print("[BUZZER] Erreur:", exc)


def cat_sound(buzzer):
    for _ in range(3):
        buzzer_beep(buzzer, 0.15)
        time.sleep(0.12)


def dog_sound(buzzer):
    if buzzer is not None:
        try:
            buzzer.dog_detected()
        except Exception as exc:
            print("[BUZZER] Erreur alarme chien:", exc)


def set_led(leds, color):
    if leds is None:
        return
    try:
        if color == "red":
            leds.error()
        elif color == "green":
            leds.dispensing()
        else:
            leds.waiting()
    except Exception as exc:
        print("[LED]", exc)


def oled_display(oled, animal, servo_open, meal_count, time_str, distance_cm, state=""):
    if oled is None or oled.device is None:
        return
    distance_text = f"{distance_cm:.1f}cm" if distance_cm is not None else "--cm"
    servo_text = "OUVERT" if servo_open else "FERME"
    try:
        oled.show_message(
            "SMART PET FEEDER",
            f"IA: {animal.upper()}",
            f"SERVO:{servo_text} R:{meal_count}",
            f"{time_str} D:{distance_text}"
        )
    except Exception as exc:
        print("[OLED] Erreur:", exc)


def oled_alert(oled, title, line1, line2):
    if oled is not None and oled.device is not None:
        try:
            oled.show_alert(title, line1, line2)
        except Exception as exc:
            print("[OLED] Erreur:", exc)


def log_detection(logger, prediction, animal, distance, decision, gate_status, meal_count):
    """
    Le logger de base n'a pas de colonnes YOLO dédiées.
    On conserve donc toutes les informations dans sa colonne details.
    """
    prediction = prediction if isinstance(prediction, dict) else {}
    details = {
        "mode": MODE,
        "animal": animal,
        "confidence": prediction.get("confidence", 0.0),
        "cat_detected": prediction.get("cat_detected", False),
        "dog_detected": prediction.get("dog_detected", False),
        "detections": prediction.get("detections", []),
        "bowls": prediction.get("bowls", []),
        "decision": decision.get("action", "UNKNOWN"),
        "decision_reason": decision.get("oled_state", ""),
        "should_open": decision.get("should_open", False),
        "meal_count": meal_count,
    }
    logger.log_event(
        "AI_DETECTION",
        animal=animal,
        distance_cm=distance,
        gate_status=gate_status,
        details=json.dumps(details, ensure_ascii=False)
    )


def main():
    print("\\n==============================================")
    print(f" SMART PET FEEDER - {MODE} - Raspberry Pi 5")
    print("==============================================")

    oled = leds = buzzer = servo = button = rtc = None
    distance_sensor = camera = classifier = None

    logger = FeedingLogger(log_file=config.LOG_FILE)

    # Le moteur de décision reçoit le même seuil que le programme.
    decision_engine = FeedingDecisionEngine(
        distance_threshold_cm=DISTANCE_LIMIT_CM
    )

    meal_count = 0
    cat_confirm_count = 0
    no_animal_count = 0
    gate_open_until = 0.0
    cooldown_until = 0.0
    is_manual_open = False
    last_dog_sound = 0.0
    last_oled_refresh = 0.0
    current_animal = "no_animal"
    current_distance = None
    fed_slots = set()

    try:
        print("[1/9] Initialisation OLED...")
        oled = OLEDDisplay(
            port=config.I2C_BUS,
            address=config.OLED_ADDRESS,
            width=config.OLED_WIDTH,
            height=config.OLED_HEIGHT
        )
        if oled.device is not None:
            oled.show_boot("SMART PET FEEDER", "DEMARRAGE...")

        print("[2/9] Initialisation LED...")
        leds = LEDController(
            red_pin=config.LED_RED_PIN,
            yellow_pin=config.LED_YELLOW_PIN,
            green_pin=config.LED_GREEN_PIN
        )
        set_led(leds, "red")

        print("[3/9] Initialisation buzzer...")
        buzzer = BuzzerController(
            pin=getattr(config, "BUZZER_PIN", 22),
            frequency=BUZZER_FREQUENCY
        )

        print("[4/9] Initialisation servo...")
        servo = ServoController(
            pin=config.SERVO_PIN,
            closed_angle=config.SERVO_CLOSED_ANGLE,
            open_angle=config.SERVO_OPEN_ANGLE
        )
        servo.close_gate()

        print("[5/9] Initialisation bouton...")
        button = PushButton(pin=getattr(config, "BUTTON_PIN", 27))

        print("[6/9] Initialisation DS3231...")
        rtc = RTC(bus_number=config.I2C_BUS)
        try:
            if rtc.oscillator_stopped():
                print("[RTC] Synchronisation avec l'heure système.")
                rtc.set_datetime(datetime.now())
        except Exception as exc:
            print("[RTC] Vérification oscillateur impossible:", exc)

        print("[7/9] Initialisation US100...")
        distance_sensor = DistanceSensor(
            trig_pin=config.US100_TRIG_PIN,
            echo_pin=config.US100_ECHO_PIN,
            threshold_cm=DISTANCE_LIMIT_CM
        )

        print("[8/9] Initialisation caméra...")
        camera = CameraSensor(
            width=config.CAMERA_WIDTH,
            height=config.CAMERA_HEIGHT
        )

        print("[9/9] Chargement YOLO...")
        classifier = CatClassifier(
            model_path=config.MODEL_PATH,
            confidence=config.AI_CONFIDENCE,
            image_size=config.AI_IMAGE_SIZE
        )

        set_led(leds, "yellow")
        logger.log_event("SYSTEM_START", details=f"Initialisation complète; mode={MODE}")

        if MODE == "TEST_RAPIDE":
            print(f"MODE RAPIDE : ouverture {GATE_OPEN_SECONDS:.0f}s / pause {COOLDOWN_SECONDS:.0f}s")
            print("Horaires désactivés pour tester les capteurs et les actionneurs.")
        else:
            print("MODE REEL : horaires 08:00, 10:00, 12:00 et 14:00")
            print(f"Fenêtre de présence : 10 minutes après chaque horaire.")
            print(f"Durée d'ouverture : {GATE_OPEN_SECONDS:.1f}s ; pause : {COOLDOWN_SECONDS:.0f}s")
        print("Seuil de distance :", DISTANCE_LIMIT_CM, "cm")
        print("CSV :", config.LOG_FILE)

        while True:
            loop_now = time.monotonic()

            # A. Heure RTC
            try:
                now_dt = rtc.get_datetime()
                if now_dt is None:
                    now_dt = datetime.now()
            except Exception as exc:
                print("[RTC] Erreur:", exc)
                now_dt = datetime.now()
            time_str = now_dt.strftime("%H:%M:%S")

            # B. Bouton manuel
            if button.consume_press():
                if servo.is_open:
                    servo.close_gate()
                    is_manual_open = False
                    gate_open_until = 0.0
                    cooldown_until = time.monotonic() + COOLDOWN_SECONDS
                    cat_confirm_count = no_animal_count = 0
                    set_led(leds, "yellow")
                    buzzer_beep(buzzer)
                    logger.log_event("MANUAL_CLOSE", gate_status="closed_0",
                                     details=f"Fermeture bouton; mode={MODE}")
                else:
                    servo.open_gate()
                    is_manual_open = True
                    gate_open_until = 0.0
                    cooldown_until = 0.0
                    no_animal_count = 0
                    set_led(leds, "green")
                    buzzer_beep(buzzer)
                    logger.log_event("MANUAL_OPEN", gate_status="opened_90",
                                     details=f"Ouverture bouton; mode={MODE}")
                time.sleep(0.2)

            # C. Distance
            try:
                current_distance = distance_sensor.get_distance()
            except Exception as exc:
                current_distance = None
                print("[US100] Erreur:", exc)

            # D. Image caméra
            try:
                frame = camera.capture_frame()
                if frame is None:
                    raise RuntimeError("Image caméra vide")
            except Exception as exc:
                print("[CAMERA] ERREUR:", exc)
                if servo.is_open:
                    servo.close_gate()
                is_manual_open = False
                gate_open_until = 0.0
                cooldown_until = time.monotonic() + COOLDOWN_SECONDS
                set_led(leds, "red")
                oled_alert(oled, "ERREUR CAMERA", "VERIFIER CAMERA", time_str)
                logger.log_event("CAMERA_ERROR", details=f"{MODE}: {exc}")
                time.sleep(LOOP_DELAY)
                continue

            # E. Inférence YOLO
            try:
                prediction = classifier.predict(frame)
                animal = normalize_animal(prediction)
            except Exception as exc:
                print("[AI] ERREUR:", exc)
                logger.log_event("AI_ERROR", details=f"{MODE}: {exc}")
                # Sécurité : une panne IA ne doit pas être interprétée comme
                # une absence normale d'animal.
                if servo.is_open and not is_manual_open:
                    servo.close_gate()
                is_manual_open = False
                gate_open_until = 0.0
                set_led(leds, "red")
                oled_alert(oled, "ERREUR IA", "YOLO INDISPONIBLE", time_str)
                time.sleep(LOOP_DELAY)
                continue

            current_animal = animal

            # F. Créneau horaire et repas déjà servi
            if MODE == "TEST_RAPIDE":
                active_slot = "TEST_CONTINU"
                is_meal_time = True
                already_fed = False
            else:
                active_slot = meal_slot(now_dt)
                is_meal_time = active_slot is not None
                already_fed = active_slot in fed_slots if active_slot else False

            # G. Confirmation de détection du chat
            if animal == "cat":
                cat_confirm_count += 1
                no_animal_count = 0
            elif animal == "no_animal":
                cat_confirm_count = 0
            else:
                cat_confirm_count = 0
                no_animal_count = 0

            # Le moteur ne reçoit "cat" qu'après confirmation de plusieurs images.
            decision_animal = animal
            if animal == "cat" and cat_confirm_count < CAT_CONFIRM_FRAMES:
                decision_animal = "no_animal"

            decision = decision_engine.evaluate(
                camera_ok=True,
                animal=decision_animal,
                distance_cm=current_distance,
                is_meal_time=is_meal_time,
                already_fed=already_fed
            )

            # H. Enregistrer chaque résultat YOLO avec les boîtes détectées.
            gate_status = "opened_90" if servo.is_open else "closed_0"
            log_detection(logger, prediction, animal, current_distance,
                          decision, gate_status, meal_count)

            print(
                f"[{time_str}] IA={animal.upper()} "
                f"CONF={prediction.get('confidence', 0.0)} "
                f"DIST={current_distance} "
                f"DECISION={decision['action']}"
            )

            # I. Appliquer la décision
            action = decision["action"]

            if action == "BLOCK_DOG":
                if servo.is_open:
                    servo.close_gate()
                is_manual_open = False
                gate_open_until = 0.0
                cooldown_until = time.monotonic() + COOLDOWN_SECONDS
                set_led(leds, "red")
                oled_alert(oled, "CHIEN DETECTE", "ACCES REFUSE", "SERVO: FERME")
                if time.monotonic() - last_dog_sound >= 4.0:
                    dog_sound(buzzer)
                    last_dog_sound = time.monotonic()
                logger.log_event("DOG_BLOCKED", animal=animal,
                                 distance_cm=current_distance, gate_status="closed_0",
                                 details=f"{MODE}; {json.dumps(prediction, ensure_ascii=False)}")

            elif action in ("ERROR_SENSOR", "ERROR_CAMERA"):
                set_led(leds, "red")
                if servo.is_open and not is_manual_open:
                    servo.close_gate()
                    is_manual_open = False
                oled_alert(oled, "ERREUR CAPTEUR", "VERIFIER US100", time_str)
                logger.log_event("SENSOR_ERROR", animal=animal,
                                 distance_cm=current_distance, gate_status="closed_0",
                                 details=f"{MODE}; décision={action}")

            elif action == "DISPENSE":
                if not servo.is_open and not is_manual_open:
                    if time.monotonic() >= cooldown_until:
                        meal_count += 1
                        servo.open_gate()
                        gate_open_until = time.monotonic() + GATE_OPEN_SECONDS
                        set_led(leds, "green")
                        cat_sound(buzzer)
                        if MODE == "TEST_REEL" and active_slot:
                            fed_slots.add(active_slot)
                        logger.log_event(
                            "FEEDING_STARTED", animal="cat",
                            distance_cm=current_distance, gate_status="opened_90",
                            details=f"{MODE}; repas={meal_count}; créneau={active_slot}; "
                                    f"YOLO={json.dumps(prediction, ensure_ascii=False)}"
                        )
                    else:
                        set_led(leds, "yellow")
                else:
                    set_led(leds, "green")

            elif action in ("WAIT_SCHEDULE", "ALREADY_FED", "WAIT_CAT_FAR",
                            "WAIT_NO_CAT"):
                if servo.is_open and not is_manual_open:
                    no_animal_count += 1
                    # Si le chat disparaît ou devient trop éloigné,
                    # fermeture après confirmation de plusieurs cycles.
                    if animal != "cat" or action == "WAIT_CAT_FAR":
                        if no_animal_count >= NO_ANIMAL_CONFIRM_FRAMES:
                            servo.close_gate()
                            gate_open_until = 0.0
                            cooldown_until = time.monotonic() + COOLDOWN_SECONDS
                            no_animal_count = 0
                            logger.log_event("GATE_CLOSED", animal=animal,
                                             distance_cm=current_distance,
                                             gate_status="closed_0",
                                             details=f"{MODE}; fermeture après absence/distance")
                elif not servo.is_open:
                    set_led(leds, "yellow")

            # J. Fermeture automatique après la durée configurée
            now_mono = time.monotonic()
            if (servo.is_open and not is_manual_open and gate_open_until > 0
                    and now_mono >= gate_open_until):
                servo.close_gate()
                gate_open_until = 0.0
                cooldown_until = now_mono + COOLDOWN_SECONDS
                cat_confirm_count = no_animal_count = 0
                set_led(leds, "yellow")
                logger.log_event(
                    "GATE_CLOSED", animal=animal, distance_cm=current_distance,
                    gate_status="closed_0",
                    details=f"{MODE}; fin ouverture {GATE_OPEN_SECONDS}s; pause {COOLDOWN_SECONDS}s"
                )

            # K. OLED
            if time.monotonic() - last_oled_refresh >= OLED_REFRESH_SECONDS:
                oled_display(oled, current_animal, servo.is_open, meal_count,
                             time_str, current_distance, decision.get("oled_state", ""))
                last_oled_refresh = time.monotonic()

            # L. Etat terminal
            if servo.is_open:
                servo_state = "OUVERT MANUEL" if is_manual_open else (
                    f"OUVERT {max(0, int(gate_open_until-time.monotonic()))}s"
                )
            else:
                remaining = max(0, int(cooldown_until-time.monotonic()))
                servo_state = f"FERME PAUSE {remaining}s" if remaining else "FERME PRET"

            print(f"[ETAT] {servo_state} | REPAS={meal_count} | MODE={MODE}")
            time.sleep(LOOP_DELAY)

    except KeyboardInterrupt:
        print("\\n[SYSTEME] Arrêt demandé par utilisateur.")
        logger.log_event("SYSTEM_STOP", details=f"Arrêt Ctrl+C; mode={MODE}")

    except Exception as exc:
        print("\\n[SYSTEME] ERREUR GENERALE:", exc)
        set_led(leds, "red")
        try:
            logger.log_event("SYSTEM_ERROR", details=f"{MODE}: {exc}")
        except Exception:
            pass

    finally:
        print("[SYSTEME] Fermeture des composants...")
        if servo is not None:
            try:
                servo.close_gate()
            except Exception as exc:
                print("[SERVO]", exc)

        for component in (camera, classifier, distance_sensor, button,
                          rtc, leds, buzzer, oled, servo):
            if component is not None:
                try:
                    component.close()
                except Exception as exc:
                    print("[CLEANUP]", type(component).__name__, exc)

        print("[SYSTEME] Arrêt propre terminé.")


if __name__ == "__main__":
    main()
