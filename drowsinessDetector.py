import cv2
import numpy as np
import dlib
from imutils import face_utils
import serial
import time

# Serial communication with Arduino
s = serial.Serial('COM9', 9600)

# Initialize camera
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

# Dlib face detector and landmark predictor
hog_face_detector = dlib.get_frontal_face_detector()
predictor = dlib.shape_predictor(r"C:\Users\maila\Desktop\drive-download-20230624T062000Z-001\drowsinessDetector-master\shape_predictor_68_face_landmarks.dat")

# States
sleep = 0
drowsy = 0
active = 0
status = ""
color = (0, 0, 0)

# For persistent status
last_status = ""
last_color = (0, 255, 0)
last_update_time = time.time()

frame_counter = 0

def compute(ptA, ptB):
    return np.linalg.norm(ptA - ptB)

def blinked(a, b, c, d, e, f):
    up = compute(b, d) + compute(c, e)
    down = compute(a, f)
    ratio = up / (2.0 * down)

    if ratio > 0.25:
        return 2
    elif 0.21 < ratio <= 0.25:
        return 1
    else:
        return 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame_counter += 1
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    if frame_counter % 3 == 0:
        small_frame = cv2.resize(gray, (0, 0), fx=0.5, fy=0.5)
        faces = hog_face_detector(small_frame)

        for face in faces:
            x1 = face.left() * 2
            y1 = face.top() * 2
            x2 = face.right() * 2
            y2 = face.bottom() * 2

            face_frame = frame.copy()
            cv2.rectangle(face_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

            # NEW: Draw horizontal line across face center
            face_center_y = (y1 + y2) // 2
            cv2.line(frame, (x1, face_center_y), (x2, face_center_y), (255, 0, 0), 2)

            landmarks = predictor(gray, dlib.rectangle(x1, y1, x2, y2))
            landmarks = face_utils.shape_to_np(landmarks)

            left_blink = blinked(landmarks[36], landmarks[37],
                                 landmarks[38], landmarks[41],
                                 landmarks[40], landmarks[39])
            right_blink = blinked(landmarks[42], landmarks[43],
                                  landmarks[44], landmarks[47],
                                  landmarks[46], landmarks[45])

            status = ""
            color = (0, 0, 0)

            if left_blink == 0 or right_blink == 0:
                sleep += 1
                drowsy = 0
                active = 0
                if sleep > 6:
                    s.write(b'a')
                    status = "SLEEPING !!!"
                    color = (0, 0, 255)

            elif left_blink == 1 or right_blink == 1:
                sleep = 0
                active = 0
                drowsy += 1
                if drowsy > 6:
                    s.write(b'a')
                    status = "Drowsy !"
                    color = (0, 165, 255)

            else:
                drowsy = 0
                sleep = 0
                active += 1
                if active > 6:
                    s.write(b'b')
                    status = "Active :)"
                    color = (0, 255, 0)

            # Update persistent status only if changed
            if status != "":
                last_status = status
                last_color = color
                last_update_time = time.time()

    # Show persistent status for 3 seconds
    if time.time() - last_update_time < 3:
        cv2.putText(frame, last_status, (100, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, last_color, 3)

    cv2.imshow("Frame", frame)
    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()
