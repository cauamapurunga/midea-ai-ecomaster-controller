"""Testes da tradução dos comandos do widget para o aparelho (sem tocar na rede)."""

import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from msmart.device import AirConditioner as AC

from ar_midea import store
from ar_midea.aircon import AirCon, stage


class StageTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patcher = mock.patch.object(store, "PREFS_FILE", Path(folder.name) / "prefs.json")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.dev = SimpleNamespace()

    def test_maps_enums_flags_and_numbers(self) -> None:
        stage(self.dev, {"mode": "DRY", "swing": "VERTICAL", "v_angle": "POS_2", "rate": "LEVEL_3",
                         "power": True, "ieco": 1, "turbo": False, "target": "21", "fan": "HIGH"})
        self.assertEqual(self.dev.operational_mode, AC.OperationalMode.DRY)
        self.assertEqual(self.dev.swing_mode, AC.SwingMode.VERTICAL)
        self.assertEqual(self.dev.vertical_swing_angle, AC.SwingAngle.POS_2)
        self.assertEqual(self.dev.rate_select, AC.RateSelect.LEVEL_3)
        self.assertIs(self.dev.power_state, True)
        self.assertIs(self.dev.ieco, True)
        self.assertIs(self.dev.turbo, False)
        self.assertEqual(self.dev.target_temperature, 21.0)
        self.assertEqual(self.dev.fan_speed, AC.FanSpeed.HIGH)

    def test_fan_percentage_is_clamped(self) -> None:
        stage(self.dev, {"fan": 250})
        self.assertEqual(self.dev.fan_speed, 100)
        stage(self.dev, {"fan": 0})
        self.assertEqual(self.dev.fan_speed, 1)

    def test_rejects_unknown_field_and_bad_value(self) -> None:
        with self.assertRaises(ValueError):
            stage(self.dev, {"explodir": True})
        with self.assertRaises(ValueError):
            stage(self.dev, {"mode": "SAUNA"})
        with self.assertRaises(ValueError):
            stage(self.dev, {"fan": "FURACAO"})

    def test_beep_preference_decides_the_command_beep(self) -> None:
        stage(self.dev, {"beep": True})
        self.assertIs(self.dev._sound, True)
        stage(self.dev, {})  # a preferência fica salva para os próximos comandos
        self.assertIs(self.dev._sound, True)
        stage(self.dev, {"beep": False})
        self.assertIs(self.dev._sound, False)

    def test_timer_is_scheduled_cancelled_and_cleared_by_power_off(self) -> None:
        self.assertEqual(AirCon.timer_minutes(), 0)
        stage(self.dev, {"timer": 90})
        self.assertEqual(AirCon.timer_minutes(), 90)
        self.assertAlmostEqual(store.pref("off_at"), time.time() + 90 * 60, delta=5)
        stage(self.dev, {"timer": 0})
        self.assertEqual(AirCon.timer_minutes(), 0)
        stage(self.dev, {"timer": 30})
        stage(self.dev, {"power": False})
        self.assertIsNone(store.pref("off_at"))

    def test_overdue_timer_still_counts_as_one_minute(self) -> None:
        store.set_pref("off_at", time.time() - 20)
        self.assertEqual(AirCon.timer_minutes(), 1)


if __name__ == "__main__":
    unittest.main()
