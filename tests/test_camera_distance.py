import os
import subprocess
from datetime import datetime
from time import sleep
from gpiozero import DistanceSensor

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

# US-100 : Trigger = GPIO 23 (Pin 16), Echo = GPIO 24 (Pin 18)
capteur_dist = DistanceSensor(echo=24, trigger=23, max_distance=2.0)
IMAGE_PATH = "test_cam_dist.jpg"
SEUIL_APPROCHE_CM = 25.0


def capturer_et_verifier_photo():
    cmd = [
        "rpicam-still",
        "-o", IMAGE_PATH,
        "-t", "300",
        "--width", "640",
        "--height", "480",
        "-n",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not os.path.exists(IMAGE_PATH):
        return False, f"Erreur caméra : {res.stderr.strip()}"

    if HAS_CV2:
        img = cv2.imread(IMAGE_PATH)
        if img is None:
            return False, "Fichier image illisible par OpenCV"
        h, w, _ = img.shape
        luminosite = round(float(img.mean()), 1)
        return True, f"Photo OK ({w}x{h}, luminosité: {luminosite})"

    taille_ko = round(os.path.getsize(IMAGE_PATH) / 1024, 1)
    return True, f"Photo OK ({taille_ko} Ko)"


print("=== TEST COMBINÉ : CAMÉRA CSI + CAPTEUR US-100 ===")
print("1. Vérification initiale de la caméra CSI...")
ok_init, msg_init = capturer_et_verifier_photo()
print(f"   -> {msg_init}")

if not ok_init:
    print("Vérifiez la nappe CSI de la caméra (pi éteint) avant de continuer.")

print(f"\n2. Surveillance US-100 active (approchez la main < {SEUIL_APPROCHE_CM} cm pour déclencher la caméra).")
print("Appuyez sur Ctrl+C pour arrêter.\n")

try:
    while True:
        heure = datetime.now().strftime("%H:%M:%S")
        distance_cm = round(capteur_dist.distance * 100, 1)

        if distance_cm <= SEUIL_APPROCHE_CM:
            ok_cam, msg_cam = capturer_et_verifier_photo()
            print(f"[{heure}] Distance : {distance_cm:5.1f} cm | APPROCHE -> {msg_cam}")
            sleep(1.5)
        else:
            print(f"[{heure}] Distance : {distance_cm:5.1f} cm | En attente (objet > {SEUIL_APPROCHE_CM} cm)")
            sleep(0.5)

except KeyboardInterrupt:
    print("\nTest combiné arrêté.")
finally:
    capteur_dist.close()
