
import argparse
import time
import json
from datetime import datetime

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


# =========================================================
# CONFIGURATION DU TEST CONTINU
# =========================================================

DISTANCE_LIMIT_CM = 40.0

GATE_OPEN_SECONDS = 3.0
COOLDOWN_SECONDS = 30.0

CAT_CONFIRM_FRAMES = 2
NO_ANIMAL_CONFIRM_FRAMES = 3

LOOP_DELAY = 0.25
OLED_REFRESH_SECONDS = 1.0

BUZZER_FREQUENCY = 2000
DOG_BUZZER_FREQUENCY = 2000
DOG_BUZZER_DURATION = 3.0


# =========================================================
# ARGUMENTS
# =========================================================

def parse_args():
    parser = argparse.ArgumentParser(
        description="Smart Pet Feeder - Raspberry Pi 5"
    )
    parser.add_argument("--now", action="store_true")
    parser.add_argument("--schedule-test", action="store_true")
    return parser.parse_args()


# =========================================================
# NORMALISATION YOLO
# =========================================================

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


# =========================================================
# INFORMATIONS YOLO POUR LE CSV
# =========================================================

def detection_details(prediction, extra=""):

    if not isinstance(prediction, dict):
        return extra

    confidence = prediction.get("confidence", None)
    detections = prediction.get("detections", [])

    if confidence is not None:
        confidence_text = f"YOLO confidence={confidence}"
    else:
        confidence_text = "YOLO confidence=N/A"

    detections_text = json.dumps(
        detections,
        ensure_ascii=False
    )

    result = (
        f"{extra} | {confidence_text} | "
        f"Detections={detections_text}"
    )

    return result.strip(" |")


# =========================================================
# BUZZER
# =========================================================

def buzzer_beep(buzzer, duration=0.15):

    if buzzer is None:
        return

    try:
        buzzer.beep(
            duration=duration,
            frequency=BUZZER_FREQUENCY,
            duty_cycle=0.5
        )

    except TypeError:
        try:
            buzzer.beep(duration=duration)
        except Exception as e:
            print("[BUZZER] Erreur:", e)

    except Exception as e:
        print("[BUZZER] Erreur:", e)


def cat_sound(buzzer):
    """Trois bips courts au debut de chaque repas."""

    for _ in range(3):
        buzzer_beep(buzzer, duration=0.15)
        time.sleep(0.12)


def dog_sound(buzzer):
    """Alarme forte lors de la detection d'un chien."""

    if buzzer is None:
        return

    try:
        buzzer.dog_detected()
    except Exception as e:
        print("[BUZZER] Erreur alarme chien:", e)


# =========================================================
# LED
# =========================================================

def led_red(leds):

    if leds is not None:
        try:
            leds.error()
        except Exception as e:
            print("[LED RED]", e)


def led_yellow(leds):

    if leds is not None:
        try:
            leds.waiting()
        except Exception as e:
            print("[LED YELLOW]", e)


def led_green(leds):

    if leds is not None:
        try:
            leds.dispensing()
        except Exception as e:
            print("[LED GREEN]", e)


# =========================================================
# OLED
# =========================================================

def oled_display(
    oled,
    animal,
    servo_open,
    meal_count,
    time_str,
    distance_cm
):

    if oled is None or oled.device is None:
        return

    distance_text = (
        f"{distance_cm:.1f}cm"
        if distance_cm is not None
        else "--cm"
    )

    servo_text = "OUVERT" if servo_open else "FERME"

    try:
        oled.show_message(
            "SMART PET FEEDER",
            f"IA: {animal.upper()}",
            f"SERVO: {servo_text} R:{meal_count}",
            f"{time_str} D:{distance_text}"
        )

    except Exception as e:
        print("[OLED] Erreur:", e)


def oled_alert(oled, title, line1, line2):

    if oled is None or oled.device is None:
        return

    try:
        oled.show_alert(title, line1, line2)

    except Exception as e:
        print("[OLED] Erreur alerte:", e)


