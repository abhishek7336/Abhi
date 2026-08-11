#!/bin/bash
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

case "${1:-}" in
  --help|-h)
    echo "Usage:"
    echo "  ./run_project.sh            Start SafeStart"
    echo "  ./run_project.sh --train    Retrain face model"
    echo "  ./run_project.sh --collect  Capture faces, then train"
    exit 0
    ;;
  --train) FORCE_TRAIN=1 ;;
  --collect) DO_COLLECT=1; FORCE_TRAIN=1 ;;
  "") FORCE_TRAIN=0; DO_COLLECT=0 ;;
  *) echo "Unknown option: $1"; exit 1 ;;
esac

echo "=============================================="
echo " SafeStart - One Command Project Runner"
echo "=============================================="

command -v python3 >/dev/null 2>&1 || {
  echo "ERROR: python3 is not installed or not in PATH."
  exit 1
}

for f in "$AUTH_FILE" "$TRAIN_FILE" "$COLLECT_FILE"; do
  [ -f "$f" ] || { echo "ERROR: Missing $f"; exit 1; }
done

mkdir -p "$FACES_DIR"

if [ ! -d "$VENV_DIR" ]; then
  echo "[1/6] Creating Python virtual environment..."
  python3 -m venv "$VENV_DIR" || exit 1
fi

source "$VENV_DIR/bin/activate"

echo "[2/6] Installing/checking Python dependencies..."
python -m pip install --upgrade pip >/dev/null 2>&1
python -m pip install opencv-contrib-python numpy paho-mqtt || exit 1

python -c 'import cv2; assert hasattr(cv2,"face"), "OpenCV face module missing"' || {
  echo "ERROR: OpenCV face module is unavailable."
  exit 1
}

if [ "${DO_COLLECT:-0}" -eq 1 ]; then
  echo "[3/6] Capturing driver face images..."
  python "$COLLECT_FILE" || exit 1
fi

if [ "${FORCE_TRAIN:-0}" -eq 1 ] || [ ! -f "$MODEL_FILE" ] || [ ! -f "$LABEL_FILE" ]; then
  echo "[4/6] Training face-recognition model..."
  python "$TRAIN_FILE" || exit 1
else
  echo "[4/6] Existing face model found."
  echo "      face_trainer.yml + face_labels.pkl"
fi

[ -f "$MODEL_FILE" ] || { echo "ERROR: $MODEL_FILE not found."; exit 1; }
[ -f "$LABEL_FILE" ] || { echo "ERROR: $LABEL_FILE not found."; exit 1; }

echo "[5/6] Checking hardware connection..."
FOUND=0
for dev in /dev/cu.usbmodem* /dev/cu.usbserial* /dev/tty.usbmodem* /dev/tty.usbserial*; do
  if [ -e "$dev" ]; then
    echo "      Serial device: $dev"
    FOUND=1
  fi
done

if [ "$FOUND" -eq 0 ]; then
  echo "WARNING: No ESP32/Arduino serial device detected."
  echo "         Make sure the hardware is connected and powered."
fi

echo ""
echo "[6/6] Starting face authentication..."
echo "      MQTT broker: broker.emqx.io:1883"
echo "      MQTT topic : safestart/auth"
echo ""
echo "      Press Q in the camera window to stop."
echo "=============================================="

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
