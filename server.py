import os
import re
import json
import shutil
import subprocess
import tempfile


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


# ==================================================
# API APPLICATION
# ==================================================

def api(action, data=None):

    if action == "config":

        if data is None:
            return load_config()

        save_config(data)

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
