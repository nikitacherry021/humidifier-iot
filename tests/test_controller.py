"""Тесты логики Controller: гистерезис, режимы, минимальный интервал."""
import pytest

from core.controller import Controller
from hardware.base import HumiditySensor, Relay


class FixedSensor(HumiditySensor):
    """Датчик, который всегда возвращает заданное значение."""

    def __init__(self, value: float):
        self.value = value

    def read(self) -> float:
        return self.value


class RecordingRelay(Relay):
    """Реле, которое запоминает все переключения."""

    def __init__(self):
        self.state = False
        self.events = []

    def set(self, on: bool) -> None:
        if on != self.state:
            self.state = on
            self.events.append(on)

    def get(self) -> bool:
        return self.state


def make_controller(humidity: float) -> Controller:
    return Controller(FixedSensor(humidity), RecordingRelay())


def test_auto_turns_on_below_threshold():
    c = make_controller(40.0)  # ниже on_below=45
    c.on_below = 45.0
    c.off_above = 55.0
    c._tick()
    assert c.relay.get() is True


def test_auto_does_not_turn_on_between_thresholds():
    c = make_controller(50.0)  # между 45 и 55
    c.on_below = 45.0
    c.off_above = 55.0
    c._tick()
    assert c.relay.get() is False


def test_auto_turns_off_above_threshold():
    c = make_controller(60.0)  # выше off_above=55
    c.on_below = 45.0
    c.off_above = 55.0
    # сначала включим реле вручную, чтобы было что выключать
    c.relay.set(True)
    c._tick()
    assert c.relay.get() is False


def test_hysteresis_keeps_state_between_thresholds():
    c = make_controller(45.5)  # чуть выше on_below, но ниже off_above
    c.on_below = 45.0
    c.off_above = 55.0
    c.relay.set(True)  # реле уже включено
    c._tick()
    # гистерезис: не выключаем, потому что не дошли до off_above
    assert c.relay.get() is True


def test_set_mode_on_forces_relay_on():
    c = make_controller(80.0)  # влажность высокая, но режим on важнее
    c.set_mode("on")
    assert c.mode == "on"
    assert c.relay.get() is True


def test_set_mode_off_forces_relay_off():
    c = make_controller(20.0)  # влажность низкая, но режим off важнее
    c.relay.set(True)
    c.set_mode("off")
    assert c.mode == "off"
    assert c.relay.get() is False


def test_set_mode_invalid_raises():
    c = make_controller(50.0)
    with pytest.raises(ValueError):
        c.set_mode("bogus")


def test_set_thresholds_invalid_raises():
    c = make_controller(50.0)
    with pytest.raises(ValueError):
        c.set_thresholds(60.0, 40.0)  # on_below > off_above


def test_min_switch_interval_blocks_rapid_switching():
    c = make_controller(40.0)  # ниже порога → хочется включить
    c.on_below = 45.0
    c.off_above = 55.0
    c._tick()  # включили (last_switch = now)
    assert c.relay.get() is True
    # теперь резко "похолодало" — но интервал не прошёл
    c.sensor.value = 60.0
    c._tick()
    # реле НЕ должно выключиться: MIN_SWITCH_INTERVAL ещё не истёк
    assert c.relay.get() is True
