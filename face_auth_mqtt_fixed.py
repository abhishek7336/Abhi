import cv2
import pickle
import paho.mqtt.client as mqtt
import os
import sys


# ============================================================
# SafeStart - Face Authentication + MQTT
# ============================================================

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJECT_DIR)

MQTT_BROKER = "broker.emqx.io"
MQTT_PORT = 1883
MQTT_TOPIC = "safestart/auth"

MODEL_FILE = os.path.join(PROJECT_DIR, "face_trainer.yml")
LABEL_FILE = os.path.join(PROJECT_DIR, "face_labels.pkl")


# ------------------------------------------------------------
# MQTT
# ------------------------------------------------------------

try:
    # Paho MQTT 2.x - avoids the Callback API v1 warning.
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except AttributeError:
    # Compatibility with older Paho versions.
    client = mqtt.Client()

print("Connecting to MQTT broker...")
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()
print(f"MQTT connected: {MQTT_BROKER}:{MQTT_PORT}")
print(f"MQTT topic: {MQTT_TOPIC}")


# ------------------------------------------------------------
# Load trained face model
# ------------------------------------------------------------

if not os.path.isfile(MODEL_FILE):
    print(f"ERROR: {MODEL_FILE} not found.")
    sys.exit(1)

if not os.path.isfile(LABEL_FILE):
    print(f"ERROR: {LABEL_FILE} not found.")
    sys.exit(1)

recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(MODEL_FILE)

with open(LABEL_FILE, "rb") as f:
    labels = pickle.load(f)

id_to_name = {v: k for k, v in labels.items()}

print("Loaded face model.")
print("Registered drivers:", ", ".join(id_to_name.values()))


# ------------------------------------------------------------
# Load Haar cascade
# ------------------------------------------------------------

cascade_candidates = [
    os.path.join(PROJECT_DIR, "haarcascade_frontalface_default.xml"),
    os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"),
]

cascade_path = None

for candidate in cascade_candidates:
    if os.path.isfile(candidate):
        cascade_path = candidate
        break

if cascade_path is None:
    print("")
    print("ERROR: haarcascade_frontalface_default.xml was not found.")
    print("The automation script should install a compatible OpenCV package.")
    print("")
    client.loop_stop()
    client.disconnect()
    sys.exit(1)

face_detector = cv2.CascadeClassifier(cascade_path)

if face_detector.empty():
    print(f"ERROR: Could not load Haar cascade: {cascade_path}")
    client.loop_stop()
    client.disconnect()
    sys.exit(1)

print("Face detector loaded.")


# ------------------------------------------------------------
# Start webcam
# ------------------------------------------------------------

print("")
print("Starting camera...")
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("ERROR: Could not open camera.")
    print("Check macOS camera permission for Terminal/Python.")
    client.loop_stop()
    client.disconnect()
    sys.exit(1)

print("Camera opened successfully.")
print("")
print("SafeStart is running.")
print("Look at the camera.")
print("Press Q in the camera window to exit.")
print("")


last_status = ""

while True:

    ret, frame = camera.read()

    if not ret:
        print("ERROR: Could not read frame from camera.")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.3,
        minNeighbors=5
    )

    status = "DENIED"

    if len(faces) == 0:
        cv2.putText(
            frame,
            "No face detected",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )

    for (x, y, w, h) in faces:

        roi = gray[y:y+h, x:x+w]

        id_, confidence = recognizer.predict(roi)

        print(f"Confidence: {confidence:.2f}")

        if confidence < 70 and id_ in id_to_name:

            name = id_to_name[id_]
            status = "AUTHORIZED"

            text = f"Authorized: {name}"
            color = (0, 255, 0)

        else:

            text = "Unknown Driver"
            color = (0, 0, 255)

        cv2.rectangle(
            frame,
            (x, y),
            (x+w, y+h),
            color,
            2
        )

        cv2.putText(
            frame,
            text,
            (x, max(y-10, 25)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            color,
            2
        )

    # Send MQTT only when status changes.
    if status != last_status:

        result = client.publish(
            MQTT_TOPIC,
            status
        )

        print(f"MQTT SENT: {status}")

        if not result.is_published():
            print("WARNING: MQTT message may not have been delivered.")

        last_status = status

    cv2.imshow(
        "SafeStart Face Authentication",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


# ------------------------------------------------------------
# Cleanup
# ------------------------------------------------------------

camera.release()
cv2.destroyAllWindows()

client.loop_stop()
client.disconnect()

print("SafeStart stopped.")
