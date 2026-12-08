import time
from picamera2 import Picamera2


class CameraSensor:

    def __init__(self, width=640, height=480):
        self.width = width
        self.height = height
        self.picam2 = None

        print("[CAMERA] Initializing camera...")
        try:
            self.picam2 = Picamera2()
            cam_config = self.picam2.create_preview_configuration(
                main={"size": (self.width, self.height), "format": "RGB888"}
            )
            self.picam2.configure(cam_config)
            self.picam2.start()
            time.sleep(1.0)
            print("[CAMERA] Camera initialized successfully")
        except Exception as e:
            print(f"[CAMERA ERROR] Echec d'initialisation : {e}")
            self.picam2 = None

    def capture_frame(self):
        """
        Capturer une image NumPy RGB (640x480) ou None en cas d'erreur.
        """
        if self.picam2 is None:
            return None
        try:
            return self.picam2.capture_array()
        except Exception as e:
            print(f"[CAMERA ERROR] Capture impossible : {e}")
            return None

    def close(self):
        if self.picam2 is not None:
            try:
                self.picam2.stop()
                self.picam2.close()
            except Exception:
                pass
            self.picam2 = None
            print("[CAMERA] Camera stopped")