"""Testes da configuração inicial: o que acontece em cada caminho, sem rede nem nuvem de verdade."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from msmart.cloud import ApiError, CloudError

from ar_midea import pairing, store

DEVICE = SimpleNamespace(ip="192.168.1.50", port=6444, id=123456, version=3, type=pairing.AIR_CONDITIONER)
KEYS = {"token": "aa", "key": "bb"}


class ExplainTest(unittest.TestCase):
    def test_cloud_errors_become_actionable_messages(self) -> None:
        cases = [
            (ApiError("x", code=pairing.WRONG_LOGIN), "setup_err_login", True),
            (ApiError("x", code=pairing.NOT_THE_OWNER), "setup_err_owner", True),
            (ApiError("x", code=pairing.TOO_MANY_TRIES), "setup_err_tries", False),
            (ApiError("system error", code=9999), "setup_err_cloud", False),
            (CloudError("No response from server."), "setup_err_internet", False),
        ]
        for error, key, retry in cases:
            with self.subTest(error=error):
                explained = pairing.explain(error)
                self.assertEqual((explained.key, explained.retry), (key, retry))


class DiscoveryTest(unittest.IsolatedAsyncioTestCase):
    async def test_tries_local_subnets_when_general_broadcast_finds_no_air_conditioner(self) -> None:
        other_device = SimpleNamespace(type=0xDB)
        with (
            mock.patch.object(pairing.Discover, "discover", return_value=[other_device]) as broadcast,
            mock.patch.object(pairing, "local_responders", return_value=[DEVICE.ip]) as local,
            mock.patch.object(pairing.Discover, "discover_single", return_value=DEVICE) as direct,
        ):
            self.assertIs(await pairing.find_device(None), DEVICE)
        broadcast.assert_awaited_once_with(auto_connect=False)
        local.assert_awaited_once_with()
        direct.assert_awaited_once_with(DEVICE.ip, auto_connect=False, timeout=2)


@unittest.skipUnless(sys.platform == "win32", "requer o console do Windows")
class PasswordTest(unittest.TestCase):
    def test_masks_typing_and_erases_a_mask_on_backspace(self) -> None:
        stdin = mock.Mock(isatty=mock.Mock(return_value=True))
        with (
            mock.patch("sys.stdin", stdin),
            mock.patch("msvcrt.getwch", side_effect=["\b", "a", "x", "\b", "à", " ", "\r"]),
            mock.patch("msvcrt.putwch") as echo,
        ):
            self.assertEqual(pairing.read_password("Senha: "), "aà ")
        self.assertEqual("".join(call.args[0] for call in echo.call_args_list), "Senha: **\b \b**\r\n")


class SetupFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cred = Path(folder.name) / "cred.json"
        for target, name, value in (
            (pairing, "CRED_FILE", self.cred),
            (pairing, "CAPS_FILE", Path(folder.name) / "caps.json"),
            (store, "PREFS_FILE", Path(folder.name) / "prefs.json"),
        ):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_setup(self, *, found, typed, keys=None, ip=None) -> int:
        """Roda a configuração com respostas prontas: `found` são os resultados de cada busca do ar,
        `typed` o que a pessoa digita (um EOFError simula fechar a janela) e `keys` o que cada login devolve."""
        self.find = mock.AsyncMock(side_effect=found)
        self.fetch = mock.AsyncMock(side_effect=keys or [])
        with (
            mock.patch.object(pairing, "find_device", self.find),
            mock.patch.object(pairing, "fetch_key", self.fetch),
            mock.patch("builtins.input", side_effect=typed),
            mock.patch.object(pairing, "read_password", return_value="segredo"),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            return pairing.main(ip)

    def test_found_and_signed_in_at_first_try(self) -> None:
        self.assertEqual(self.run_setup(found=[DEVICE], typed=["eu@exemplo.com"], keys=[KEYS]), 0)
        self.assertEqual(store.load(self.cred), {"ip": "192.168.1.50", "port": 6444, "id": 123456, **KEYS})

    def test_asks_for_the_ip_when_not_found_and_rejects_nonsense(self) -> None:
        typed = ["não sei", "192.168.1.50", "eu@exemplo.com"]
        self.assertEqual(self.run_setup(found=[None, DEVICE], typed=typed, keys=[KEYS]), 0)
        self.assertEqual([call.args[0] for call in self.find.call_args_list], [None, "192.168.1.50"])

    def test_enter_searches_the_whole_network_again(self) -> None:
        self.assertEqual(self.run_setup(found=[None, DEVICE], typed=["", "eu@exemplo.com"], keys=[KEYS]), 0)
        self.assertEqual([call.args[0] for call in self.find.call_args_list], [None, None])

    def test_wrong_password_can_be_retried(self) -> None:
        wrong = pairing.PairingError("setup_err_login", retry=True)
        self.assertEqual(self.run_setup(found=[DEVICE], typed=["eu@exemplo.com", "eu@exemplo.com"], keys=[wrong, KEYS]), 0)
        self.assertEqual(self.fetch.call_count, 2)

    def test_gives_up_after_three_wrong_logins_without_saving(self) -> None:
        wrong = pairing.PairingError("setup_err_login", retry=True)
        self.assertEqual(self.run_setup(found=[DEVICE], typed=["a@b.c"] * 3, keys=[wrong] * 3), 1)
        self.assertFalse(self.cred.exists())

    def test_blank_email_counts_as_a_try_and_never_reaches_the_cloud(self) -> None:
        self.assertEqual(self.run_setup(found=[DEVICE], typed=["", "", ""]), 1)
        self.fetch.assert_not_called()

    def test_stops_at_once_when_retrying_cannot_help(self) -> None:
        blocked = pairing.PairingError("setup_err_tries")
        self.assertEqual(self.run_setup(found=[DEVICE], typed=["a@b.c"], keys=[blocked]), 1)
        self.assertEqual(self.fetch.call_count, 1)

    def test_closing_the_window_cancels_without_saving(self) -> None:
        self.assertEqual(self.run_setup(found=[DEVICE], typed=[EOFError()]), 1)
        self.assertEqual(self.run_setup(found=[None], typed=[KeyboardInterrupt()]), 1)
        self.assertFalse(self.cred.exists())

    def test_older_units_need_no_account(self) -> None:
        old = SimpleNamespace(**{**vars(DEVICE), "version": 2})
        self.assertEqual(self.run_setup(found=[old], typed=[]), 0)
        self.assertEqual(store.load(self.cred)["token"], None)
        self.fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
