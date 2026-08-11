import cv2
import os
import numpy as np
import pickle


BASE_DIR = "faces"


face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)


recognizer = cv2.face.LBPHFaceRecognizer_create()


faces_data = []
labels = []

label_dict = {}

current_id = 0


print("Starting Training...")


for root, dirs, files in os.walk(BASE_DIR):

    for file in files:

        if file.lower().endswith(
            (".jpg",".png",".jpeg")
        ):

            path = os.path.join(
                root,
                file
            )

            name = os.path.basename(root)


            if name not in label_dict:

                label_dict[name] = current_id
                current_id += 1


            label_id = label_dict[name]


            img = cv2.imread(
                path
            )


            gray = cv2.cvtColor(
                img,
                cv2.COLOR_BGR2GRAY
            )


            faces = face_detector.detectMultiScale(
                gray,
                scaleFactor=1.2,
                minNeighbors=5
            )


            # because collected images are already face cropped
            if len(faces)==0:

                faces_data.append(
                    gray
                )

                labels.append(
                    label_id
                )


            else:

                for x,y,w,h in faces:

                    roi = gray[
                        y:y+h,
                        x:x+w
                    ]

                    faces_data.append(
                        roi
                    )

                    labels.append(
                        label_id
                    )



print(
"Images trained:",
len(faces_data)
)


if len(faces_data)==0:

    print(
    "ERROR: No images found"
    )

    exit()



recognizer.train(
    faces_data,
    np.array(labels)
)



recognizer.save(
    "face_trainer.yml"
)



with open(
"face_labels.pkl",
"wb"
) as f:

    pickle.dump(
        label_dict,
        f
    )


print("========================")
print("Training Completed")
print("Created face_trainer.yml")
print("Created face_labels.pkl")
print(label_dict)
print("========================")