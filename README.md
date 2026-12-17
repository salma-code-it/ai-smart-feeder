# AI Smart Pet Feeder

Distributeur de croquettes intelligent pour chats, basé sur un **Raspberry Pi 5** et un modèle de vision **YOLO26n** exécuté directement sur la carte.

Projet de fin de module (PFM) — *Introduction aux systèmes embarqués*, Pr. ABOUHILAL Abdelmoula, M1 Intelligence Artificielle, Faculté des Sciences Semlalia, Université Cadi Ayyad, A.U. 2026/2027.

**Équipe :** Halima Driouch, [autres membres à compléter]

---

## 1. Principe de fonctionnement

Le système n'ouvre la trappe qu'au chat.

1. La caméra capture une image (640×480) à chaque tour de boucle.
2. YOLO26n (format NCNN, 320 px, confiance 0,35) détecte un chat ou un chien.
3. Le capteur à ultrasons US-100 mesure la distance de l'animal.
4. Règles de décision :
   - **Chat** détecté sur 2 images consécutives, à moins de 40 cm : le servomoteur ouvre la trappe pendant 30 s (3 bips, LED verte).
   - **Chien** détecté : la trappe reste fermée ou se referme, le buzzer sonne 3 s (LED rouge).
   - Après un repas, une pause de 30 s empêche une nouvelle ouverture (LED jaune).
   - La trappe se referme après 3 images sans animal.
5. Un **bouton poussoir** ouvre ou ferme la trappe manuellement.
6. L'écran **OLED** affiche l'état, la distance et le nombre de repas.
7. Chaque événement est enregistré dans `logs/feeding_log.csv`.

| LED | Signification |
|---|---|
| Rouge | Alerte (chien) ou système arrêté |
| Jaune | Surveillance, attente ou pause entre deux repas |
| Verte | Trappe ouverte (repas en cours) |

## 2. Matériel

| Composant | Rôle |
|---|---|
| Raspberry Pi 5 + alimentation officielle + carte microSD | Plateforme (Raspberry Pi OS) |
| Caméra CSI | Capture des images pour YOLO |
| Capteur à ultrasons US-100 (mode GPIO 3,3 V, cavalier retiré) | Mesure de la distance |
| RTC DS3231 (I2C) | Horloge temps réel |
| Capteur de vibration SW-420 | Testé (`tests/test_sw420.py`), non utilisé par `main.py` |
| Servomoteur SG90 | Trappe (0° fermée, 90° ouverte) |
| Buzzer + transistor | Alertes sonores |
| 3 LED (rouge, jaune, verte) + résistances | Indicateurs d'état |
| Bouton poussoir | Ouverture et fermeture manuelles |
| OLED SSD1306 128×64 (I2C) | Affichage de l'état |

### Câblage (numérotation BCM, broche physique entre parenthèses)

| Composant | Connexion |
|---|---|
| OLED SSD1306 (0x3C) | SDA → GPIO2 (3), SCL → GPIO3 (5) |
| RTC DS3231 (0x68) | Même bus I2C 1 que l'OLED |
| Bouton poussoir | GPIO27 (13) vers GND |
| SW-420 | DO → GPIO26 (37) |
| Caméra | Connecteur CAM (nappe CSI) |
| US-100 | TRIG → GPIO23 (16), ECHO → GPIO24 (18) |
| Servomoteur SG90 | Signal → GPIO18 (12) |
| Buzzer | Base du transistor → GPIO22 (15) |
| LED rouge / jaune / verte | GPIO5 (29) / GPIO6 (31) / GPIO13 (33) |

Ces affectations sont centralisées dans `utils/config.py`.

> **Sécurité :** les GPIO du Raspberry Pi fonctionnent en 3,3 V. Ne pas alimenter le servomoteur directement depuis les broches du Pi : utiliser une alimentation externe avec masse commune. Éteindre la carte (`sudo shutdown now`) avant de modifier le câblage.

## 3. Structure du dépôt

```
ai-smart-feeder/
├── main.py                  # Programme principal (boucle de contrôle)
├── test_live.py             # Diagnostic complet de tous les composants
├── requirements.txt         # Dépendances Python
├── actuators/               # buzzer.py, led.py, servo.py
├── sensors/                 # button.py, camera.py, distance_sensor.py, rtc.py
├── display/                 # oled.py, test_i2c.py
├── ai/
│   ├── cat_classifier.py    # Chargement de YOLO et détection chat/chien
│   └── models/yolo26n_ncnn_model/   # Modèle exporté au format NCNN
├── utils/                   # config.py, decision.py, logger.py
├── tests/                   # Tests unitaires par composant
├── logs/feeding_log.csv     # Journal des événements
└── data/feeding_history.csv # Historique par défaut du logger
```

## 4. Installation

### 4.1 Préparer le Raspberry Pi

1. Installer **Raspberry Pi OS** (64 bits) sur la carte microSD, puis se connecter en SSH, VNC ou directement.
2. Activer l'I2C : `sudo raspi-config` → *Interface Options* → *I2C* → *Yes*.
3. Brancher la caméra CSI, puis redémarrer : `sudo reboot`.
4. Vérifier la détection de l'OLED et du RTC : `sudo i2cdetect -y 1` doit afficher `3c` et `68`.

### 4.2 Installer les paquets système

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip python3-picamera2 python3-lgpio python3-opencv python3-numpy i2c-tools
```

### 4.3 Récupérer le projet et installer les dépendances

```bash
git clone https://github.com/salma-code-it/ai-smart-feeder.git
cd ai-smart-feeder

