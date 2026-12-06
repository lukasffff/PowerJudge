import math
import time
import cv2
import numpy as np

from camera.camera import Camera
from pose.detection import PoseDetector
from pose import squat, bench
from audio import play_audio

camera = Camera()
detector = PoseDetector()

screen = "menu"             # "menu" or "camera"
lift_choice = "squat"

was_at_depth = False
lockout_y = None

# Calibration settings
HOLD_TIME = 2
hold_start_y = None
hold_start_time = 0

# Tempo settings
tempo_mode = "off"          # "off", "3-2-0", or "3-1-0"
tempo_state = "top"         # "top", "decent", "pause", or "rising"
tempo_start = 0             # time when the current phase began
DESCENT_SECONDS = 3

tempo_labels = {
    "off": "Tempo Off",
    "3-2-0": "Tempo 3-2-0",
    "comp pause": "Comp Pause"
    }

click = None                # click posistion this frame


# Start screen buttons: (name, label, x1, y1, x2, y2)
menu_buttons = [
    ("squat", "SQUAT", 120, 180, 520, 260),
    ("bench", "BENCH", 120, 300, 520, 380),
]


def mouse_click(event, x, y, flags, param):
    global click
    if event == cv2.EVENT_LBUTTONDOWN:
        click = (x, y)


def draw_button(image, label, x1, y1, x2, y2, selected, text_size=0.9):
    if selected:
        color = (255, 200, 0)
    else:
        color = (90, 90, 90)

    cv2.rectangle(image, (x1, y1), (x2, y2), color, -1)
    cv2.rectangle(image, (x1, y1), (x2, y2), (255, 255, 255), 2)
    cv2.putText(image, label, (x1 + 12, y2 - 12),
                cv2.FONT_HERSHEY_SIMPLEX, text_size, (255, 255, 255), 2)


def find_clicked(click, buttons):
    if click is None:
        return None

    x, y = click

    for name, label, x1, y1, x2, y2 in buttons:
        if x1 <= x <= x2 and y1 <= y <= y2:
            return name

    return None


cv2.namedWindow("PowerJudge")
cv2.setMouseCallback("PowerJudge", mouse_click)


