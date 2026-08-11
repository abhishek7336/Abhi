import cv2
import pickle
import os

# --------------------------------------------------
# Configuration
# --------------------------------------------------

MODEL_FILE = "face_trainer.yml"
LABEL_FILE = "face_labels.pkl"

CONFIDENCE_THRESHOLD = 70

# --------------------------------------------------
# Check required files
# --------------------------------------------------

if not os.path.exists(MODEL_FILE):
    print("ERROR: face_trainer.yml not found")
    print("Run train_faces.py first.")
    exit()

if not os.path.exists(LABEL_FILE):
    print("ERROR: face_labels.pkl not found")
    print("Run train_faces.py first.")
    exit()

# --------------------------------------------------
# Load face recognizer
# --------------------------------------------------

recognizer = cv2.face.LBPHFaceRecognizer_create()

recognizer.read(MODEL_FILE)

# --------------------------------------------------
# Load user labels
# --------------------------------------------------

with open(LABEL_FILE, "rb") as f:
    labels = pickle.load(f)

# Convert:
# {'Abhishek': 0}
#
# into:
# {0: 'Abhishek'}

id_to_name = {
    value: key
    for key, value in labels.items()
}

print("Registered users:")

for user_id, name in id_to_name.items():
    print(f"  {user_id} -> {name}")

# --------------------------------------------------
# Face detector
# --------------------------------------------------

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

# --------------------------------------------------
# Start webcam
# --------------------------------------------------

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("ERROR: Could not open webcam.")
    exit()

print()
print("SafeStart Face Detection Started")
print("Press 'q' to quit.")
print()

# --------------------------------------------------
# Main loop
# --------------------------------------------------

while True:

    ret, frame = camera.read()

    if not ret:
        print("ERROR: Could not read camera.")
        break

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.3,
        minNeighbors=5
    )

    for (x, y, w, h) in faces:

        roi = gray[
            y:y+h,
            x:x+w
        ]

        # Recognize face
        user_id, confidence = recognizer.predict(roi)

        print(
            f"ID: {user_id}, "
            f"Confidence: {confidence:.2f}"
        )

        # --------------------------------------------------
        # Known user
        # --------------------------------------------------

        if confidence < CONFIDENCE_THRESHOLD:

            name = id_to_name.get(
                user_id,
                "Unknown"
            )

            text = f"USER DETECTED: {name}"

            rectangle_color = (0, 255, 0)

            print(
                f"USER DETECTED: {name}"
            )

        # --------------------------------------------------
        # Unknown user
        # --------------------------------------------------

        else:

            text = "UNKNOWN USER"

            rectangle_color = (0, 0, 255)

            print(
                "UNKNOWN USER"
            )

        # --------------------------------------------------
        # Draw face rectangle
        # --------------------------------------------------

        cv2.rectangle(
            frame,
            (x, y),
            (x + w, y + h),
            rectangle_color,
            2
        )

        # --------------------------------------------------
        # Display result
        # --------------------------------------------------

        cv2.putText(
            frame,
            text,
            (x, y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            rectangle_color,
            2
        )

    # --------------------------------------------------
    # Show camera
    # --------------------------------------------------

    cv2.imshow(
        "SafeStart - User Detection",
        frame
    )

    # Press q to exit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# --------------------------------------------------
# Cleanup
# --------------------------------------------------

camera.release()

cv2.destroyAllWindows()

print("Face detection stopped.")