python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt
```

L'option `--system-site-packages` donne au projet accès à `picamera2`, `lgpio` et OpenCV installés avec `apt`. L'installation d'`ultralytics` est longue, car elle télécharge aussi PyTorch.

### 4.4 Vérifier l'installation

```bash
python3 test_live.py
```

Ce script teste chaque composant (caméra, US-100, RTC, servomoteur, LED, buzzer, OLED, modèle YOLO) et affiche un diagnostic.

## 5. Lancement

Depuis la racine du projet, avec l'environnement virtuel activé :

```bash
python3 main.py
```

Le programme initialise les composants un par un (OLED, LED, buzzer, servomoteur, bouton, RTC, capteur de distance, caméra, modèle YOLO), puis démarre la boucle de contrôle. Appuyer sur **Ctrl+C** pour arrêter proprement le système (trappe refermée, LED rouge).

> `main.py` doit être lancé depuis la racine du dépôt : le chemin du modèle (`./ai/models/yolo26n_ncnn_model`) et celui du journal (`logs/feeding_log.csv`) sont relatifs.

## 6. Tests unitaires

Chaque composant se teste séparément, avant d'assembler le montage :

| Script | Composant testé |
|---|---|
| `tests/test_us100.py`, `tests/test1.py` | Capteur à ultrasons US-100 (TRIG, ECHO, niveau de GPIO24) |
| `tests/test_camera_distance.py` | Caméra déclenchée par la distance |
| `tests/test_sg90.py` | Servomoteur SG90 (0°, 90°, 180°) |
| `tests/test_leds_bouton.py` | LED et bouton poussoir |
| `tests/test_buzzer.py`, `tests/test2_buzzer.py`, `tst_buzzer.py` | Buzzer (actif/passif, PWM, transistor) |
| `tests/test_oled.py`, `display/test_i2c.py` | Écran OLED SSD1306 |
| `tests/test_ds3231.py` | RTC DS3231 (heure et température) |
| `tests/test_sw420.py` | Capteur de vibration SW-420 |
| `test_live.py` | Diagnostic complet de tous les composants |

Exemple : `python3 tests/test_sg90.py`

## 7. Journalisation

Chaque événement est ajouté à `logs/feeding_log.csv` :

```
timestamp,event,animal,distance_cm,gate_status,details
2026-12-08 15:56:45,FEEDING_STARTED,cat,N/A,opened_90,Repas numero 1
```

| Événement | Signification |
|---|---|
| `SYSTEM_START` / `SYSTEM_STOP` | Démarrage et arrêt du système |
| `CAT_DETECTED` / `CAT_LEFT` | Chat détecté / chat parti |
| `FEEDING_STARTED` / `FEEDING_DELAY` | Repas distribué / repas retardé |
| `DOG_BLOCKED` | Chien détecté, ouverture bloquée |
| `GATE_CLOSED` | Trappe refermée |
| `MANUAL_OPEN` / `MANUAL_CLOSE` / `MANUAL_FEED` | Actions manuelles avec le bouton |
| `ERROR_SENSOR` | Mesure du US-100 invalide |

## 8. Paramètres

| Paramètre | Fichier | Valeur |
|---|---|---|
| Distance maximale pour ouvrir la trappe | `main.py` (`DISTANCE_LIMIT_CM`) | 40 cm |
| Durée d'ouverture de la trappe | `main.py` (`GATE_OPEN_SECONDS`) | 30 s |
| Pause entre deux repas | `main.py` (`COOLDOWN_SECONDS`) | 30 s |
| Images pour confirmer un chat / l'absence d'animal | `main.py` | 2 / 3 |
| Durée de l'alarme chien | `main.py` (`DOG_BUZZER_DURATION`) | 3 s |
| Seuil de confiance YOLO, taille d'image | `utils/config.py` | 0,35 ; 320 px |
| Broches GPIO, adresses I2C, angles du servomoteur | `utils/config.py` | voir section 2 |

## 9. Dépannage

| Problème | Piste |
|---|---|
| `ERROR_SENSOR` répété | Vérifier le câblage du US-100 : 3,3 V, GND, TRIG, ECHO, cavalier retiré (mode GPIO). `tests/test1.py` vérifie le niveau de GPIO24. |
| OLED ou RTC non détectés | Activer l'I2C, puis `sudo i2cdetect -y 1` (adresses `3c` et `68`). |
| Erreur d'initialisation de la caméra | Vérifier la nappe CSI, puis `rpicam-hello`. |
| `RPi.GPIO` ne fonctionne pas | Normal sur Raspberry Pi 5 : le projet utilise `gpiozero` avec le pilote `lgpio`. |
| Servomoteur qui tremble ou redémarre le Pi | Alimentation externe avec masse commune. |

## 10. Crédits et bibliothèques

- [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) : modèle YOLO26n pré-entraîné (classes COCO : chat, chien), exporté au format [NCNN](https://github.com/Tencent/ncnn).
- [gpiozero](https://gpiozero.readthedocs.io) et [lgpio](http://abyz.me.uk/lg/) : gestion des GPIO.
- [Picamera2](https://github.com/raspberrypi/picamera2) : capture caméra.
- [OpenCV](https://opencv.org), [NumPy](https://numpy.org), [Pillow](https://python-pillow.org) : traitement d'images.
- [luma.oled](https://luma-oled.readthedocs.io) : écran OLED SSD1306.
- [smbus2](https://github.com/kplattner/smbus2) : communication I2C avec le DS3231.
- Assistance par IA : [à compléter si utilisée, comme l'exige le sujet du PFM].
