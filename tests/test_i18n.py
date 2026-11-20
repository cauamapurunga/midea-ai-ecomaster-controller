"""Testes dos textos: os idiomas do menu da bandeja e os do painel precisam ser os mesmos."""

import re
import unittest
from pathlib import Path
from unittest import mock

from ar_midea import i18n

WEB_TEXTS = Path(__file__).resolve().parent.parent / "ar_midea" / "web" / "i18n.js"


class LanguagesTest(unittest.TestCase):
    def test_defaults_to_english_and_respects_a_saved_language(self) -> None:
        for preference, expected in ((None, "en"), ("pt-BR", "pt-BR")):
            with self.subTest(preference=preference), mock.patch.object(i18n.store, "pref", return_value=preference):
                self.assertEqual(i18n.language(), expected)

    def test_resolves_to_the_closest_language(self) -> None:
        self.assertEqual(i18n.resolve("pt-BR"), "pt-BR")
        self.assertEqual(i18n.resolve("pt_PT"), "pt-BR")
        self.assertEqual(i18n.resolve("zh-CN"), "zh")
        self.assertEqual(i18n.resolve("klingon"), "en")
        self.assertEqual(i18n.resolve(None), "en")

    def test_every_language_has_the_menu_texts(self) -> None:
        menu_keys = {"open", "turn_on", "turn_off", "startup", "quit", "off", "room", "off_in", "shortcut"}
        for code, texts in i18n.TEXTS.items():
            with self.subTest(language=code):
                self.assertLessEqual(menu_keys, texts.keys())
                self.assertIn("{time}", texts["off_in"])

    def test_tray_and_panel_offer_the_same_languages(self) -> None:
        source = WEB_TEXTS.read_text(encoding="utf-8")
        block = source[source.index("const LANGUAGES = {"):source.index("};", source.index("const LANGUAGES = {"))]
        panel_codes = set(re.findall(r'"?([A-Za-z-]+)"?: "', block))
        self.assertEqual(panel_codes, set(i18n.TEXTS))


if __name__ == "__main__":
    unittest.main()
