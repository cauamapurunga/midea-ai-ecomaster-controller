"""Primeira configuração, pelo terminal: acha o ar na rede e busca a chave dele na nuvem do app SmartHome.

A senha é usada uma única vez e não é gravada; fica salvo só o par token/chave do aparelho.
Os textos começam em inglês e acompanham o idioma escolhido no painel (ver i18n.py).
"""

from __future__ import annotations

import asyncio
import getpass
import ipaddress
import sys
from collections.abc import Callable
from contextlib import suppress
from typing import Any

from msmart.cloud import ApiError, CloudError, SmartHomeCloud
from msmart.device import AirConditioner as AC
from msmart.discover import Discover
from msmart.lan import Security

from . import console, store
from .config import CAPS_FILE, CRED_FILE
from .discovery import local_responders
from .i18n import t

AIR_CONDITIONER = 0xAC
LOCAL_KEY_PROTOCOL = 3  # só aparelhos com protocolo V3 exigem token/chave
MAX_LOGIN_TRIES = 3

# Códigos de erro da nuvem da Midea
WRONG_LOGIN = 3102
TOO_MANY_TRIES = 7610
NOT_THE_OWNER = 3201


class PairingError(Exception):
    """Falha com explicação pronta para o usuário: `key` é um texto de i18n.py."""

    def __init__(self, key: str, *, retry: bool = False, **values: Any) -> None:
        super().__init__(key)
        self.key, self.retry, self.values = key, retry, values


def explain(error: CloudError) -> PairingError:
    """Traduz um erro da nuvem da Midea para algo que a pessoa consiga resolver."""
    code = getattr(error, "code", None)
    if code == WRONG_LOGIN:
        return PairingError("setup_err_login", retry=True)
    if code == TOO_MANY_TRIES:
        return PairingError("setup_err_tries")
    if code == NOT_THE_OWNER:
        return PairingError("setup_err_owner", retry=True)
    if isinstance(error, ApiError):
        return PairingError("setup_err_cloud", detail=str(error))
    return PairingError("setup_err_internet")  # sem resposta, DNS, tempo esgotado…


async def _find_device_at_ip(ip: str, *, timeout: float = 5) -> Any:
    try:
        device = await Discover.discover_single(ip, auto_connect=False, timeout=timeout)
    except OSError:
        return None
    return device if device is not None and device.type == AIR_CONDITIONER else None


async def find_device(ip: str | None) -> Any:
    """Procura pelo IP informado ou tenta os broadcasts da rede local."""
    if ip:
        return await _find_device_at_ip(ip)
    with suppress(OSError):
        for device in await Discover.discover(auto_connect=False):
            if device is not None and device.type == AIR_CONDITIONER:
                return device
    # Com várias interfaces, o broadcast geral pode sair com o IP da VPN.
    with suppress(OSError):
        for address in await local_responders():
            if (device := await _find_device_at_ip(address, timeout=2)) is not None:
                return device
    return None


async def fetch_key(device: Any, account: str, password: str, on_signed_in: Callable[[], None]) -> dict[str, str]:
    """Entra na conta SmartHome e devolve o token e a chave locais do aparelho."""
    cloud = SmartHomeCloud(account=account, password=password)
    try:
        await cloud.login()
    except CloudError as error:
        raise explain(error) from error
    on_signed_in()

    refusal: CloudError | None = None
    for endian in ("little", "big"):  # o identificador usado na nuvem varia conforme o modelo
        udpid = Security.udpid(device.id.to_bytes(6, endian)).hex()
        try:
            token, key = await cloud.get_token(udpid, device.id)
        except CloudError as error:
            if refusal is None or getattr(error, "code", None) == NOT_THE_OWNER:
                refusal = error
            continue
        try:
            await AC(ip=device.ip, port=device.port, device_id=device.id).authenticate(token, key)
        except Exception:  # chave do identificador errado: tenta o outro
            continue
        as_hex = lambda value: value if isinstance(value, str) else value.hex()  # noqa: E731
        return {"token": as_hex(token), "key": as_hex(key)}
    raise explain(refusal) if refusal else PairingError("setup_err_key")


def locate(ip: str | None) -> Any:
    """Passo 1: acha o ar, perguntando o IP se a busca automática não encontrar."""
    console.write(t("setup_step_find"), console.STEP)
    while True:
        device = asyncio.run(find_device(ip))
        if device is not None:
            console.write(t("setup_found", ip=device.ip), console.SUCCESS)
            return device
        console.write(t("setup_no_device_at_ip", ip=ip) if ip else t("setup_not_found"), console.WARNING)
        while True:
            typed = input(t("setup_ask_ip")).strip()
            if not typed:
                ip = None  # Enter: procura de novo na rede inteira
                break
            try:
                ip = str(ipaddress.ip_address(typed))
                break
            except ValueError:
                console.write(t("setup_bad_ip"), console.WARNING)


def read_password(prompt: str) -> str:
    if sys.platform != "win32" or sys.stdin is None or not sys.stdin.isatty():
        return getpass.getpass(prompt)

    import msvcrt

    for character in prompt:
        msvcrt.putwch(character)
    password: list[str] = []
    while True:
        character = msvcrt.getwch()
        if character in ("\r", "\n"):
            msvcrt.putwch("\r")
            msvcrt.putwch("\n")
            return "".join(password)
        if character == "\x03":
            raise KeyboardInterrupt
        if character == "\b":
            if password:
                password.pop()
                for erase in "\b \b":
                    msvcrt.putwch(erase)
        else:
            password.append(character)
            msvcrt.putwch("*")


def sign_in(device: Any) -> dict[str, str] | None:
    """Passos 2 e 3: pede a conta e busca a chave. Devolve None se não deu certo."""
    print()
    console.write(t("setup_step_login"), console.STEP)
    print(t("setup_login_note"))
    for tries_left in range(MAX_LOGIN_TRIES - 1, -1, -1):
        account = input(t("setup_email")).strip()
        password = read_password(t("setup_password")) if account else ""
        try:
            if not account or not password:
                raise PairingError("setup_required", retry=True)
            print(t("setup_signing_in"))
            return asyncio.run(fetch_key(device, account, password, lambda: console.write("\n" + t("setup_step_key"), console.STEP)))
        except PairingError as error:
            console.write(t(error.key, **error.values), console.ERROR)
            if not error.retry or not tries_left:
                return None
            console.write(t("setup_try_again", left=tries_left), console.WARNING)
    return None


def main(ip: str | None = None) -> int:
    console.write(t("setup_title"), console.TITLE)
    print()
    try:
        device = locate(ip)
        credentials = {"ip": device.ip, "port": device.port, "id": device.id, "token": None, "key": None}
        if (device.version or LOCAL_KEY_PROTOCOL) >= LOCAL_KEY_PROTOCOL:
            keys = sign_in(device)
            if keys is None:
                console.write("\n" + t("setup_gave_up"), console.ERROR)
                return 1
            credentials.update(keys)
    except (EOFError, KeyboardInterrupt):  # janela fechada ou Ctrl+C
        console.write("\n" + t("setup_cancelled"), console.WARNING)
        return 1
    store.save(CRED_FILE, credentials)
    CAPS_FILE.unlink(missing_ok=True)  # outro aparelho pode ter capacidades diferentes
    console.write("\n" + t("setup_done", ip=credentials["ip"]), console.SUCCESS)
    return 0