# =========================================================
# FONCTION PRINCIPALE
# =========================================================

def main():

    parse_args()

    print("\n==============================================")
    print("       SMART PET FEEDER - TEST CONTINU")
    print("==============================================")

    oled = None
    leds = None
    buzzer = None
    servo = None
    button = None
    rtc = None
    distance_sensor = None
    camera = None
    classifier = None

    logger = FeedingLogger(log_file=config.LOG_FILE)

    # Compteurs
    meal_count = 0
    cat_confirm_count = 0
    no_animal_count = 0

    # Temporisateurs
    gate_open_until = 0.0
    cooldown_until = 0.0

    # Mode manuel
    is_manual_open = False

    # Alertes
    last_dog_sound = 0.0
    last_oled_refresh = 0.0

    # Etat courant
    current_animal = "no_animal"
    current_distance = None

    # Informations YOLO courantes
    prediction = None

    try:

        # =================================================
        # 1. OLED
        # =================================================

        print("\n[1/9] Initialisation OLED...")

        oled = OLEDDisplay(
            port=config.I2C_BUS,
            address=config.OLED_ADDRESS,
            width=config.OLED_WIDTH,
            height=config.OLED_HEIGHT
        )

        if oled.device is not None:
            oled.show_boot(
                "SMART PET FEEDER",
                "DEMARRAGE..."
            )

        # =================================================
        # 2. LED
        # =================================================

        print("[2/9] Initialisation LED...")

        leds = LEDController(
            red_pin=config.LED_RED_PIN,
            yellow_pin=config.LED_YELLOW_PIN,
            green_pin=config.LED_GREEN_PIN
        )

        led_red(leds)

        # =================================================
        # 3. BUZZER
        # =================================================

        print("[3/9] Initialisation buzzer...")

        buzzer = BuzzerController(
            pin=getattr(config, "BUZZER_PIN", 22),
            frequency=BUZZER_FREQUENCY
        )

        # =================================================
        # 4. SERVO
        # =================================================

        print("[4/9] Initialisation servo...")

        servo = ServoController(
            pin=config.SERVO_PIN,
            closed_angle=0,
            open_angle=90
        )

        servo.close_gate()

        # =================================================
        # 5. BOUTON
        # =================================================

        print("[5/9] Initialisation bouton...")

        button = PushButton(
            pin=getattr(config, "BUTTON_PIN", 27)
        )

        # =================================================
        # 6. RTC
        # =================================================

        print("[6/9] Initialisation DS3231...")

        rtc = RTC(bus_number=config.I2C_BUS)

        if rtc.oscillator_stopped():
            print("[RTC] Synchronisation de l'heure...")
            rtc.set_datetime(datetime.now())

        # =================================================
        # 7. US100
        # =================================================

        print("[7/9] Initialisation US100...")

        distance_sensor = DistanceSensor(
            trig_pin=config.US100_TRIG_PIN,
            echo_pin=config.US100_ECHO_PIN,
            threshold_cm=DISTANCE_LIMIT_CM
        )

        # =================================================
        # 8. CAMERA
        # =================================================

        print("[8/9] Initialisation camera...")

        if oled is not None and oled.device is not None:
            oled.show_boot(
                "SMART PET FEEDER",
                "CAMERA..."
            )

        camera = CameraSensor(
            width=config.CAMERA_WIDTH,
            height=config.CAMERA_HEIGHT
        )

        # =================================================
        # 9. YOLO
        # =================================================

        print("[9/9] Chargement YOLO...")

        if oled is not None and oled.device is not None:
            oled.show_boot(
                "SMART PET FEEDER",
                "CHARGEMENT YOLO..."
            )

        classifier = CatClassifier(
            model_path=config.MODEL_PATH,
            confidence=config.AI_CONFIDENCE,
            image_size=config.AI_IMAGE_SIZE
        )

        # Systeme pret
        led_yellow(leds)

        logger.log_event(
            "SYSTEM_START",
            details="Test continu initialise"
        )

        print("\n==============================================")
        print("              SYSTEME PRET")
        print("==============================================")
        print("CHAT + DISTANCE < 40 cm : OUVERTURE 3s")
        print("APRES 3s : FERMETURE")
        print("PAUSE OBLIGATOIRE : 30s")
        print("CHAT TOUJOURS PRESENT : NOUVEAU REPAS APRES PAUSE")
        print("CHIEN : FERMETURE IMMEDIATE + ALARME")
        print("BOUTON : OUVERTURE / FERMETURE MANUELLE")
        print("BUZZER : 3 BIPS CHAT / ALARME CHIEN")
        print("==============================================\n")

        # =================================================
        # BOUCLE PRINCIPALE
        # =================================================

        while True:

            # ---------------------------------------------
            # A. HEURE RTC
            # ---------------------------------------------

            try:
                now_dt = rtc.get_datetime()

                if now_dt is None:
                    now_dt = datetime.now()

            except Exception as e:
                print("[RTC] Erreur:", e)
                now_dt = datetime.now()

            time_str = now_dt.strftime("%H:%M:%S")

            # ---------------------------------------------
            # B. BOUTON MANUEL
            # ---------------------------------------------

            if button.consume_press():

                if servo.is_open:

                    servo.close_gate()

                    is_manual_open = False
                    gate_open_until = 0.0

                    cooldown_until = (
                        time.monotonic() + COOLDOWN_SECONDS
                    )

                    cat_confirm_count = 0
                    no_animal_count = 0

                    led_yellow(leds)
                    buzzer_beep(buzzer, 0.15)

                    print(
                        f"[{time_str}] BOUTON : FERMETURE MANUELLE"
                    )

                    logger.log_event(
                        "MANUAL_CLOSE",
                        gate_status="closed_0",
                        details="Fermeture par bouton"
                    )

                else:

                    servo.open_gate()

                    is_manual_open = True
                    gate_open_until = 0.0
                    cooldown_until = 0.0

                    no_animal_count = 0

                    led_green(leds)
                    buzzer_beep(buzzer, 0.15)

                    print(
                        f"[{time_str}] BOUTON : OUVERTURE MANUELLE"
                    )

                    logger.log_event(
                        "MANUAL_OPEN",
                        gate_status="opened_90",
                        details="Ouverture par bouton"
                    )

                time.sleep(0.2)

            # ---------------------------------------------
            # C. DISTANCE US100
            # ---------------------------------------------

            try:

                current_distance = distance_sensor.get_distance()

                if current_distance is not None:
                    print(
                        f"[US100] Distance : {current_distance:.1f} cm"
                    )

            except Exception as e:

                current_distance = None
                print("[US100] Erreur:", e)

            # ---------------------------------------------
            # D. CAMERA
            # ---------------------------------------------

            try:

                frame = camera.capture_frame()

                if frame is None:
                    raise RuntimeError("Image camera vide")

            except Exception as e:

                print("[CAMERA] ERREUR:", e)

                if servo.is_open:
                    servo.close_gate()

                is_manual_open = False
                gate_open_until = 0.0

                cooldown_until = (
                    time.monotonic() + COOLDOWN_SECONDS
                )

                led_red(leds)

                oled_alert(
                    oled,
                    "ERREUR CAMERA",
                    "VERIFIER CAMERA",
                    time_str
                )

                logger.log_event(
                    "CAMERA_ERROR",
                    details=str(e)
                )

                time.sleep(LOOP_DELAY)
                continue

            # ---------------------------------------------
            # E. YOLO
            # ---------------------------------------------

            try:

                prediction = classifier.predict(frame)
                animal = normalize_animal(prediction)

            except Exception as e:

                print("[AI] ERREUR:", e)
                animal = "no_animal"
                prediction = None

                led_red(leds)

                logger.log_event(
                    "AI_ERROR",
                    details=str(e)
                )

            current_animal = animal

            # Informations de détection pour les événements
            yolo_details = detection_details(prediction)

            # ---------------------------------------------
            # F. CHIEN : PRIORITE ABSOLUE
            # ---------------------------------------------

            if animal in ("dog", "cat_and_dog"):

                print(f"[{time_str}] CHIEN DETECTE !")

                cat_confirm_count = 0
                no_animal_count = 0

                if servo.is_open:
                    servo.close_gate()

                is_manual_open = False
                gate_open_until = 0.0

                cooldown_until = (
                    time.monotonic() + COOLDOWN_SECONDS
                )

                led_red(leds)

                oled_alert(
                    oled,
                    "CHIEN DETECTE",
                    "ACCES REFUSE",
                    "SERVO: FERME"
                )

                if time.monotonic() - last_dog_sound >= 4.0:

                    dog_sound(buzzer)
                    last_dog_sound = time.monotonic()

                logger.log_event(
                    "DOG_BLOCKED",
                    animal=animal,
                    distance_cm=current_distance,
                    gate_status="closed_0",
                    details=detection_details(
                        prediction,
                        "Chien detecte par YOLO"
                    )
                )

            # ---------------------------------------------
            # G. CHAT DETECTE
            # ---------------------------------------------

            elif animal == "cat":

                no_animal_count = 0

                distance_valid = (
                    current_distance is not None
                    and current_distance < DISTANCE_LIMIT_CM
                )

                # Chat trop loin ou distance invalide
                if not distance_valid:

                    cat_confirm_count = 0

                    if servo.is_open and not is_manual_open:

                        servo.close_gate()
                        gate_open_until = 0.0

                        cooldown_until = (
                            time.monotonic() + COOLDOWN_SECONDS
                        )

                        logger.log_event(
                            "GATE_CLOSED",
                            animal="cat",
                            distance_cm=current_distance,
                            gate_status="closed_0",
                            details=detection_details(
                                prediction,
                                "Chat trop loin ou distance invalide"
                            )
                        )

                    led_yellow(leds)

                    print(
                        f"[{time_str}] CHAT DETECTE MAIS DISTANCE "
                        f"NON VALIDE : {current_distance}"
                    )

                else:

                    cat_confirm_count += 1

                    # Servo deja ouvert : repas en cours
                    if servo.is_open:

                        led_green(leds)

                    # Pause obligatoire apres un repas
                    elif time.monotonic() < cooldown_until:

                        led_yellow(leds)
                        cat_confirm_count = 0

                    # Nouveau repas apres confirmation du chat
                    elif cat_confirm_count >= CAT_CONFIRM_FRAMES:

                        meal_count += 1

                        servo.open_gate()

                        is_manual_open = False

                        gate_open_until = (
                            time.monotonic() + GATE_OPEN_SECONDS
                        )

                        cat_confirm_count = 0
                        no_animal_count = 0

                        led_green(leds)

                        cat_sound(buzzer)

                        print(
                            f"[{time_str}] CHAT CONFIRME "
                            f"-> REPAS #{meal_count}"
                        )

                        print(
                            "[SERVO] OUVERT PENDANT 3 SECONDES"
                        )

                        logger.log_event(
                            "FEEDING_STARTED",
                            animal="cat",
                            distance_cm=current_distance,
                            gate_status="opened_90",
                            details=detection_details(
                                prediction,
                                f"Repas #{meal_count}"
                            )
                        )

                    else:

                        led_yellow(leds)

            # ---------------------------------------------
            # H. AUCUN ANIMAL
            # ---------------------------------------------

            else:

                cat_confirm_count = 0

                if servo.is_open and not is_manual_open:

                    no_animal_count += 1

                    if no_animal_count >= NO_ANIMAL_CONFIRM_FRAMES:

                        servo.close_gate()

                        gate_open_until = 0.0

                        cooldown_until = (
                            time.monotonic() + COOLDOWN_SECONDS
                        )

                        no_animal_count = 0

                        led_yellow(leds)

                        print(
                            f"[{time_str}] CHAT ABSENT -> FERMETURE"
                        )

                        logger.log_event(
                            "GATE_CLOSED",
                            animal="no_animal",
                            gate_status="closed_0",
                            details=detection_details(
                                prediction,
                                "Chat absent - pause 30 secondes"
                            )
                        )

                elif not servo.is_open:

                    led_yellow(leds)

            # ---------------------------------------------
            # I. FERMETURE AUTOMATIQUE APRES 3 SECONDES
            # ---------------------------------------------

            now = time.monotonic()

            if (
                servo.is_open
                and not is_manual_open
                and gate_open_until > 0
                and now >= gate_open_until
            ):

                servo.close_gate()

                gate_open_until = 0.0

                # La pause commence apres chaque fermeture.
                cooldown_until = now + COOLDOWN_SECONDS

                cat_confirm_count = 0
                no_animal_count = 0

                led_yellow(leds)

                print(
                    f"[{time_str}] FIN DES 3s -> SERVO FERME"
                )

                print(
                    "[SYSTEME] PAUSE OBLIGATOIRE DE 30 SECONDES"
                )

                logger.log_event(
                    "GATE_CLOSED",
                    gate_status="closed_0",
                    details=detection_details(
                        prediction,
                        "Fin ouverture 3s - pause obligatoire 30s"
                    )
                )

            # ---------------------------------------------
            # J. AFFICHAGE OLED
            # ---------------------------------------------

            now = time.monotonic()

            if now - last_oled_refresh >= OLED_REFRESH_SECONDS:

                oled_display(
                    oled=oled,
                    animal=current_animal,
                    servo_open=servo.is_open,
                    meal_count=meal_count,
                    time_str=time_str,
                    distance_cm=current_distance
                )

                last_oled_refresh = now

            # ---------------------------------------------
            # K. INFORMATIONS TERMINAL
            # ---------------------------------------------

            if servo.is_open:

                if is_manual_open:
                    servo_state = "OUVERT MANUEL"

                else:
                    remaining = max(
                        0,
                        int(gate_open_until - time.monotonic())
                    )

                    servo_state = f"OUVERT {remaining}s"

            else:

                remaining = max(
                    0,
                    int(cooldown_until - time.monotonic())
                )

                if remaining > 0:
                    servo_state = f"FERME PAUSE {remaining}s"

                else:
                    servo_state = "FERME PRET"

            distance_info = (
                f"{current_distance:.1f}cm"
                if current_distance is not None
                else "INVALIDE"
            )

            print(
                f"[{time_str}] "
                f"IA={animal.upper()} | "
                f"DIST={distance_info} | "
                f"SERVO={servo_state} | "
                f"REPAS={meal_count}"
            )

            time.sleep(LOOP_DELAY)

    # =====================================================
    # ARRET
    # =====================================================

    except KeyboardInterrupt:

        print("\n[SYSTEME] Arret demande par utilisateur")

        logger.log_event(
            "SYSTEM_STOP",
            details="Arret manuel Ctrl+C"
        )

    except Exception as e:

        print("\n[SYSTEME] ERREUR GENERALE:", e)

        led_red(leds)

        try:
            logger.log_event(
                "SYSTEM_ERROR",
                details=str(e)
            )
        except Exception:
            pass

    finally:

        print("\n[SYSTEME] Fermeture des composants...")

        if servo is not None:

            try:
                servo.close_gate()
            except Exception as e:
                print("[SERVO]", e)

        components = (
            camera,
            classifier,
            distance_sensor,
            button,
            rtc,
            leds,
            buzzer,
            oled,
            servo
        )

        for component in components:

            if component is not None:

                try:
                    component.close()

                except Exception as e:
                    print(
                        "[CLEANUP]",
                        type(component).__name__,
                        e
                    )

        print("[SYSTEME] Arret propre termine.")


if __name__ == "__main__":
    main()
