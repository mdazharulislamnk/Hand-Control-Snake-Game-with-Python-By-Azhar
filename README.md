# Hand-Control-Snake-Game-with-Python-By-Azhar

# Hand-Tracked Snake (OpenCV + MediaPipe)

Play Snake using index finger pointing direction from your webcam. MediaPipe detects hand landmarks and the snake moves on a grid with wrap-around edges. [web:1][web:2]

## Features

- Real-time hand tracking with MediaPipe Hands (single hand) [web:1]
- Direction control via index finger vector (UP/DOWN/LEFT/RIGHT) [web:1]
- Grid-based snake with wrap-around, growing on food, and score HUD [web:12]
- Adjustable tick speed that increases as you eat food [web:12]
- Separate windows for webcam overlay and the game board [web:12]

## Demo Controls

- Move: point your index finger in the desired direction (horizontal vs vertical dominance) [web:1]
- Quit: press `q` [web:12]
- Restart after game over: press `r` [web:12]

## Requirements

- Python 3.8+ recommended [web:1]
- A working webcam accessible by OpenCV [web:12]

Python packages:
- opencv-python [web:12]
- mediapipe [web:1]
- numpy [web:12]

## Installation

Create and activate a virtual environment (optional but recommended)
python -m venv .venv

Windows
.venv\Scripts\activate

macOS/Linux
source .venv/bin/activate

Install dependencies
pip install opencv-python mediapipe numpy

text
[web:1][web:12]

If you encounter GPU or platform-specific MediaPipe issues, see Google’s task guide and setup notes for Python and models. Some environments may require system packages (e.g., on ARM SBCs) or a compatible mediapipe wheel. [web:2]

## Run

python hand_snake.py

text

Two windows will appear:
- Hand Control: webcam feed with hand landmarks drawn [web:1]
- Snake Game: grid-rendered snake and food [web:12]

Ensure sufficient lighting and keep your hand within frame for stable detection. [web:1]

## How it works

- MediaPipe Hands estimates 21 landmarks for the detected hand each frame. The code computes a vector from index MCP (knuckle) to index tip to infer dominant axis and direction. Y increases downward in image space, so positive `dy` maps to DOWN. [web:1]
- The game runs on a timed tick independent of camera FPS, preventing movement speed fluctuations due to frame rate variance. [web:12]
- Snake movement uses wrap-around; switch to hard wall collisions by replacing modulo with bounds checks (commented in code). [web:12]

## Troubleshooting

- Webcam not opening: verify index 0 exists, try another index, or confirm camera permission; check `cap.isOpened()` and driver access. [web:6][web:12]
- Low detection confidence: increase `min_detection_confidence`, improve lighting, or move closer to the camera. [web:1]
- Laggy updates: lower `SCREEN_WIDTH/HEIGHT`, increase `update_interval`, or ensure Release/Optimized Python build. [web:12]
- Wrong direction: rotate wrist so index finger direction is clearly horizontal or vertical; the logic picks the dominant axis. [web:1]

## References

- MediaPipe Hands solution overview and Python usage examples [web:1]
- MediaPipe Tasks Hand Landmarker guide for Python and setup notes [web:2]
- OpenCV VideoCapture basics and getting started with video I/O [web:6][web:12]
