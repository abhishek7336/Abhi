#!/bin/bash

# ============================================================
# SafeStart - One Command Runner
# ============================================================

set -u

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR" || exit 1

VENV_DIR="$PROJECT_DIR/.venv"

AUTH_FILE="face_auth_mqtt.py"
TRAIN_FILE="train_faces.py"
COLLECT_FILE="collect_faces.py"

MODEL_FILE="face_trainer.yml"
LABEL_FILE="face_labels.pkl"
FACES_DIR="faces"

FORCE_TRAIN=0
DO_COLLECT=0

case "${1:-}" in
    --train)
        FORCE_TRAIN=1
        ;;
    --collect)
        DO_COLLECT=1
        FORCE_TRAIN=1
        ;;
    --help|-h)
        echo ""
        echo "SafeStart Runner"
        echo ""
        echo "  ./run_project.sh            Start face authentication"
        echo "  ./run_project.sh --train    Retrain face model"
        echo "  ./run_project.sh --collect  Capture faces and retrain"
        echo ""
        exit 0
        ;;
    "")
        ;;
    *)
        echo "Unknown option: $1"
        exit 1
        ;;
esac

echo ""
echo "=============================================="
echo " SafeStart - Starting Project"
echo "=============================================="

if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: python3 is not installed."
    exit 1
fi

for file in "$AUTH_FILE" "$TRAIN_FILE" "$COLLECT_FILE"; do
    if [ ! -f "$file" ]; then
        echo "ERROR: Missing $file"
        exit 1
    fi
done

mkdir -p "$FACES_DIR"

# ------------------------------------------------------------
# Python virtual environment
# ------------------------------------------------------------

if [ ! -d "$VENV_DIR" ]; then
    echo "[1] Creating Python virtual environment..."
    python3 -m venv "$VENV_DIR" || exit 1
else
    echo "[1] Python virtual environment already exists."
fi

source "$VENV_DIR/bin/activate"

# ------------------------------------------------------------
# Install a stable OpenCV version.
#
# The current OpenCV 5 installation on the user's Mac is
# missing haarcascade_frontalface_default.xml, which causes
# detectMultiScale() to fail.
# ------------------------------------------------------------

echo "[2] Installing required Python packages..."

python -m pip install --upgrade pip >/dev/null 2>&1

python -m pip uninstall -y \
    opencv-python \
    opencv-contrib-python \
    opencv-python-headless \
    opencv-contrib-python-headless \
    >/dev/null 2>&1 || true

python -m pip install \
    "opencv-contrib-python==4.11.0.86" \
    "numpy<2.2" \
    "paho-mqtt>=2.0,<3.0"

if [ $? -ne 0 ]; then
    echo "ERROR: Python package installation failed."
    exit 1
fi

# ------------------------------------------------------------
# Verify OpenCV face module + Haar cascade
# ------------------------------------------------------------

echo "[3] Checking OpenCV..."

python - <<'PY'
import cv2
import os

print("OpenCV version:", cv2.__version__)

if not hasattr(cv2, "face"):
    raise SystemExit("ERROR: cv2.face is unavailable.")

cascade = os.path.join(
    cv2.data.haarcascades,
    "haarcascade_frontalface_default.xml"
)

print("Haar cascade:", cascade)

if not os.path.isfile(cascade):
    raise SystemExit(
        "ERROR: haarcascade_frontalface_default.xml is still missing."
    )

detector = cv2.CascadeClassifier(cascade)

if detector.empty():
    raise SystemExit("ERROR: Haar cascade could not be loaded.")

print("OpenCV face module: OK")
print("Haar cascade: OK")
PY

if [ $? -ne 0 ]; then
    echo ""
    echo "OpenCV verification failed."
    exit 1
fi

# ------------------------------------------------------------
# Optional face collection
# ------------------------------------------------------------

if [ "$DO_COLLECT" -eq 1 ]; then

    echo ""
    echo "[4] Starting face collection..."
    echo "A camera window should open."
    echo "Press Q to stop."

    python "$COLLECT_FILE"

    if [ $? -ne 0 ]; then
        echo "ERROR: Face collection failed."
        exit 1
    fi
fi

# ------------------------------------------------------------
# Train model if requested or missing
# ------------------------------------------------------------

if [ "$FORCE_TRAIN" -eq 1 ] || \
   [ ! -f "$MODEL_FILE" ] || \
   [ ! -f "$LABEL_FILE" ]; then

    echo ""
    echo "[5] Training face-recognition model..."

    python "$TRAIN_FILE"

    if [ $? -ne 0 ]; then
        echo "ERROR: Face training failed."
        exit 1
    fi
else
    echo ""
    echo "[5] Existing face model found."
fi

if [ ! -f "$MODEL_FILE" ]; then
    echo "ERROR: $MODEL_FILE not found."
    exit 1
fi

if [ ! -f "$LABEL_FILE" ]; then
    echo "ERROR: $LABEL_FILE not found."
    exit 1
fi

# ------------------------------------------------------------
# Start face authentication
# ------------------------------------------------------------

echo ""
echo "=============================================="
echo " [6] STARTING SAFESTART"
echo "=============================================="
echo ""
echo " Camera       : ON"
echo " Face Model   : $MODEL_FILE"
echo " MQTT Broker  : broker.emqx.io:1883"
echo " MQTT Topic   : safestart/auth"
echo ""
echo " Look at the camera."
echo " Known face   -> AUTHORIZED"
echo " Unknown face -> DENIED"
echo ""
echo " Press Q in the camera window to exit."
echo "=============================================="
echo ""

cleanup() {
    echo ""
    echo "Stopping SafeStart..."
    deactivate 2>/dev/null || true
    exit 0
}

trap cleanup INT TERM

python "$AUTH_FILE"

STATUS=$?

deactivate 2>/dev/null || true

exit "$STATUS"
