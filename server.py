import os
import re
import json
import shutil
import subprocess
import tempfile
import socket
import base64
import struct
import urllib.request
import urllib.parse


# ==================================================
# CHEMINS
# ==================================================

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
CHROMIUM_PROFILE = os.path.join(BASE_DIR, "chromium-profile")

SERVICE_SOURCE = os.path.join(BASE_DIR, "player.service")
SERVICE_TARGET = os.path.expanduser(
    "~/.config/systemd/user/player.service"
)

DEFAULT_CONFIG = {
    "url": "",
    "show_device_info": False,
    "audio_output": "hw:1,0"
}


# ==================================================
# CONFIGURATION
# ==================================================

def load_config():

    config = DEFAULT_CONFIG.copy()

    if os.path.isfile(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)

        if isinstance(saved, dict):
            config.update(saved)

    if isinstance(config.get("url"), str) and config["url"].strip():
        config["url"] = normalize_player_url(config["url"])

    return config


def save_config(config):

    if not isinstance(config, dict):
        raise ValueError("Configuration invalide")

    current = load_config()
    current.update(config)

    audio_output = current.get("audio_output", "hw:1,0")

    if not isinstance(audio_output, str):
        raise ValueError("Sortie audio invalide")

    if not re.fullmatch(r"(?:hw:\d+,\d+|hw:CARD=[A-Za-z0-9_-]+,DEV=\d+)", audio_output):
        raise ValueError("Format audio attendu : hw:X,Y ou hw:CARD=nom,DEV=Z")

    current["audio_output"] = audio_output

    fd, temporary_file = tempfile.mkstemp(
        prefix="config_",
        suffix=".json",
        dir=BASE_DIR
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=4, ensure_ascii=False)
            f.write("\n")

        os.replace(temporary_file, CONFIG_FILE)

    except Exception:
        if os.path.exists(temporary_file):
            os.remove(temporary_file)
        raise


# ==================================================
# COMMANDES SYSTEMD
# ==================================================

def systemctl(*args):

    return subprocess.run(
        ["systemctl", "--user", *args],
        capture_output=True,
        text=True
    )


# ==================================================
# NETTOYAGE CACHE CHROMIUM
# ==================================================

def clear_chromium_cache():

    print("NETTOYAGE CACHE PLAYER DEMANDE")

    cache_paths = [
        os.path.join(CHROMIUM_PROFILE, "Default", "Cache"),
        os.path.join(CHROMIUM_PROFILE, "Default", "Code Cache"),
        os.path.join(CHROMIUM_PROFILE, "Default", "GPUCache"),
        os.path.join(CHROMIUM_PROFILE, "Default", "Local Storage")
    ]

    deleted = []

    for path in cache_paths:
        if os.path.exists(path):
            shutil.rmtree(path, ignore_errors=True)
            deleted.append(path)

    print("SUPPRIME :", deleted)

    return {
        "success": True,
        "status": "ok",
        "deleted": deleted
    }


# ==================================================
# DEMARRAGE / ARRET / REDÉMARRAGE
# ==================================================

def restart_player():

    print("REDÉMARRAGE PLAYER DEMANDE")

    result = systemctl("restart", "player.service")

    return {
        "success": result.returncode == 0,
        "status": "restart" if result.returncode == 0 else "error",
        "message": result.stderr.strip()
    }


def start_player():

    print("DÉMARRAGE PLAYER DEMANDE")

    result = systemctl("start", "player.service")

    return {
        "success": result.returncode == 0,
        "status": "start" if result.returncode == 0 else "error",
        "message": result.stderr.strip()
    }


def stop_player():

    print("ARRÊT PLAYER DEMANDE")

    result = systemctl("stop", "player.service")

    return {
        "success": result.returncode == 0,
        "status": "stop" if result.returncode == 0 else "error",
        "message": result.stderr.strip()
    }


# ==================================================
# ETAT DU SERVICE
# ==================================================

