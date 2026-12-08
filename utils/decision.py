class FeedingDecisionEngine:

    def __init__(self, distance_threshold_cm=20.0):
        self.distance_threshold_cm = distance_threshold_cm

    def evaluate(self, camera_ok, animal, distance_cm, is_meal_time, already_fed):
        """
        Évaluer la situation globale et décider de l'action physique exacte.
        """
        # 1. Panne caméra
        if not camera_ok:
            return {
                "action": "ERROR_CAMERA",
                "should_open": False,
                "led": "red",
                "buzzer": "error",
                "oled_state": "ERR CAMERA",
            }

        # 2. Chien détecté (seul ou avec un chat) -> Blocage immédiat
        if animal in ("dog", "cat_and_dog"):
            return {
                "action": "BLOCK_DOG",
                "should_open": False,
                "led": "red",
                "buzzer": "alert",
                "oled_state": "CHIEN BLOQUE",
            }

        # 3. Panne capteur ultrason US-100
        if distance_cm is None:
            return {
                "action": "ERROR_SENSOR",
                "should_open": False,
                "led": "red",
                "buzzer": "error",
                "oled_state": "ERR US-100",
            }

        # 4. Hors créneau horaire de repas
        if not is_meal_time:
            return {
                "action": "WAIT_SCHEDULE",
                "should_open": False,
                "led": "yellow",
                "buzzer": "none",
                "oled_state": "HORS HORAIRE",
            }

        # 5. Ration déjà servie sur ce créneau
        if already_fed:
            return {
                "action": "ALREADY_FED",
                "should_open": False,
                "led": "yellow",
                "buzzer": "none",
                "oled_state": "REPAS SERVI",
            }

        # 6. Chat détecté pendant l'heure du repas (distance <= 20.0 cm)
        if animal == "cat":
            if distance_cm <= self.distance_threshold_cm:
                return {
                    "action": "DISPENSE",
                    "should_open": True,
                    "led": "green",
                    "buzzer": "success",
                    "oled_state": "DISTRIBUTION",
                }
            return {
                "action": "WAIT_CAT_FAR",
                "should_open": False,
                "led": "yellow",
                "buzzer": "none",
                "oled_state": "CHAT TROP LOIN",
            }

        # 7. Aucun animal détecté pendant l'heure du repas
        return {
            "action": "WAIT_NO_CAT",
            "should_open": False,
            "led": "yellow",
            "buzzer": "none",
            "oled_state": "ATTENTE CHAT",
        }