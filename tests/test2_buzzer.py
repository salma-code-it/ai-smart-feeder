
from gpiozero import Device, PWMOutputDevice
from gpiozero.pins.lgpio import LGPIOFactory
from time import sleep

Device.pin_factory = LGPIOFactory()

buzzer = PWMOutputDevice(
    pin=22,
    active_high=True,
    initial_value=0,
    frequency=4000
)

try:
    print("TEST : BUZZER 4000 Hz")
    buzzer.value = 0.5
    sleep(3)

    buzzer.value = 0
    sleep(1)

    print("TEST : BUZZER 2000 Hz")
    buzzer.frequency = 2000
    buzzer.value = 0.5
    sleep(3)

finally:
    buzzer.value = 0
    buzzer.close()
    print("TEST TERMINE")