def get_service_status():

    if not os.path.isfile(SERVICE_TARGET):
        return {
            "success": True,
            "installed": False,
            "active": False,
            "status": "not_installed"
        }

    result = systemctl("is-active", "player.service")
    status = result.stdout.strip()

    if status == "active":
        return {
            "success": True,
            "installed": True,
            "active": True,
            "status": "active"
        }

    return {
        "success": True,
        "installed": True,
        "active": False,
        "status": "inactive"
    }


# ==================================================
# INSTALLATION DU SERVICE
# ==================================================

def install_service():

    print("INSTALLATION SERVICE PLAYER DEMANDEE")

    if not os.path.isfile(SERVICE_SOURCE):
        return {
            "success": False,
            "status": "source_not_found"
        }

    start_script = os.path.join(BASE_DIR, "start-player.sh")

    if not os.path.isfile(start_script):
        return {
            "success": False,
            "status": "start_script_not_found"
        }

    result = subprocess.run(["chmod", "+x", start_script])

    if result.returncode != 0:
        return {
            "success": False,
            "status": "chmod_failed"
        }

    os.makedirs(os.path.dirname(SERVICE_TARGET), exist_ok=True)

    try:
        shutil.copy2(SERVICE_SOURCE, SERVICE_TARGET)
    except OSError as error:
        return {
            "success": False,
            "status": "copy_failed",
            "message": str(error)
        }

    result = systemctl("daemon-reload")

    if result.returncode != 0:
        return {
            "success": False,
            "status": "daemon_reload_failed",
            "message": result.stderr.strip()
        }

    result = systemctl("enable", "player.service")

    if result.returncode != 0:
        return {
            "success": False,
            "status": "enable_failed",
            "message": result.stderr.strip()
        }

    print("SERVICE PLAYER INSTALLE")

    return {
        "success": True,
        "status": "installed"
    }


# ==================================================
# DESINSTALLATION EXPLICITE DU SERVICE
# ==================================================

def uninstall_service():

    print("DESINSTALLATION SERVICE PLAYER DEMANDEE")

    result = systemctl("disable", "--now", "player.service")

    if result.returncode != 0:
        return {
            "success": False,
            "status": "disable_failed",
            "message": result.stderr.strip()
        }

    if os.path.isfile(SERVICE_TARGET):
        os.remove(SERVICE_TARGET)

    result = systemctl("daemon-reload")

    if result.returncode != 0:
        return {
            "success": False,
            "status": "daemon_reload_failed",
            "message": result.stderr.strip()
        }

    print("SERVICE PLAYER DESINSTALLE")

    return {
        "success": True,
        "status": "uninstalled"
    }


