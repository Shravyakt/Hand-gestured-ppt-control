import cv2
import mediapipe as mp
import pyautogui
import time
import threading
from gtts import gTTS
import playsound
import os

# -------------------------------------------------------------------
# FIXED VOICE FEEDBACK (gTTS + playsound NON-BLOCKING)
# -------------------------------------------------------------------
from ffpyplayer.player import MediaPlayer
from gtts import gTTS
import threading
import os
import time

def speak(text):
    def run():
        try:
            filename = "temp_voice.mp3"

            # Create voice file
            tts = gTTS(text=text, lang='en')
            tts.save(filename)

            # Play using FFmpeg backend (safe)
            player = MediaPlayer(filename)

            # Wait until audio finishes
            while True:
                frame, val = player.get_frame()
                if val == 'eof':
                    break
                time.sleep(0.01)

            # Delete file safely
            if os.path.exists(filename):
                os.remove(filename)

        except Exception as e:
            print("Voice error:", e)

    threading.Thread(target=run, daemon=True).start()



# -------------------------------------------------------------------
# Mediapipe Setup
# -------------------------------------------------------------------
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
)

cap = cv2.VideoCapture(0)

# -------------------------------------------------------------------
# Variables
# -------------------------------------------------------------------
COOLDOWN = 1.0
last_action = 0

auto_play = False
AUTO_DELAY = 3
last_auto = time.time()

index_prev = False
action_text = "Waiting for gesture..."


# -------------------------------------------------------------------
# Gesture Detection
# -------------------------------------------------------------------
def detect_gesture(hand):
    lm = hand.landmark

    index = lm[8].y < lm[6].y
    middle = lm[12].y < lm[10].y
    ring = lm[16].y < lm[14].y
    pinky = lm[20].y < lm[18].y

    dx = lm[8].x - lm[6].x

    # EXIT
    if index and middle and not ring and not pinky:
        return "EXIT", index

    # ANIMATE
    if index and not middle and not ring and not pinky:
        if abs(dx) < 0.03:
            return "ANIMATE", index

    # NEXT →
    if index and not middle and dx > 0.04:
        return "NEXT", index

    # PREVIOUS ←
    if index and not middle and dx < -0.04:
        return "PREV", index

    return None, index


# -------------------------------------------------------------------
# MAIN LOOP
# -------------------------------------------------------------------
print("🔥 FINAL FIXED PPT CONTROLLER WITH PERFECT VOICE READY!")

while True:
    ret, cam = cap.read()
    if not ret:
        break

    cam = cv2.flip(cam, 1)
    rgb = cv2.cvtColor(cam, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    gesture = None
    index_now = False

    if result.multi_hand_landmarks:
        for hand_lm in result.multi_hand_landmarks:
            mp_drawing.draw_landmarks(cam, hand_lm, mp_hands.HAND_CONNECTIONS)
            gesture, index_now = detect_gesture(hand_lm)
            break

    now = time.time()

    # ------------------ ANIMATION TOGGLE ------------------------
    if gesture == "ANIMATE":
        if index_now and not index_prev and (now - last_action > COOLDOWN):
            auto_play = not auto_play

            if auto_play:
                action_text = "Animation Started"
                speak("Animation started")
            else:
                action_text = "Animation Stopped"
                speak("Animation stopped")

            last_action = now

    index_prev = index_now

    # ---------------------- NEXT -------------------------------
    if gesture == "NEXT" and (now - last_action > COOLDOWN):
        pyautogui.press("right")
        action_text = "Next Slide"
        speak("Next slide")
        last_action = now

    # ---------------------- PREV -------------------------------
    if gesture == "PREV" and (now - last_action > COOLDOWN):
        pyautogui.press("left")
        action_text = "Previous Slide"
        speak("Previous slide")
        last_action = now

    # ---------------------- EXIT -------------------------------
    if gesture == "EXIT" and (now - last_action > COOLDOWN):
        action_text = "Exiting slideshow"
        speak("Exiting slideshow")
        pyautogui.press("esc")
        break

    # ---------------------- AUTOPLAY ---------------------------
    if auto_play and (time.time() - last_auto > AUTO_DELAY):
        pyautogui.press("right")
        speak("Next slide")
        last_auto = time.time()

    # ---------------------- DISPLAY ----------------------------
    cv2.putText(cam, f"Gesture: {gesture}", (10, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0), 2)

    cv2.putText(cam, action_text, (10, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,255), 2)

    cv2.imshow("Camera", cam)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()