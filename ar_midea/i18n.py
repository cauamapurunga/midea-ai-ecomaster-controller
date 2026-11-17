"""Textos do menu e do ícone da bandeja em cada idioma.

Os códigos de idioma são os mesmos de web/i18n.js (textos do painel).
"""

from __future__ import annotations

import ctypes
import locale

from . import store

FALLBACK = "en"

TEXTS: dict[str, dict[str, str]] = {
    "pt-BR": {
        "open": "Abrir controle", "turn_on": "Ligar o ar", "turn_off": "Desligar o ar",
        "startup": "Iniciar com o Windows", "quit": "Sair",
        "off": "desligado", "room": "ambiente", "off_in": "desliga em {time}",
        "shortcut": "Controle do ar-condicionado Midea",
        "setup_title": "Ar Midea · configuração inicial",
        "setup_step_find": "[1/3] Procurando o ar-condicionado na rede…",
        "setup_found": "      Encontrado em {ip}",
        "setup_not_found": "      Não achei o ar sozinho (é comum com VPN ligada ou com repetidor de Wi-Fi).",
        "setup_no_device_at_ip": "      Nenhum ar Midea respondeu em {ip}. Confira se ele está na tomada e no mesmo Wi-Fi.",
        "setup_ask_ip": "      Digite o IP do ar (aparece no roteador), ou só Enter para procurar de novo: ",
        "setup_bad_ip": "      Isso não parece um IP. Exemplo: 192.168.1.50",
        "setup_step_login": "[2/3] Conta do app SmartHome (a senha é usada só agora e não fica guardada)",
        "setup_login_note": "      Quem entra no app pelo Google ou Apple precisa antes criar uma senha nele.",
        "setup_email": "      E-mail: ",
        "setup_password": "      Senha (não aparece enquanto você digita): ",
        "setup_required": "      E-mail e senha são obrigatórios.",
        "setup_signing_in": "      Entrando…",
        "setup_step_key": "[3/3] Pegando a chave do aparelho…",
        "setup_try_again": "      Vamos de novo (tentativas restantes: {left}).",
        "setup_err_login": "      E-mail ou senha incorretos.",
        "setup_err_tries": "      A Midea bloqueou novas tentativas por alguns minutos. Espere uns 5 minutos e tente de novo.",
        "setup_err_owner": "      Esta conta não é a dona deste ar no SmartHome. Use a conta em que ele foi cadastrado.",
        "setup_err_internet": "      Não consegui falar com a nuvem da Midea. Confira a internet e tente de novo.",
        "setup_err_key": "      O ar recusou a chave recebida. Tire-o da tomada por 10 segundos, ligue de novo e repita.",
        "setup_err_cloud": "      A nuvem da Midea respondeu com um erro: {detail}",
        "setup_gave_up": "Não deu para configurar agora. É só rodar o instalador de novo quando quiser.",
        "setup_cancelled": "Configuração cancelada. Nada foi alterado.",
        "setup_done": "Pronto! O ar em {ip} está configurado.",
        "port_busy": "Outro programa está usando a porta {port}, então o Ar Midea não consegue abrir.\n\n"
                     "Feche esse programa (por exemplo um \"python -m http.server {port}\") e abra o Ar Midea de novo.",
        "not_configured": "O ar ainda não foi configurado.\n\nAbra um terminal e rode:\n\n"
                          "    ar-midea configurar",
        "opened": "Ar Midea aberto na bandeja, ao lado do relógio.",
        "shortcut_created": "Atalho criado: {path}",
    },
    "en": {
        "open": "Open control", "turn_on": "Turn the AC on", "turn_off": "Turn the AC off",
        "startup": "Start with Windows", "quit": "Quit",
        "off": "off", "room": "room", "off_in": "off in {time}",
        "shortcut": "Midea air conditioner control",
        "setup_title": "Ar Midea · first-time setup",
        "setup_step_find": "[1/3] Looking for the air conditioner on your network…",
        "setup_found": "      Found at {ip}",
        "setup_not_found": "      Could not find it automatically (common with a VPN on or a Wi-Fi repeater).",
        "setup_no_device_at_ip": "      No Midea air conditioner answered at {ip}. Check that it is plugged in and on the same Wi-Fi.",
        "setup_ask_ip": "      Type the unit's IP address (your router lists it), or just Enter to search again: ",
        "setup_bad_ip": "      That does not look like an IP address. Example: 192.168.1.50",
        "setup_step_login": "[2/3] SmartHome app account (the password is used once and never stored)",
        "setup_login_note": "      If you sign in to the app with Google or Apple, create a password in the app first.",
        "setup_email": "      E-mail: ",
        "setup_password": "      Password (hidden while you type): ",
        "setup_required": "      E-mail and password are required.",
        "setup_signing_in": "      Signing in…",
        "setup_step_key": "[3/3] Getting the unit's key…",
        "setup_try_again": "      Let's try again (attempts left: {left}).",
        "setup_err_login": "      Wrong e-mail or password.",
        "setup_err_tries": "      Midea blocked new attempts for a few minutes. Wait about 5 minutes and try again.",
        "setup_err_owner": "      This account does not own this unit in SmartHome. Use the account it was registered with.",
        "setup_err_internet": "      Could not reach the Midea cloud. Check your internet connection and try again.",
        "setup_err_key": "      The unit rejected the key. Unplug it for 10 seconds, plug it back in and try again.",
        "setup_err_cloud": "      The Midea cloud answered with an error: {detail}",
        "setup_gave_up": "Setup could not be completed now. Just run the installer again whenever you like.",
        "setup_cancelled": "Setup cancelled. Nothing was changed.",
        "setup_done": "Done! The air conditioner at {ip} is set up.",
        "port_busy": "Another program is using port {port}, so Ar Midea cannot start.\n\n"
                     "Close that program (for example a \"python -m http.server {port}\") and open Ar Midea again.",
        "not_configured": "The air conditioner is not set up yet.\n\nOpen a terminal and run:\n\n"
                          "    ar-midea configurar",
        "opened": "Ar Midea is open in the system tray, next to the clock.",
        "shortcut_created": "Shortcut created: {path}",
    },
    "es": {
        "open": "Abrir control", "turn_on": "Encender el aire", "turn_off": "Apagar el aire",
        "startup": "Iniciar con Windows", "quit": "Salir",
        "off": "apagado", "room": "ambiente", "off_in": "se apaga en {time}",
        "shortcut": "Control del aire acondicionado Midea",
        "setup_title": "Ar Midea · configuración inicial",
        "setup_step_find": "[1/3] Buscando el aire acondicionado en la red…",
        "setup_found": "      Encontrado en {ip}",
        "setup_not_found": "      No lo encontré automáticamente (es habitual con una VPN activa o un repetidor Wi-Fi).",
        "setup_no_device_at_ip": "      Ningún aire Midea respondió en {ip}. Comprueba que esté enchufado y en la misma Wi-Fi.",
        "setup_ask_ip": "      Escribe la IP del aire (aparece en el router), o solo Enter para buscar de nuevo: ",
        "setup_bad_ip": "      Eso no parece una IP. Ejemplo: 192.168.1.50",
        "setup_step_login": "[2/3] Cuenta de la app SmartHome (la contraseña se usa solo ahora y no se guarda)",
        "setup_login_note": "      Si entras en la app con Google o Apple, primero crea una contraseña en ella.",
        "setup_email": "      Correo: ",
        "setup_password": "      Contraseña (no se ve mientras escribes): ",
        "setup_required": "      El correo y la contraseña son obligatorios.",
        "setup_signing_in": "      Entrando…",
        "setup_step_key": "[3/3] Obteniendo la clave del equipo…",
        "setup_try_again": "      Probemos de nuevo (intentos restantes: {left}).",
        "setup_err_login": "      Correo o contraseña incorrectos.",
        "setup_err_tries": "      Midea bloqueó nuevos intentos durante unos minutos. Espera unos 5 minutos y vuelve a intentarlo.",
        "setup_err_owner": "      Esta cuenta no es la dueña de este aire en SmartHome. Usa la cuenta en la que se registró.",
        "setup_err_internet": "      No pude conectar con la nube de Midea. Revisa internet y vuelve a intentarlo.",
        "setup_err_key": "      El aire rechazó la clave. Desenchúfalo 10 segundos, vuelve a enchufarlo y repite.",
        "setup_err_cloud": "      La nube de Midea respondió con un error: {detail}",
        "setup_gave_up": "No se pudo configurar ahora. Ejecuta el instalador de nuevo cuando quieras.",
        "setup_cancelled": "Configuración cancelada. No se cambió nada.",
        "setup_done": "¡Listo! El aire en {ip} está configurado.",
    },
    "fr": {
        "open": "Ouvrir le contrôle", "turn_on": "Allumer la clim", "turn_off": "Éteindre la clim",
        "startup": "Démarrer avec Windows", "quit": "Quitter",
        "off": "éteint", "room": "pièce", "off_in": "arrêt dans {time}",
        "shortcut": "Contrôle du climatiseur Midea",
        "setup_title": "Ar Midea · configuration initiale",
        "setup_step_find": "[1/3] Recherche du climatiseur sur le réseau…",
        "setup_found": "      Trouvé à l'adresse {ip}",
        "setup_not_found": "      Introuvable automatiquement (fréquent avec un VPN actif ou un répéteur Wi-Fi).",
        "setup_no_device_at_ip": "      Aucun climatiseur Midea n'a répondu à {ip}. Vérifiez qu'il est branché et sur le même Wi-Fi.",
        "setup_ask_ip": "      Saisissez l'adresse IP du climatiseur (visible dans le routeur), ou Entrée pour relancer la recherche : ",
        "setup_bad_ip": "      Cela ne ressemble pas à une adresse IP. Exemple : 192.168.1.50",
        "setup_step_login": "[2/3] Compte de l'appli SmartHome (le mot de passe sert une seule fois et n'est pas conservé)",
        "setup_login_note": "      Si vous vous connectez à l'appli avec Google ou Apple, créez d'abord un mot de passe dans l'appli.",
        "setup_email": "      E-mail : ",
        "setup_password": "      Mot de passe (masqué pendant la saisie) : ",
        "setup_required": "      L'e-mail et le mot de passe sont obligatoires.",
        "setup_signing_in": "      Connexion…",
        "setup_step_key": "[3/3] Récupération de la clé de l'appareil…",
        "setup_try_again": "      Réessayons (tentatives restantes : {left}).",
        "setup_err_login": "      E-mail ou mot de passe incorrect.",
        "setup_err_tries": "      Midea a bloqué les nouvelles tentatives pendant quelques minutes. Attendez environ 5 minutes puis réessayez.",
        "setup_err_owner": "      Ce compte n'est pas propriétaire de ce climatiseur dans SmartHome. Utilisez le compte où il a été enregistré.",
        "setup_err_internet": "      Impossible de joindre le cloud Midea. Vérifiez la connexion internet puis réessayez.",
        "setup_err_key": "      Le climatiseur a refusé la clé. Débranchez-le 10 secondes, rebranchez-le puis recommencez.",
        "setup_err_cloud": "      Le cloud Midea a répondu par une erreur : {detail}",
        "setup_gave_up": "La configuration n'a pas pu aboutir. Relancez l'installateur quand vous voulez.",
        "setup_cancelled": "Configuration annulée. Rien n'a été modifié.",
        "setup_done": "C'est prêt ! Le climatiseur à l'adresse {ip} est configuré.",
    },
    "de": {
        "open": "Steuerung öffnen", "turn_on": "Klimaanlage einschalten", "turn_off": "Klimaanlage ausschalten",
        "startup": "Mit Windows starten", "quit": "Beenden",
        "off": "aus", "room": "Raum", "off_in": "aus in {time}",
        "shortcut": "Steuerung der Midea-Klimaanlage",
        "setup_title": "Ar Midea · Ersteinrichtung",
        "setup_step_find": "[1/3] Suche die Klimaanlage im Netzwerk…",
        "setup_found": "      Gefunden unter {ip}",
        "setup_not_found": "      Nicht automatisch gefunden (häufig bei aktivem VPN oder WLAN-Repeater).",
        "setup_no_device_at_ip": "      Unter {ip} hat keine Midea-Klimaanlage geantwortet. Ist sie eingesteckt und im selben WLAN?",
        "setup_ask_ip": "      IP-Adresse der Klimaanlage eingeben (steht im Router), oder nur Enter für eine neue Suche: ",
        "setup_bad_ip": "      Das sieht nicht nach einer IP-Adresse aus. Beispiel: 192.168.1.50",
        "setup_step_login": "[2/3] Konto der SmartHome-App (das Passwort wird nur jetzt benutzt und nicht gespeichert)",
        "setup_login_note": "      Wer sich in der App mit Google oder Apple anmeldet, muss dort zuerst ein Passwort anlegen.",
        "setup_email": "      E-Mail: ",
        "setup_password": "      Passwort (bleibt beim Tippen unsichtbar): ",
        "setup_required": "      E-Mail und Passwort sind erforderlich.",
        "setup_signing_in": "      Anmeldung…",
        "setup_step_key": "[3/3] Hole den Schlüssel des Geräts…",
        "setup_try_again": "      Noch einmal (verbleibende Versuche: {left}).",
        "setup_err_login": "      E-Mail oder Passwort falsch.",
        "setup_err_tries": "      Midea hat weitere Versuche für einige Minuten gesperrt. Etwa 5 Minuten warten und erneut versuchen.",
        "setup_err_owner": "      Dieses Konto ist in SmartHome nicht der Besitzer dieser Klimaanlage. Bitte das Konto verwenden, mit dem sie registriert wurde.",
        "setup_err_internet": "      Die Midea-Cloud ist nicht erreichbar. Internetverbindung prüfen und erneut versuchen.",
        "setup_err_key": "      Die Klimaanlage hat den Schlüssel abgelehnt. 10 Sekunden vom Strom trennen, wieder einstecken und wiederholen.",
        "setup_err_cloud": "      Die Midea-Cloud hat mit einem Fehler geantwortet: {detail}",
        "setup_gave_up": "Die Einrichtung konnte jetzt nicht abgeschlossen werden. Den Installer einfach später erneut starten.",
        "setup_cancelled": "Einrichtung abgebrochen. Es wurde nichts geändert.",
        "setup_done": "Fertig! Die Klimaanlage unter {ip} ist eingerichtet.",
    },
    "it": {
        "open": "Apri controllo", "turn_on": "Accendi il condizionatore", "turn_off": "Spegni il condizionatore",
        "startup": "Avvia con Windows", "quit": "Esci",
        "off": "spento", "room": "ambiente", "off_in": "si spegne tra {time}",
        "shortcut": "Controllo del condizionatore Midea",
        "setup_title": "Ar Midea · configurazione iniziale",
        "setup_step_find": "[1/3] Ricerca del condizionatore nella rete…",
        "setup_found": "      Trovato all'indirizzo {ip}",
        "setup_not_found": "      Non trovato automaticamente (capita spesso con una VPN attiva o un ripetitore Wi-Fi).",
        "setup_no_device_at_ip": "      Nessun condizionatore Midea ha risposto a {ip}. Controlla che sia collegato e sulla stessa Wi-Fi.",
        "setup_ask_ip": "      Scrivi l'indirizzo IP del condizionatore (lo trovi nel router), oppure solo Invio per cercare di nuovo: ",
        "setup_bad_ip": "      Non sembra un indirizzo IP. Esempio: 192.168.1.50",
        "setup_step_login": "[2/3] Account dell'app SmartHome (la password si usa solo adesso e non viene salvata)",
        "setup_login_note": "      Se accedi all'app con Google o Apple, crea prima una password nell'app.",
        "setup_email": "      E-mail: ",
        "setup_password": "      Password (non si vede mentre scrivi): ",
        "setup_required": "      E-mail e password sono obbligatorie.",
        "setup_signing_in": "      Accesso…",
        "setup_step_key": "[3/3] Recupero della chiave dell'unità…",
        "setup_try_again": "      Riproviamo (tentativi rimasti: {left}).",
        "setup_err_login": "      E-mail o password errate.",
        "setup_err_tries": "      Midea ha bloccato nuovi tentativi per qualche minuto. Aspetta circa 5 minuti e riprova.",
        "setup_err_owner": "      Questo account non è il proprietario di questo condizionatore in SmartHome. Usa l'account con cui è stato registrato.",
        "setup_err_internet": "      Impossibile raggiungere il cloud Midea. Controlla la connessione internet e riprova.",
        "setup_err_key": "      Il condizionatore ha rifiutato la chiave. Staccalo dalla corrente per 10 secondi, ricollegalo e ripeti.",
        "setup_err_cloud": "      Il cloud Midea ha risposto con un errore: {detail}",
        "setup_gave_up": "Non è stato possibile completare la configurazione. Riavvia l'installazione quando vuoi.",
        "setup_cancelled": "Configurazione annullata. Non è stato modificato nulla.",
        "setup_done": "Fatto! Il condizionatore all'indirizzo {ip} è configurato.",
    },
    "ja": {
        "open": "コントロールを開く", "turn_on": "エアコンをつける", "turn_off": "エアコンを消す",
        "startup": "Windows と同時に起動", "quit": "終了",
        "off": "オフ", "room": "室温", "off_in": "{time}後にオフ",
        "shortcut": "Midea エアコンのコントロール",
    },
    "zh": {
        "open": "打开控制面板", "turn_on": "开空调", "turn_off": "关空调",
        "startup": "随 Windows 启动", "quit": "退出",
        "off": "已关机", "room": "室温", "off_in": "{time}后关机",
        "shortcut": "Midea 空调控制",
    },
}


def resolve(wanted: str | None) -> str:
    """Idioma disponível mais próximo do pedido ("pt" -> "pt-BR", "zh_CN" -> "zh")."""
    asked = (wanted or "").replace("_", "-").lower()
    for code in TEXTS:
        if code.lower() == asked:
            return code
    for code in TEXTS:
        if asked and code.lower().split("-")[0] == asked.split("-")[0]:
            return code
    return FALLBACK


def system_language() -> str | None:
    try:
        return locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage())
    except AttributeError:  # fora do Windows
        return locale.getlocale()[0]


def language() -> str:
    """O idioma escolhido no painel ou, se nenhum, o do Windows."""
    return resolve(store.pref("lang") or system_language())


def t(key: str, **values: object) -> str:
    text = TEXTS[language()].get(key) or TEXTS[FALLBACK][key]
    return text.format(**values)