while True:

    action = None       # user action this frame
    buttons = []        # button options this frame

    # ================= START MENU =================
    if screen == "menu":

        menu = np.zeros((480, 640, 3), dtype=np.uint8)

        cv2.putText(menu, "POWERJUDGE", (170, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.6, (255, 255, 255), 3)
        cv2.putText(menu, "Pick a lift", (240, 150),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)

        buttons = menu_buttons

        for name, label, x1, y1, x2, y2 in buttons:
            draw_button(menu, label, x1, y1, x2, y2, False)

        cv2.imshow("PowerJudge", menu)

    # ================= CAMERA SCREEN =================
    else:

        frame = camera.get_frame()

        if frame is not None:
            height, width, _ = frame.shape

            result = detector.detect(frame)
            frame = detector.draw_pose(frame, result)

            if lift_choice == "squat":
                at_depth = squat.check_squat(result)
                at_lockout = squat.is_lockout(result, lockout_y)
                current_y = squat.check_hip(result)
                still_range = 0.04
            else:
                at_depth = bench.check_bench(result)
                at_lockout = bench.is_lockout(result, lockout_y)
                current_y = bench.check_elbow(result)
                still_range = 0.07

            # ---- Auto calibration ----
            if lockout_y is None:

                if current_y is None:
                    hold_start_y = None

                elif hold_start_y is None:
                    hold_start_y = current_y
                    hold_start_time = time.time()

                elif abs(current_y - hold_start_y) > still_range:
                    hold_start_y = current_y
                    hold_start_time = time.time()

                elif time.time() - hold_start_time >= HOLD_TIME:
                    lockout_y = current_y
                    play_audio(1320)

                        # ---- Tempo ----
            if tempo_mode == "3-2-0":
                descent_seconds = 3     # decent timing 3 seconds 
                pause_seconds = 2       # 2 second gold at bottom
            elif tempo_mode == "comp pause":
                descent_seconds = 0     # no timer on the way down
                pause_seconds = 1       # 1 second hold at the bottom
            else:
                descent_seconds = 0
                pause_seconds = 0

            tempo_text = ""

            if tempo_mode != "off" and at_lockout is not None and at_depth is not None:

                seconds = time.time() - tempo_start

                if tempo_state == "top":
                    if tempo_mode == "3-2-0":
                        tempo_text = "READY"
                    if at_lockout is False:
                        tempo_state = "lowering"
                        tempo_start = time.time()

                elif tempo_state == "lowering":
                    if at_lockout is True:
                        tempo_state = "top"
                    elif at_depth is True and seconds >= descent_seconds:
                        play_audio()
                        tempo_state = "pause"
                        tempo_start = time.time()
                    elif tempo_mode == "3-2-0":
                        if seconds < descent_seconds:
                            tempo_text = "LOWER: " + str(math.ceil(descent_seconds - seconds))
                        else:
                            tempo_text = "LOWER"

                elif tempo_state == "pause":
                    if at_depth is False:
                        tempo_start = time.time()
                        tempo_text = "BACK TO DEPTH"
                    elif seconds >= pause_seconds:
                        play_audio(1320)
                        tempo_state = "rising"
                    else:
                        tempo_text = "PAUSE: " + str(math.ceil(pause_seconds - seconds))

                elif tempo_state == "rising":
                    tempo_text = "UP!"
                    if at_lockout is True:
                        tempo_state = "top"

            elif tempo_mode != "off" and tempo_state == "pause":
                tempo_start = time.time()

            # ---- Which lift is selected ----
            cv2.putText(frame, lift_choice.upper(), (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 200, 0), 3)

            # ---- Depth ----
            if at_depth is True:
                cv2.putText(frame, "DEPTH", (20, 85),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                if was_at_depth is False and tempo_mode == "off":
                    play_audio()

                was_at_depth = True

            elif at_depth is False:
                cv2.putText(frame, "NO DEPTH", (20, 85),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                was_at_depth = False

            # ---- Lockout ----
            if lockout_y is None:
                cv2.putText(frame, "LOCKOUT TO CALIBRATE", (20, 125),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            elif at_lockout is True:
                cv2.putText(frame, "LOCKED OUT", (20, 125),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            elif at_lockout is False:
                cv2.putText(frame, "NOT LOCKED OUT", (20, 125),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            else:
                cv2.putText(frame, "TRACKING LOST", (20, 125),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)

            # ---- Tempo text ----
            if tempo_text != "":
                cv2.putText(frame, tempo_text, (20, 170),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)

            # ---- Camera Buttons ----
            left = width - 190
            right = width - 10

            buttons = [
                ("squat",       "SQUAT",                    left, 10,  right, 55),
                ("bench",       "BENCH",                    left, 65,  right, 110),
                ("recalibrate", "RECALIBRATE",              left, 120, right, 165),
                ("menu",        "MENU",                     left, 175, right, 220),
                ("tempo", tempo_labels[tempo_mode], left, 230, right, 275),
            ]

            for name, label, x1, y1, x2, y2 in buttons:
                draw_button(frame, label, x1, y1, x2, y2,
                            name == lift_choice, 0.6)

            cv2.imshow("PowerJudge", frame)

    # ================= KEYS AND CLICKS =================
    key = cv2.waitKey(1)    # mouse clicks are checked

    if key == ord(" "):
        break
    elif key == ord("s"):
        action = "squat"
    elif key == ord("b"):
        action = "bench"
    elif key == ord("r"):
        action = "recalibrate"
    elif key == ord("m"):
        action = "menu"
    elif key == ord("t"):
        action = "tempo"

    # Check click action
    if action is None:
        action = find_clicked(click, buttons)

    # ================= ACTION =================
    if action == "squat" or action == "bench":
        lift_choice = action
        screen = "camera"
        lockout_y = None
        hold_start_y = None
        was_at_depth = False
        tempo_state = "top"
    elif action == "recalibrate":
        lockout_y = None
        hold_start_y = None
        was_at_depth = False
        tempo_state = "top"

    elif action == "menu":
        screen = "menu"

    elif action == "tempo":
        if tempo_mode == "off":
            tempo_mode = "3-2-0"
        elif tempo_mode == "3-2-0":
            tempo_mode = "comp pause"
        else:
            tempo_mode = "off"
        tempo_state = "top"

    click = None

camera.camera.release()
cv2.destroyAllWindows()