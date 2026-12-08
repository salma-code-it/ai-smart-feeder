from ultralytics import YOLO


class CatClassifier:

    def __init__(self, model_path="./ai/models/yolo26n_ncnn_model", confidence=0.35, image_size=320):
        self.model_path = model_path
        self.confidence = confidence
        self.image_size = image_size
        self.model = None

        print(f"[AI] Loading YOLO NCNN model from {self.model_path}...")
        self.model = YOLO(self.model_path, task="detect")
        print("[AI] YOLO model loaded successfully")

    def predict(self, frame):
        """
        Analyser une image et identifier la présence d'un chat, d'un chien ou de gamelles.
        """
        if self.model is None or frame is None:
            return {
                "animal": "no_animal",
                "confidence": 0.0,
                "cat_detected": False,
                "dog_detected": False,
                "bowls": [],
                "detections": [],
            }

        results = self.model.predict(
            source=frame,
            conf=self.confidence,
            imgsz=self.image_size,
            verbose=False,
        )

        cat_detected = False
        dog_detected = False
        max_conf = 0.0
        bowls = []
        detections = []

        for res in results:
            names = res.names or {}
            if res.boxes is None:
                continue

            for box in res.boxes:
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                label = str(names.get(cls_id, cls_id)).lower()
                coords = [round(float(x), 1) for x in box.xyxy[0].tolist()]

                detections.append({"label": label, "confidence": round(conf, 3), "box": coords})

                # COCO: 15=cat, 16=dog, 45=bowl
                if label == "cat" or cls_id == 15:
                    cat_detected = True
                    max_conf = max(max_conf, conf)
                elif label == "dog" or cls_id == 16:
                    dog_detected = True
                    max_conf = max(max_conf, conf)
                elif label == "bowl" or cls_id == 45:
                    bowls.append({"confidence": round(conf, 3), "box": coords})

        if cat_detected and dog_detected:
            animal = "cat_and_dog"
        elif dog_detected:
            animal = "dog"
        elif cat_detected:
            animal = "cat"
        else:
            animal = "no_animal"

        return {
            "animal": animal,
            "confidence": round(max_conf, 3),
            "cat_detected": cat_detected,
            "dog_detected": dog_detected,
            "bowls": bowls,
            "detections": detections,
        }

    def close(self):
        self.model = None
        print("[AI] Classifier stopped")