# Bus I2C (OLED SSD1306 + RTC DS3231)
I2C_BUS = 1
OLED_ADDRESS = 0x3C
OLED_WIDTH = 128
OLED_HEIGHT = 64

# Broches GPIO Actionneurs & Bouton
LED_RED_PIN = 5
LED_YELLOW_PIN = 6
LED_GREEN_PIN = 13
BUZZER_PIN = 22
BUZZER_FREQUENCY = 2000
BUTTON_PIN = 27
SERVO_PIN = 18

# Paramètres Servomoteur SG90 (rotation 90° : 0° <-> 90°)
SERVO_CLOSED_ANGLE = 0
SERVO_OPEN_ANGLE = 90
DISPENSE_DURATION_SEC = 2.5

# Capteur Ultrason US-100 (mode GPIO 3.3V, cavalier retiré, max 20 cm)
US100_TRIG_PIN = 23
US100_ECHO_PIN = 24
DISTANCE_THRESHOLD_CM = 20.0

# Caméra & Modèle IA YOLO
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
MODEL_PATH = "./ai/models/yolo26n_ncnn_model"
AI_CONFIDENCE = 0.35
AI_IMAGE_SIZE = 320

# Planification des repas (heure, minute)
MEAL_TIMES = [(8, 0), (13, 0), (19, 0)]

# Boucle & Journalisation
LOOP_DELAY_SEC = 0.2
LOG_FILE = "logs/feeding_log.csv"