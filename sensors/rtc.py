from datetime import datetime, timedelta
from smbus2 import SMBus


class RTC:

    ADDRESS = 0x68

    def __init__(self, bus_number=1):
        self.bus = None
        try:
            self.bus = SMBus(bus_number)
            print(f"[DS3231] RTC initialized on I2C bus {bus_number} (0x{self.ADDRESS:02X})")
        except Exception as e:
            print(f"[DS3231 ERROR] Bus I2C inaccessible : {e}")

    @staticmethod
    def bcd_to_decimal(value):
        return ((value >> 4) * 10) + (value & 0x0F)

    @staticmethod
    def decimal_to_bcd(value):
        return ((value // 10) << 4) | (value % 10)

    def get_datetime(self):
        if self.bus is None:
            return datetime.now()
        try:
            data = self.bus.read_i2c_block_data(self.ADDRESS, 0x00, 7)

            second = self.bcd_to_decimal(data[0] & 0x7F)
            minute = self.bcd_to_decimal(data[1] & 0x7F)

            if data[2] & 0x40:
                hour = self.bcd_to_decimal(data[2] & 0x1F)
                if data[2] & 0x20:
                    hour = (hour % 12) + 12
                else:
                    hour = hour % 12
            else:
                hour = self.bcd_to_decimal(data[2] & 0x3F)

            day = self.bcd_to_decimal(data[4] & 0x3F)
            month = self.bcd_to_decimal(data[5] & 0x1F)
            year = 2000 + self.bcd_to_decimal(data[6])

            return datetime(year, month, day, hour, minute, second)
        except Exception as e:
            print(f"[DS3231 ERROR] Lecture impossible : {e}")
            return None

    def set_datetime(self, date_time):
        if self.bus is None:
            return
        try:
            values = [
                self.decimal_to_bcd(date_time.second),
                self.decimal_to_bcd(date_time.minute),
                self.decimal_to_bcd(date_time.hour),
                self.decimal_to_bcd(date_time.isoweekday()),
                self.decimal_to_bcd(date_time.day),
                self.decimal_to_bcd(date_time.month),
                self.decimal_to_bcd(date_time.year % 100),
            ]
            self.bus.write_i2c_block_data(self.ADDRESS, 0x00, values)
            print("[DS3231] Date and time synchronized")
        except Exception as e:
            print(f"[DS3231 ERROR] Ecriture impossible : {e}")

    def get_time_string(self):
        dt = self.get_datetime()
        if dt is None:
            return "RTC ERR"
        return dt.strftime("%H:%M:%S")

    def is_meal_time(self, meal_hour, meal_minute):
        dt = self.get_datetime()
        if dt is None:
            return False
        return dt.hour == meal_hour and dt.minute == meal_minute

    def get_next_meal_string(self, meal_times):
        dt = self.get_datetime()
        if dt is None or not meal_times:
            return "--:--"
        now_minutes = dt.hour * 60 + dt.minute
        sorted_meals = sorted(meal_times)
        for h, m in sorted_meals:
            if h * 60 + m >= now_minutes:
                return f"{h:02d}:{m:02d}"
        first_h, first_m = sorted_meals[0]
        return f"{first_h:02d}:{first_m:02d}"

    def create_test_schedule(self, offsets=(1, 2, 3)):
        now = self.get_datetime() or datetime.now()
        return [((now + timedelta(minutes=m)).hour, (now + timedelta(minutes=m)).minute) for m in offsets]

    def oscillator_stopped(self):
        if self.bus is None:
            return False
        try:
            status = self.bus.read_byte_data(self.ADDRESS, 0x0F)
            return bool(status & 0x80)
        except Exception:
            return True

    def close(self):
        if self.bus is not None:
            try:
                self.bus.close()
            except Exception:
                pass
            self.bus = None
            print("[DS3231] RTC closed")