def navigate_player(url):

    sock = None

    def read_exact(sock, size):
        data = b""
        while len(data) < size:
            chunk = sock.recv(size - len(data))
            if not chunk:
                raise RuntimeError("Connexion CDP interrompue")
            data += chunk
        return data

    try:
        tabs = json.load(
            urllib.request.urlopen(
                "http://127.0.0.1:9222/json/list",
                timeout=3
            )
        )

        tab = next(
            t for t in tabs
            if t.get("type") == "page"
        )

        parsed = urllib.parse.urlparse(
            tab["webSocketDebuggerUrl"]
        )

        sock = socket.create_connection(
            (parsed.hostname, parsed.port),
            timeout=5
        )

        key = base64.b64encode(os.urandom(16)).decode()

        request = (
            f"GET {parsed.path} HTTP/1.1\r\n"
            f"Host: {parsed.hostname}:{parsed.port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )

        sock.sendall(request.encode())

        response = b""
        while b"\r\n\r\n" not in response:
            response += sock.recv(1)

        if b" 101 " not in response:
            raise RuntimeError("Handshake WebSocket refusé")

        message = json.dumps({
            "id": 1,
            "method": "Page.navigate",
            "params": {"url": url}
        }).encode()

        mask = os.urandom(4)
        masked = bytes(
            b ^ mask[i % 4]
            for i, b in enumerate(message)
        )

        length = len(message)

        if length < 126:
            header = bytes([0x81, 0x80 | length])
        elif length < 65536:
            header = bytes([0x81, 0x80 | 126]) + struct.pack("!H", length)
        else:
            header = bytes([0x81, 0x80 | 127]) + struct.pack("!Q", length)

        sock.sendall(header + mask + masked)
        sock.settimeout(5)

        while True:
            first, second = read_exact(sock, 2)
            opcode = first & 0x0F
            length = second & 0x7F

            if length == 126:
                length = struct.unpack("!H", read_exact(sock, 2))[0]
            elif length == 127:
                length = struct.unpack("!Q", read_exact(sock, 8))[0]

            payload = read_exact(sock, length)

            if second & 0x80:
                mask = read_exact(sock, 4)
                payload = bytes(
                    b ^ mask[i % 4]
                    for i, b in enumerate(payload)
                )

            if opcode == 8:
                raise RuntimeError("Chromium a fermé la connexion CDP")

            if opcode == 9:
                pong_mask = os.urandom(4)
                pong = bytes(
                    b ^ pong_mask[i % 4]
                    for i, b in enumerate(payload)
                )
                sock.sendall(
                    bytes([0x8A, 0x80 | len(payload)])
                    + pong_mask + pong
                )
                continue

            if opcode != 1:
                continue

            result = json.loads(payload.decode())

            if result.get("id") == 1:
                if "error" in result:
                    raise RuntimeError(str(result["error"]))

                print("CDP : navigation acceptée")
                return True

    except Exception as e:
        print("Erreur CDP :", e)
        return False

    finally:
        if sock:
            sock.close()


def normalize_player_url(url):

    url = url.strip()

    if not url:
        return url

    if "://" not in url:
        url = "https://" + url

    return url


def set_player_url(data=None):

    if not isinstance(data, dict):
        return {
            "success": False,
            "status": "invalid_data"
        }

    url = data.get("url")

    if not isinstance(url, str) or not url.strip():
        return {
            "success": False,
            "status": "invalid_url"
        }

    url = normalize_player_url(url)

    save_config({
        "url": url
    })

    # Navigation directe via CDP
    if navigate_player(url):
        return {
            "success": True,
            "status": "navigated",
            "url": url
        }

    # Secours : redémarrage du Player
    result = restart_player()

    return {
        "success": result["success"],
        "status": "restarted" if result["success"] else "saved_restart_failed",
        "url": url,
        "navigation": False,
        "restart": result
    }


# ==================================================
# API APPLICATION
# ==================================================

def api(action, data=None):

    if action == "set-url":
        return set_player_url(data)

    if action == "config":

        if data is None:
            return load_config()

        if isinstance(data, dict):
            data = dict(data)
            if isinstance(data.get("url"), str) and data["url"].strip():
                data["url"] = normalize_player_url(data["url"])

        old_config = load_config()

        save_config(data)

        new_config = load_config()

        url_changed = (
            old_config.get("url") != new_config.get("url")
        )

        other_changed = (
            old_config.get("audio_output") != new_config.get("audio_output")
            or old_config.get("show_device_info") != new_config.get("show_device_info")
        )

        # URL seule : navigation directe via CDP
        if url_changed and not other_changed:

            if navigate_player(new_config["url"]):
                return {
                    "success": True,
                    "status": "navigated"
                }

            result = restart_player()

            return {
                "success": result["success"],
                "status": "restarted" if result["success"] else "saved_restart_failed",
                "restart": result
            }

        # Autres paramètres modifiés : redémarrage nécessaire
        if other_changed:

            result = restart_player()

            return {
                "success": result["success"],
                "status": "restarted" if result["success"] else "saved_restart_failed",
                "restart": result
            }

        return {
            "success": True,
            "status": "saved"
        }

    if action == "restart":
        return restart_player()

    if action == "start":
        return start_player()

    if action == "stop":
        return stop_player()

    if action == "clear-cache":
        return clear_chromium_cache()

    if action == "service-status":
        return get_service_status()

    if action == "install-service":
        return install_service()

    if action == "uninstall-service":
        return uninstall_service()

    return {
        "success": False,
        "status": "error",
        "message": "Action inconnue"
    }
