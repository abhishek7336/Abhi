import cv2
import pickle
import paho.mqtt.client as mqtt
import time


# -------------------------------
# MQTT Configuration
# -------------------------------

MQTT_BROKER = "broker.emqx.io"

MQTT_PORT = 1883

MQTT_TOPIC = "safestart/auth"



client = mqtt.Client()

client.connect(
    MQTT_BROKER,
    MQTT_PORT,
    60
)


# -------------------------------
# Load Face Model
# -------------------------------

recognizer = cv2.face.LBPHFaceRecognizer_create()


recognizer.read(
    "face_trainer.yml"
)


with open(
    "face_labels.pkl",
    "rb"
) as f:

    labels = pickle.load(f)



id_to_name = {
    v:k for k,v in labels.items()
}



face_detector = cv2.CascadeClassifier(

cv2.data.haarcascades +
"haarcascade_frontalface_default.xml"

)



# -------------------------------
# Start Webcam
# -------------------------------


camera = cv2.VideoCapture(0)



last_status = ""


while True:


    ret, frame = camera.read()


    if not ret:

        break



    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )



    faces = face_detector.detectMultiScale(
        gray,
        1.3,
        5
    )



    status = "DENIED"



    for (x,y,w,h) in faces:


        roi = gray[
            y:y+h,
            x:x+w
        ]



        id_, confidence = recognizer.predict(
            roi
        )


        print(
            "Confidence:",
            confidence
        )



        if confidence < 70:


            name = id_to_name[id_]


            status = "AUTHORIZED"



            text = (
                "Authorized: "
                + name
            )


            color=(0,255,0)



        else:


            text="Unknown Driver"

            color=(0,0,255)



        cv2.rectangle(
            frame,
            (x,y),
            (x+w,y+h),
            color,
            2
        )



        cv2.putText(
            frame,
            text,
            (x,y-10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            color,
            2
        )




    # send only when status changes

    if status != last_status:


        client.publish(
            MQTT_TOPIC,
            status
        )


        print(
        "MQTT SENT:",
        status
        )


        last_status=status



    cv2.imshow(
        "SafeStart Face Authentication",
        frame
    )



    if cv2.waitKey(1) & 0xff == ord('q'):

        break



camera.release()

cv2.destroyAllWindows()

client.disconnect()