from scipy.spatial import distance as dist
from imutils.video import VideoStream
from imutils import face_utils
import numpy as np
import imutils
import time
import dlib
import cv2
import pygame 
from mutagen.mp3 import MP3

class VideoCamera:
    def __init__(self):
        self.vs = VideoStream(src=0).start()
        time.sleep(1.0)
        
        self.EYE_AR_THRESH = 0.3
        self.EYE_AR_CONSEC_FRAMES = 10
        self.YAWN_THRESH = 20
        self.COUNTER = 0
        self.alarm_status = False
        
        print("-> Loading the predictor and detector...")
        self.detector = dlib.get_frontal_face_detector()
        self.predictor = dlib.shape_predictor('shape_predictor_68_face_landmarks.dat')
        
    def __del__(self):
        self.vs.stop()
    
    def eye_aspect_ratio(self, eye):
        A = dist.euclidean(eye[1], eye[5])
        B = dist.euclidean(eye[2], eye[4])
        C = dist.euclidean(eye[0], eye[3])
        ear = (A + B) / (2.0 * C)
        return ear
    
    def final_ear(self, shape):
        (lStart, lEnd) = face_utils.FACIAL_LANDMARKS_IDXS["left_eye"]
        (rStart, rEnd) = face_utils.FACIAL_LANDMARKS_IDXS["right_eye"]
        
        leftEye = shape[lStart:lEnd]
        rightEye = shape[rStart:rEnd]
        
        leftEAR = self.eye_aspect_ratio(leftEye)
        rightEAR = self.eye_aspect_ratio(rightEye)
        
        ear = (leftEAR + rightEAR) / 2.0
        return (ear, leftEye, rightEye)
    
    def lip_distance(self, shape):
        top_lip = shape[50:53]
        top_lip = np.concatenate((top_lip, shape[61:64]))
        
        low_lip = shape[56:59]
        low_lip = np.concatenate((low_lip, shape[65:68]))
        
        top_mean = np.mean(top_lip, axis=0)
        low_mean = np.mean(low_lip, axis=0)
        
        distance = abs(top_mean[1] - low_mean[1])
        return distance
    
    def get_frame(self):
        frame = self.vs.read()
        if frame is None:
            return None
            
        frame = imutils.resize(frame, width=640)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        rects = self.detector(gray, 0)
        
        for rect in rects:
            shape = self.predictor(gray, rect)
            shape = face_utils.shape_to_np(shape)
            
            eye = self.final_ear(shape)
            ear = eye[0]
            leftEye = eye[1]
            rightEye = eye[2]
            
            distance = self.lip_distance(shape)
            
            leftEyeHull = cv2.convexHull(leftEye)
            rightEyeHull = cv2.convexHull(rightEye)
            cv2.drawContours(frame, [leftEyeHull], -1, (0, 255, 0), 1)
            cv2.drawContours(frame, [rightEyeHull], -1, (0, 255, 0), 1)
            
            lip = shape[48:60]
            cv2.drawContours(frame, [lip], -1, (0, 255, 0), 1)
            
            if ear < self.EYE_AR_THRESH:
                self.COUNTER += 1
                
                if self.COUNTER >= self.EYE_AR_CONSEC_FRAMES:
                    if not self.alarm_status:
                        self.alarm_status = True
                    cv2.putText(frame, "DROWSINESS ALERT!", (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    song = MP3("beep.mp3")
                    pygame.mixer.init()
                    pygame.mixer.music.load('beep.mp3')
                    pygame.mixer.music.play()
                    time.sleep(song.info.length)
                    pygame.quit()
            else:
                self.COUNTER = 0
                self.alarm_status = False
            
            if distance > self.YAWN_THRESH:
                cv2.putText(frame, "YAWN ALERT!", (10, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            cv2.putText(frame, f"EAR: {ear:.2f}", (500, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            cv2.putText(frame, f"YAWN: {distance:.2f}", (500, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        
        # Encode frame to JPEG
        ret, jpeg = cv2.imencode('.jpg', frame)
        return jpeg.tobytes()