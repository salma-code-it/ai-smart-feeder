# 🐱 AI Smart Pet Feeder

**Un distributeur intelligent de croquettes qui reconnaît le chat et bloque l'accès au chien.**

[![Raspberry Pi 5](https://img.shields.io/badge/Raspberry%20Pi-5-C51A4A?logo=raspberrypi&logoColor=white)](https://www.raspberrypi.com/documentation/computers/raspberry-pi-5.html)
[![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://docs.python.org/3/)
[![YOLO26n](https://img.shields.io/badge/Vision-YOLO26n%20NCNN-00FFFF)](https://docs.ultralytics.com/)
[![Edge AI](https://img.shields.io/badge/IA-100%25%20locale-2ea44f)](https://github.com/Tencent/ncnn)

Projet de fin de module (PFM) — *Introduction aux systèmes embarqués*  
Pr. ABOUHILAL Abdelmoula  
M1 Intelligence Artificielle — Faculté des Sciences Semlalia  
Université Cadi Ayyad — Année universitaire 2026/2027

**Équipe :** *Salma Belaicha & Halima Driouch*

---

## 📑 Sommaire

1. [Présentation du projet](#-présentation-du-projet)
2. [Principe de fonctionnement](#-principe-de-fonctionnement)
3. [Matériel et câblage](#-matériel-et-câblage)
4. [Structure du dépôt](#-structure-du-dépôt)
5. [Installation](#-installation)
6. [Lancement](#-lancement)
7. [Tests](#-tests)
8. [Journalisation](#-journalisation)
9. [Paramètres de configuration](#️-paramètres-de-configuration)
10. [Dépannage](#-dépannage)
11. [Limites actuelles](#-limites-actuelles)
12. [Perspectives](#-perspectives)
13. [Bibliothèques utilisées](#-bibliothèques-utilisées)

---

## ✨ Présentation du projet

AI Smart Pet Feeder est un distributeur automatique de nourriture pour chats réalisé avec un Raspberry Pi 5 et un système de vision par ordinateur.

Son objectif est de reconnaître un chat à proximité du distributeur, de vérifier sa distance et de commander automatiquement une trappe motorisée.

Le système utilise :

- 🧠 **Intelligence artificielle embarquée :** YOLO26n au format NCNN pour détecter les chats et les chiens.
- 📏 **Capteur ultrasonique US-100 :** pour mesurer la distance de l'animal.
- ⚙️ **Servomoteur SG90 :** pour ouvrir et fermer la trappe.
- 🚨 **Buzzer :** pour signaler les événements importants.
- 💡 **LED RGB (rouge, jaune, verte) :** pour indiquer l'état du système.
- 🖥️ **Écran OLED :** pour afficher les informations.
- 🕒 **RTC DS3231 :** pour disposer d'une horloge temps réel.
- 🖐️ **Bouton poussoir :** pour commander manuellement la trappe.
- 🧾 **Journal CSV :** pour conserver l'historique des événements.

Le traitement de l'image est effectué localement sur le Raspberry Pi, sans dépendance à un service cloud.

## 🎥 Démonstration vidéo

Découvrez la démonstration réelle du projet AI Smart Pet Feeder : détection du chat et du chien, commande manuelle et fonctionnement du distributeur.

📹 **[Regarder la vidéo du projet sur Google Drive](https://drive.google.com/drive/folders/1Iimo3IBRoSZWgx7LPc8dQxkC9h1TD4E6?usp=sharing)**

## 🌐 Plateforme de documentation interactive

Une page web présente le prototype avec nos vraies photos. Un clic sur un composant ouvre sa fiche : définition, rôle dans le projet, câblage, fichier de code et test associés.

### Ouvrir la plateforme

1. Télécharger le dépôt (bouton **Code → Download ZIP** sur GitHub) ou le cloner :

```bash
git clone https://github.com/salma-code-it/ai-smart-feeder.git
```

2. Ouvrir le fichier `docs/index.html` dans un navigateur (double-clic).

Aucune installation n'est nécessaire : la page fonctionne hors ligne.

### Contenu

- Une vue d'ensemble du prototype avec des repères cliquables.
- Une fiche pour chacun des 9 composants.
- Le schéma de décision : caméra, YOLO26n, décision, trappe et alarme, journal CSV.
- Une galerie de photos du prototype.

Les photos sont dans `docs/photos/` : remplacer un fichier (même nom, format JPG) change l'image correspondante.

## 🔍 Principe de fonctionnement

### Architecture générale

```mermaid
flowchart TD
    CAM[Caméra CSI] --> YOLO[YOLO26n NCNN]
    US[Capteur US-100] --> DEC{Logique de décision}
    YOLO --> DEC
    BTN[Bouton poussoir] --> DEC
    RTC[RTC DS3231] --> DEC

    DEC --> SERVO[Servo SG90]
    DEC --> LED[LED rouge / jaune / verte]
    DEC --> BUZZER[Buzzer]
    DEC --> OLED[Écran OLED]
    DEC --> CSV[(Journal CSV)]
```

### Étapes de fonctionnement

1. La caméra capture des images de résolution 640 × 480.
2. YOLO26n analyse les images avec une taille d'entrée de 320 pixels et un seuil de confiance de 0,35.
3. Le système identifie le chat, le chien ou l'absence d'animal.
4. Le capteur US-100 mesure la distance de l'animal.
5. Le programme applique les règles de décision.
6. Le servo commande la trappe et les indicateurs LED, OLED et buzzer signalent l'état.
7. Les événements sont enregistrés dans un fichier CSV.

### Règles de décision

| Situation | Réaction |
|---|---|
| Chat détecté sur 2 images consécutives et distance inférieure à 40 cm | Ouverture automatique de la trappe |
| Chien détecté, seul ou avec un chat | Fermeture immédiate, LED rouge et alarme |
| Chat à 40 cm ou plus | Pas d'ouverture automatique |
| Distance invalide | Pas d'ouverture automatique |
| Aucun animal sur 3 images consécutives | Fermeture de la trappe automatique ouverte |
| Après une distribution automatique | Fermeture puis période d'attente |
| Appui sur le bouton | Ouverture ou fermeture manuelle |
| Erreur caméra | Fermeture de la trappe et signalement de l'erreur |

### Modes de fonctionnement

**Programme principal : `main.py`**

Le programme principal utilise les paramètres définis dans ses constantes de fonctionnement. Dans la version documentée ici, les valeurs sont de 3 secondes d'ouverture et 3 secondes de pause.

**Programme de test : `test_main.py`**

Cette variante permet de tester le comportement avec :

- Ouverture automatique : 3 secondes.
- Pause après fermeture : 30 secondes.
- Distance maximale : 40 cm.
- Confirmation du chat : 2 images.
- Confirmation de l'absence : 3 images.

La pause de 30 secondes permet de vérifier que le distributeur ne s'ouvre pas continuellement lorsque le chat reste devant la caméra.

### Signification des LED

| LED | Signification |
|---|---|
| 🔴 Rouge | Chien détecté, erreur ou alerte |
| 🟡 Jaune | Surveillance, attente ou pause |
| 🟢 Verte | Trappe ouverte |

---

## 🔧 Matériel et câblage

### Liste des composants

| Composant | Rôle |
|---|---|
| Raspberry Pi 5, alimentation et carte microSD | Unité de traitement |
| Caméra Raspberry Pi CSI | Capture des images |
| US-100 | Mesure de distance par ultrasons |
| RTC DS3231 | Horloge temps réel |
| Servomoteur SG90 | Commande de la trappe |
| Buzzer actif SFM-27 | Alertes sonores |
| Transistor NPN et résistance de base | Commande du buzzer si nécessaire |
| LED rouge, jaune et verte | Indication de l'état |
| Résistances pour LED | Limitation du courant |
| Bouton poussoir | Commande manuelle |
| OLED SSD1306 128 × 64 | Affichage des informations |

### Tableau de câblage

Les numéros GPIO correspondent à la numérotation BCM. Les numéros entre parenthèses correspondent aux broches physiques du Raspberry Pi.

| Composant | Connexion Raspberry Pi |
|---|---|
| Caméra CSI | Connecteur caméra CSI |
| US-100 TRIG | GPIO23 — broche physique 16 |
| US-100 ECHO | GPIO24 — broche physique 18 |
| Servo SG90 — signal | GPIO18 — broche physique 12 |
| Buzzer — commande | GPIO22 — broche physique 15 |
| LED rouge | GPIO5 — broche physique 29 |
| LED jaune | GPIO6 — broche physique 31 |
| LED verte | GPIO13 — broche physique 33 |
| Bouton poussoir | GPIO27 — broche physique 13, autre borne vers GND |
| OLED SDA | GPIO2 — broche physique 3 |
| OLED SCL | GPIO3 — broche physique 5 |
| RTC DS3231 | Même bus I²C que l'OLED |

**Adresses I²C attendues :**

| Composant | Adresse |
|---|---|
| OLED SSD1306 | `0x3C` |
| RTC DS3231 | `0x68` |

Vérification :

```bash
sudo i2cdetect -y 1
```

Les adresses `3c` et `68` doivent apparaître si les deux composants sont correctement détectés.

### Branchement du buzzer avec transistor

Le GPIO du Raspberry Pi ne doit pas alimenter directement un buzzer dont le courant dépasse la capacité autorisée du GPIO.

Pour un buzzer actif deux broches commandé par un transistor NPN, le principe est :

```text
                 +5V
                  |
              (+) Buzzer
                  |
              (-) Buzzer
                  |
                  C
GPIO22 ---[R]--- B  Transistor NPN
                  E
                  |
                 GND

Raspberry Pi GND -------- GND alimentation
```

- GPIO22 commande la base du transistor à travers une résistance.
- Le collecteur du transistor commande le côté négatif du buzzer.
- L'émetteur est relié à GND.
- Le côté positif du buzzer est relié à son alimentation adaptée.
- Les masses doivent être communes.

**Attention :**

- La résistance représentée est une résistance de base du transistor, pas une résistance à placer arbitrairement en série avec le buzzer.
- Sa valeur doit être choisie selon le transistor et le courant du buzzer. Une résistance de base de 1 kΩ est un point de départ courant pour une petite charge, à vérifier selon le montage.
- Si le composant est déjà un module buzzer avec circuit de commande intégré, le montage peut être différent.
- Ne branche jamais une tension de 5 V sur une entrée GPIO du Raspberry Pi.
- Ne branche pas directement un buzzer de forte consommation sur une sortie GPIO.

### Précautions électriques

- Les GPIO du Raspberry Pi fonctionnent en logique 3,3 V.
- Le servomoteur doit être alimenté par une alimentation adaptée et séparée si nécessaire.
- La masse de l'alimentation du servo doit être commune avec celle du Raspberry Pi.
- Le US-100 doit être utilisé dans le mode de fonctionnement prévu par le câblage actuel.
- Éteindre le Raspberry Pi avant toute modification du câblage :

```bash
sudo shutdown now
```

Les affectations GPIO sont centralisées dans `utils/config.py`.

---

## 📁 Structure du dépôt

```text
ai-smart-feeder/
│
├── main.py
├── test_main.py
├── test_reel.py
├── test_live.py
├── requirements.txt
├── README.md
│
├── actuators/
│   ├── buzzer.py
│   ├── led.py
│   └── servo.py
│
├── sensors/
│   ├── button.py
│   ├── camera.py
│   ├── distance_sensor.py
│   └── rtc.py
│
├── display/
│   ├── oled.py
│   └── test_i2c.py
│
├── ai/
│   ├── cat_classifier.py
│   └── models/
│       └── yolo26n_ncnn_model/
│
├── utils/
│   ├── config.py
│   ├── decision.py
│   └── logger.py
│
├── tests/
│   ├── test_us100.py
│   ├── test_sg90.py
│   ├── test_leds_bouton.py
│   ├── test_buzzer.py
│   ├── test_oled.py
│   └── test_ds3231.py
│
├── logs/
│   └── feeding_log.csv
│
└── docs/                    # Plateforme de documentation interactive
    ├── index.html           # Page web (ouvrir dans un navigateur)
    └── photos/              # Photos réelles du prototype
        ├── montage.jpg      # Vue d'ensemble avec les repères cliquables
        ├── pi.jpg, cam.jpg, us100.jpg, oled.jpg, led.jpg,
        │   servo.jpg, buz.jpg, btn.jpg, rtc.jpg   # Une photo par composant
        └── g1.jpg ... g4.jpg                      # Galerie du prototype
```

*La structure représente les fichiers prévus dans le dépôt ; certains fichiers peuvent être absents selon la version réellement installée.*

---

## 🚀 Installation

### 1. Préparer le Raspberry Pi

1. Installer Raspberry Pi OS 64 bits.
2. Activer I²C :

```bash
sudo raspi-config
```

Choisir :

`Interface Options` → `I2C` → `Yes`

3. Brancher la caméra CSI.
4. Redémarrer :

```bash
sudo reboot
```

### 2. Installer les paquets système

```bash
sudo apt update

sudo apt install -y \
git \
python3-venv \
python3-pip \
python3-picamera2 \
python3-lgpio \
python3-opencv \
python3-numpy \
i2c-tools
```

### 3. Télécharger le projet

```bash
git clone https://github.com/salma-code-it/ai-smart-feeder.git

cd ai-smart-feeder
```

### 4. Créer l'environnement virtuel

```bash
python3 -m venv --system-site-packages .venv

source .venv/bin/activate
```

### 5. Installer les dépendances Python

```bash
pip install -r requirements.txt
```

L'option `--system-site-packages` permet à l'environnement virtuel d'accéder aux bibliothèques système telles que Picamera2, lgpio et OpenCV installées avec `apt`.

L'installation d'Ultralytics peut être longue, notamment en raison des dépendances de traitement d'images et de PyTorch.

### 6. Vérifier les composants

```bash
python3 test_live.py
```

Ce programme permet de vérifier le fonctionnement des composants et de détecter les erreurs d'initialisation.

---

## ▶️ Lancement

Depuis le dossier racine du projet :

```bash
source .venv/bin/activate

python3 main.py
```

Pour lancer la variante de test :

```bash
python3 test_main.py
```

Pour lancer la variante avec les créneaux de repas et le moteur de décision :

```bash
python3 test_reel.py
```

Pour arrêter un programme :

```text
Ctrl + C
```

Le programme doit fermer la trappe et libérer les ressources matérielles lors de son arrêt normal.

**Important :** lancer les programmes depuis la racine du dépôt, car les chemins du modèle YOLO et des fichiers CSV sont relatifs.

---

## 🧪 Tests

Les composants peuvent être testés individuellement avant de lancer le système complet.

| Script | Composant testé |
|---|---|
| `tests/test_us100.py` | Capteur ultrasonique US-100 |
| `tests/test1.py` | Diagnostic du capteur US-100, si présent |
| `tests/test_camera_distance.py` | Caméra et distance |
| `tests/test_sg90.py` | Servomoteur SG90 |
| `tests/test_leds_bouton.py` | LED et bouton |
| `tests/test_buzzer.py` | Buzzer |
| `tests/test2_buzzer.py` | Autre test du buzzer, si présent |
| `tests/test_oled.py` | Écran OLED |
| `display/test_i2c.py` | Communication I²C |
| `tests/test_ds3231.py` | RTC DS3231 |
| `test_live.py` | Diagnostic global |

Exemple :

```bash
python3 tests/test_sg90.py
```

---

## 🧾 Journalisation

Le système conserve les événements dans :

```text
logs/feeding_log.csv
```

Format :

```csv
timestamp,event,animal,distance_cm,gate_status,details
2026-12-08 15:56:45,FEEDING_STARTED,cat,20,opened_90,Repas numero 1
```

### Signification des colonnes

| Colonne | Description |
|---|---|
| `timestamp` | Date et heure de l'événement |
| `event` | Type d'événement |
| `animal` | Animal détecté |
| `distance_cm` | Distance mesurée |
| `gate_status` | État de la trappe |
| `details` | Informations supplémentaires |

### Événements principaux

| Événement | Signification |
|---|---|
| `SYSTEM_START` | Démarrage |
| `SYSTEM_STOP` | Arrêt |
| `SYSTEM_ERROR` | Erreur générale |
| `CAMERA_ERROR` | Erreur caméra |
| `FEEDING_STARTED` | Début de distribution |
| `DOG_BLOCKED` | Chien détecté, ouverture bloquée |
| `GATE_CLOSED` | Fermeture de la trappe |
| `MANUAL_OPEN` | Ouverture manuelle |
| `MANUAL_CLOSE` | Fermeture manuelle |

Les événements effectivement enregistrés dépendent de la version du programme exécutée.

---

## ⚙️ Paramètres de configuration

### A. Paramètres de décision et de temporisation

Les constantes ci-dessous concernent le programme de test `test_main.py`.

| Variable | Valeur | Rôle |
|---|---:|---|
| `DISTANCE_LIMIT_CM` | 40.0 | Distance maximale autorisant l'ouverture |
| `GATE_OPEN_SECONDS` | 3.0 | Durée d'ouverture automatique |
| `COOLDOWN_SECONDS` | 30.0 | Pause obligatoire après fermeture |
| `CAT_CONFIRM_FRAMES` | 2 | Nombre d'images nécessaires pour confirmer le chat |
| `NO_ANIMAL_CONFIRM_FRAMES` | 3 | Nombre d'images sans animal avant fermeture |
| `LOOP_DELAY` | 0.25 | Pause entre deux cycles de boucle |
| `OLED_REFRESH_SECONDS` | 1.0 | Fréquence d'actualisation de l'écran |
| `DOG_ALERT_INTERVAL` | 4.0 | Intervalle minimal entre les alertes répétées du chien |

**À retenir :** les valeurs de `test_main.py` ne remplacent pas automatiquement celles de `main.py`.

### B. Paramètres matériels de `utils/config.py`

| Variable | Valeur | Fonction |
|---|---:|---|
| `I2C_BUS` | 1 | Bus I²C utilisé |
| `OLED_ADDRESS` | `0x3C` | Adresse OLED |
| `OLED_WIDTH` | 128 | Largeur OLED |
| `OLED_HEIGHT` | 64 | Hauteur OLED |
| `LED_RED_PIN` | 5 | GPIO LED rouge |
| `LED_YELLOW_PIN` | 6 | GPIO LED jaune |
| `LED_GREEN_PIN` | 13 | GPIO LED verte |
| `BUZZER_PIN` | 22 | GPIO buzzer |
| `BUZZER_FREQUENCY` | 2000 | Fréquence sonore configurée |
| `BUTTON_PIN` | 27 | GPIO bouton |
| `SERVO_PIN` | 18 | GPIO servo |
| `SERVO_CLOSED_ANGLE` | 0° | Position fermée |
| `SERVO_OPEN_ANGLE` | 90° | Position ouverte |
| `DISPENSE_DURATION_SEC` | 2.5 | Durée configurée de distribution |
| `US100_TRIG_PIN` | 23 | GPIO TRIG |
| `US100_ECHO_PIN` | 24 | GPIO ECHO |
| `DISTANCE_THRESHOLD_CM` | 20.0 | Seuil défini dans la configuration |
| `CAMERA_WIDTH` | 640 | Largeur de l'image |
| `CAMERA_HEIGHT` | 480 | Hauteur de l'image |
| `MODEL_PATH` | `./ai/models/yolo26n_ncnn_model` | Emplacement du modèle YOLO |
| `AI_CONFIDENCE` | 0.35 | Seuil de confiance |
| `AI_IMAGE_SIZE` | 320 | Taille d'entrée du modèle |
| `LOOP_DELAY_SEC` | 0.2 | Délai de boucle configuré |
| `LOG_FILE` | `logs/feeding_log.csv` | Chemin du journal CSV |

**Attention aux différences :** dans la configuration fournie, `DISTANCE_THRESHOLD_CM` vaut 20 cm, alors que les programmes décrits ici peuvent utiliser directement `DISTANCE_LIMIT_CM = 40.0`. De même, `DISPENSE_DURATION_SEC` et `LOOP_DELAY_SEC` ne sont pas nécessairement utilisés par les programmes qui définissent leurs propres constantes.

Pour éviter les incohérences, il est recommandé d'unifier ces paramètres dans une seule configuration lors d'une prochaine amélioration.

---

## 🩺 Dépannage

| Problème | Vérification |
|---|---|
| Distance US-100 invalide | Vérifier les broches TRIG/ECHO, le mode du capteur et le programme de test |
| OLED non détecté | Activer I²C et exécuter `sudo i2cdetect -y 1` |
| RTC absent | Vérifier l'adresse `0x68` et le bus I²C |
| Caméra non initialisée | Vérifier la nappe CSI et exécuter `rpicam-hello` |
| Erreur `RPi.GPIO` | Utiliser gpiozero et lgpio sur Raspberry Pi 5 |
| Servo qui tremble | Vérifier l'alimentation externe et la masse commune |
| Buzzer silencieux | Vérifier la polarité, le transistor éventuel, la résistance de base et le signal GPIO22 |
| YOLO ne détecte pas le chat | Vérifier le chemin du modèle, l'éclairage et le seuil de confiance |

---

## 🚧 Limites actuelles

- Le système ne mesure pas encore le poids des croquettes.
- Aucun capteur de niveau de nourriture n'est intégré.
- Certaines opérations du buzzer et du servo peuvent bloquer temporairement la boucle.
- La détection dépend de l'éclairage et de l'angle de la caméra.
- Le système ne reconnaît pas individuellement chaque chat.
- Le journal CSV utilise l'horloge système ; le DS3231 fournit l'heure au programme selon son implémentation.

---

## 🔮 Perspectives

| Priorité | Amélioration |
|---|---|
| Court terme | Unifier les paramètres de configuration |
| Court terme | Intégrer les créneaux de repas et le moteur de décision |
| Court terme | Améliorer la gestion des erreurs des capteurs |
| Moyen terme | Ajouter une cellule de charge HX711 |
| Moyen terme | Ajouter un capteur de niveau de croquettes |
| Moyen terme | Rendre les temporisations non bloquantes |
| Moyen terme | Configurer le démarrage automatique avec systemd |
| Long terme | Reconnaissance individuelle des chats |
| Long terme | Tableau de bord de suivi |
| Long terme | Notifications et analyse des habitudes alimentaires |

---

## 📚 Bibliothèques utilisées

| Bibliothèque | Utilisation |
|---|---|
| [Ultralytics](https://github.com/ultralytics/ultralytics) | Chargement et inférence YOLO26n |
| [NCNN](https://github.com/Tencent/ncnn) | Exécution optimisée du modèle |
| [gpiozero](https://gpiozero.readthedocs.io/) | Gestion des GPIO |
| [lgpio](http://abyz.me.uk/lg/) | Gestion GPIO sur Raspberry Pi 5 |
| [Picamera2](https://github.com/raspberrypi/picamera2) | Capture des images |
| [OpenCV](https://opencv.org/) | Traitement des images |
| [NumPy](https://numpy.org/) | Calcul numérique |
| [Pillow](https://python-pillow.org/) | Affichage graphique OLED |
| [smbus2](https://github.com/kplattner/smbus2) | Communication I²C |
| `time`, `datetime`, `csv`, `os`, `argparse`, `statistics` | Bibliothèques standard Python |

---

## 🤝 Crédits

- Modèle YOLO26n pré-entraîné sur le jeu de classes COCO, utilisé pour la détection des chats et des chiens.
- Projet réalisé dans le cadre du module *Introduction aux systèmes embarqués*.
- Assistance par IA : outils d'IA utilisés pour aider à la programmation, au débogage et à la rédaction de la documentation.

**Université Cadi Ayyad — Faculté des Sciences Semlalia — Master Intelligence Artificielle — 2026/2027**
