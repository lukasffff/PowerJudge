## Author

**[Luke Frisbie]**

- **Github:** https://github.com/lukasffff
- **LinkedIn:** https://www.linkedin.com/in/lukefrisbie/

# PowerJudge

Judges Powerlifting depth in real time using your camera, and plays a sound the moment depth is reached.

Status Early development. App Deployment is Planned


## How it works

OpenCV reads the camera, MediaPipe finds body landmarks, and simple rules compare their heights:

- **Squat depth:** both hips level with or below both knees
- **Bench depth:** both elbows level with or below both shoulders
- **Lockout:** hold your lockout position for 2 seconds and the app saves it

## Setup

git clone https://github.com/lukasffff/PowerJudge.git
cd PowerJudge
python -m venv .venv
source .venv/bin/activate        
pip install -r requirements.txt

Download the MediaPipe `pose_landmarker.task` model from:(https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker)

