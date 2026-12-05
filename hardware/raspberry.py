"""Реализация аппаратного слоя для Raspberry Pi.

Требует:
  - библиотеку RPi.GPIO (управление реле через GPIO);
  - библиотеку smbus2 (чтение датчика влажности по I2C).

Этот модуль НЕ запускается на обычной Unix-системе без GPIO.
Используется только на целевой платформе (Raspberry Pi).
Для разработки и тестирования — hardware/mock.py.
"""
from hardware.base import HumiditySensor, Relay

try:
    import RPi.GPIO as GPIO
except ImportError:
    GPIO = None

try:
    from smbus2 import SMBus
except ImportError:
    SMBus = None


class RaspberryHumiditySensor(HumiditySensor):
    """Датчик влажности SHT31 по I2C.

    Адрес по умолчанию 0x44. Команда 0x2C06 — «single shot, high repeatability».
    Возвращает влажность в процентах (0..100).
    """

    def __init__(self, bus: int = 1, address: int = 0x44):
        if SMBus is None:
            raise RuntimeError(
                "smbus2 not installed. Install with: pip install smbus2"
            )
        self.bus = SMBus(bus)
        self.address = address

    def read(self) -> float:
        # отправляем команду измерения
        self.bus.write_i2c_block_data(self.address, 0x2C, [0x06])
        # ждём ~15 мс (датчик измеряет)
        import time
        time.sleep(0.015)
        # читаем 6 байт: temp_msb, temp_lsb, temp_crc, hum_msb, hum_lsb, hum_crc
        data = self.bus.read_i2c_block_data(self.address, 0x00, 6)
        hum_raw = (data[3] << 8) | data[4]
        humidity = 100.0 * hum_raw / 65535.0
        return round(humidity, 1)


class RaspberryRelay(Relay):
    """Реле на GPIO-пине. Активный уровень — HIGH (меняется параметром active_high)."""

    def __init__(self, pin: int = 17, active_high: bool = True):
        if GPIO is None:
            raise RuntimeError(
                "RPi.GPIO not installed. Run on Raspberry Pi."
            )
        self.pin = pin
        self.active_high = active_high
        self._state = False
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.pin, GPIO.OUT)
        GPIO.output(self.pin, self._level(False))

    def _level(self, on: bool) -> int:
        if self.active_high:
            return GPIO.HIGH if on else GPIO.LOW
        return GPIO.LOW if on else GPIO.HIGH

    def set(self, on: bool) -> None:
        self._state = on
        GPIO.output(self.pin, self._level(on))

    def get(self) -> bool:
        return self._state

    def cleanup(self) -> None:
        GPIO.cleanup(self.pin)
