#!/bin/bash

# ==========================================
# PLAYER
# Chromium sous labwc / Wayland avec audio ALSA
# ==========================================

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_FILE="$BASE_DIR/config.json"
ASOUND_FILE="$BASE_DIR/player-asound.conf"

# ==========================================
# Lecture configuration
# ==========================================

if [ ! -f "$CONFIG_FILE" ]; then
    echo "ERREUR : config.json absent"
    exit 1
fi

CONFIG_VALUES=$(python3 - "$CONFIG_FILE" <<'PY'
import json
import sys

try:
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)

    print(data.get("url", ""))
    print(str(data.get("show_device_info", False)).lower())
    print(data.get("audio_output", "hw:1,0"))

except Exception as error:
    print("Erreur lecture configuration :", error, file=sys.stderr)
    sys.exit(1)
PY
) || exit 1

URL="$(printf '%s\n' "$CONFIG_VALUES" | sed -n '1p')"
SHOW_DEVICE_INFO="$(printf '%s\n' "$CONFIG_VALUES" | sed -n '2p')"
AUDIO_OUTPUT="$(printf '%s\n' "$CONFIG_VALUES" | sed -n '3p')"

echo "======================================"
echo "Lancement Player"
echo "URL : $URL"
echo "Device Info : $SHOW_DEVICE_INFO"
echo "Sortie audio : $AUDIO_OUTPUT"
echo "======================================"

if [ -z "$URL" ]; then
    echo "ERREUR : URL du Player vide"
    exit 1
fi

# ==========================================
# Attente démarrage système
# ==========================================

sleep 2

# ==========================================
# URL de démarrage
# ==========================================

if [ "$SHOW_DEVICE_INFO" = "true" ]; then
    RETURN_URL=$(python3 -c \
        'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' \
        "$URL")

    START_URL="http://127.0.0.1:8080/applications/player/device-info.html?return_url=$RETURN_URL"
else
    START_URL="$URL"
fi

echo "URL de démarrage : $START_URL"

# ==========================================
# Environnement Wayland
# ==========================================

export XDG_RUNTIME_DIR="/run/user/1000"
export WAYLAND_DISPLAY="wayland-0"

# ==========================================
# Configuration audio ALSA
# ==========================================

AUDIO_CONFIGURED=false

if [[ "$AUDIO_OUTPUT" =~ ^hw:([0-9]+,[0-9]+|CARD=[A-Za-z0-9_-]+,DEV=[0-9]+)$ ]]; then

    if [ -f /usr/share/alsa/alsa.conf ]; then

        TEMP_ASOUND="${ASOUND_FILE}.tmp"

        if cat > "$TEMP_ASOUND" <<EOF
</usr/share/alsa/alsa.conf>

pcm.!default {
    type plug
    slave.pcm "$AUDIO_OUTPUT"
}
EOF
        then
            if mv "$TEMP_ASOUND" "$ASOUND_FILE"; then
                export ALSA_CONFIG_PATH="$ASOUND_FILE"
                AUDIO_CONFIGURED=true
                echo "Configuration ALSA : $AUDIO_OUTPUT"
            fi
        fi

        [ -f "$TEMP_ASOUND" ] && rm -f "$TEMP_ASOUND"
    fi
fi

if [ "$AUDIO_CONFIGURED" = false ]; then
    unset ALSA_CONFIG_PATH
    echo "ATTENTION : configuration ALSA dédiée indisponible."
    echo "Utilisation de la configuration ALSA système."
fi

# ==========================================
# Démarrage Chromium
# ==========================================

echo "Démarrage Chromium..."

exec chromium \
    --remote-debugging-address=127.0.0.1 \
    --remote-debugging-port=9222 \
    --ozone-platform=wayland \
    --app="$START_URL" \
    --user-data-dir="$BASE_DIR/chromium-profile" \
    --no-first-run \
    --no-default-browser-check \
    --disable-translate \
    --disable-features=Translate,TranslateUI \
    --disable-infobars \
    --disable-session-crashed-bubble \
    --disable-restore-session-state \
    --autoplay-policy=no-user-gesture-required \
    --password-store=basic
