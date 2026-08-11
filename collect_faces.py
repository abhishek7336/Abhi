import cv2
import os


# Enter driver name
name = input("Enter Driver Name: ")


path = "faces/" + name


if not os.path.exists(path):
    os.makedirs(path)



face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)


camera = cv2.VideoCapture(0)


count = 0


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


    for (x,y,w,h) in faces:


        count += 1


        face = gray[
            y:y+h,
            x:x+w
        ]


        cv2.imwrite(
            f"{path}/{count}.jpg",
            face
        )


        cv2.rectangle(
            frame,
            (x,y),
            (x+w,y+h),
            (255,0,0),
            2
        )


        cv2.putText(
            frame,
            f"Images: {count}/500",
            (20,40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0,255,0),
            2
        )



    cv2.imshow(
        "SafeStart Face Collection",
        frame
    )


    if cv2.waitKey(1) == ord('q'):
        break


    if count >= 500:
        print("500 Images Captured Successfully")
        break



camera.release()

cv2.destroyAllWindows()