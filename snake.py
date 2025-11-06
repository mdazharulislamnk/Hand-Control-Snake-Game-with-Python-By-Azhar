import cv2
import mediapipe as mp
import numpy as np
import random
import time

# Initialize MediaPipe Hands with a single-hand tracker and a reasonable detection confidence.
# MediaPipe Hands provides 21 3D landmarks per detected hand and utilities to draw them. [web:1][web:2]
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,                # Limit to one hand for unambiguous control. [web:1]
    min_detection_confidence=0.7    # Tune if your camera/lighting leads to missed detections. [web:1]
)
mp_draw = mp.solutions.drawing_utils

# Game constants and grid setup.
# The game logic runs on a discrete grid; visuals are scaled by BLOCK_SIZE for display. [web:12]
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
BLOCK_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // BLOCK_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // BLOCK_SIZE

# Direction vectors in grid space (dx, dy).
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# BGR color tuples for OpenCV drawing. [web:12]
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (0, 0, 255)
GREEN = (0, 255, 0)
BLUE = (255, 0, 0)


class SnakeGame:
    """
    Encapsulates the snake game's state and logic (grid-based movement, food, score, collisions). [web:12]
    """
    def __init__(self):
        self.reset()

    def reset(self):
        """Reset game to starting state, center snake, spawn food, and set pacing timer."""
        self.snake = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]  # Single-segment snake at center. [web:12]
        self.direction = RIGHT
        self.food = self._spawn_food()
        self.score = 0
        self.game_over = False
        self.last_update_time = time.time()
        self.update_interval = 0.15  # Step every 150ms; tightened as score increases.

    def _spawn_food(self):
        """Spawn food at a random empty grid cell not occupied by the snake."""
        # For small snakes in large grids, simple rejection sampling is fast enough. [web:12]
        while True:
            food_pos = (
                random.randint(0, GRID_WIDTH - 1),
                random.randint(0, GRID_HEIGHT - 1),
            )
            if food_pos not in self.snake:
                return food_pos

    def update(self, new_direction):
        """
        Advance the game by one step if the pacing timer elapsed.
        Applies direction changes (no 180° turns), moves snake, checks food and collisions. [web:12]
        """
        if self.game_over:
            return

        current_time = time.time()
        # Maintain a fixed tick rate independent of camera FPS. [web:12]
        if current_time - self.last_update_time < self.update_interval:
            return

        self.last_update_time = current_time

        # Prevent immediate 180° reversal which would cause self-collision on short snakes.
        if (new_direction[0] != -self.direction[0] or new_direction[1] != -self.direction[1]):
            self.direction = new_direction

        # Compute new head with wrap-around; change to hard wall collision by removing modulo. [web:12]
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = ((head_x + dx) % GRID_WIDTH, (head_y + dy) % GRID_HEIGHT)

        # Optional wall collision instead of wrap-around:
        # if not (0 <= new_head[0] < GRID_WIDTH and 0 <= new_head[1] < GRID_HEIGHT):
        #     self.game_over = True
        #     return

        # Self-collision ends the game.
        if new_head in self.snake:
            self.game_over = True
            return

        # Move snake by inserting new head.
        self.snake.insert(0, new_head)

        # Eating food grows the snake, increases score, and slightly speeds up gameplay.
        if new_head == self.food:
            self.score += 1
            self.food = self._spawn_food()
            self.update_interval = max(0.05, self.update_interval * 0.98)  # Clamp minimum interval.
        else:
            # No food: remove tail to maintain length.
            self.snake.pop()

    def draw(self, frame):
        """
        Render current game state into the provided frame (NumPy array, HxWx3, BGR). [web:12]
        """
        # Fill screen with black background.
        frame[:] = BLACK  # Faster than fill per channel. [web:12]

        # Draw each snake segment as a filled rectangle.
        for (x, y) in self.snake:
            cv2.rectangle(
                frame,
                (x * BLOCK_SIZE, y * BLOCK_SIZE),
                ((x + 1) * BLOCK_SIZE, (y + 1) * BLOCK_SIZE),
                GREEN,
                -1,
            )

        # Slightly different color for head for visual clarity.
        head_x, head_y = self.snake[0]
        cv2.rectangle(
            frame,
            (head_x * BLOCK_SIZE, head_y * BLOCK_SIZE),
            ((head_x + 1) * BLOCK_SIZE, (head_y + 1) * BLOCK_SIZE),
            (0, 180, 0),
            -1,
        )

        # Draw food as a red block.
        food_x, food_y = self.food
        cv2.rectangle(
            frame,
            (food_x * BLOCK_SIZE, food_y * BLOCK_SIZE),
            ((food_x + 1) * BLOCK_SIZE, (food_y + 1) * BLOCK_SIZE),
            RED,
            -1,
        )

        # Score HUD
        cv2.putText(
            frame,
            f"Score: {self.score}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            WHITE,
            2,
        )

        # Game over overlay.
        if self.game_over:
            cv2.putText(
                frame,
                "GAME OVER",
                (SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                2,
                WHITE,
                3,
            )
            cv2.putText(
                frame,
                "Press 'r' to restart",
                (SCREEN_WIDTH // 2 - 170, SCREEN_HEIGHT // 2 + 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                WHITE,
                2,
            )


def get_hand_direction(hand_landmarks):
    """
    Map index finger direction to a grid direction (UP/DOWN/LEFT/RIGHT).
    Uses the vector from the index MCP (knuckle) to index tip in normalized image coords. [web:1][web:2]
    """
    # Fetch index finger tip and knuckle landmarks from MediaPipe enumeration. [web:1]
    tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
    mcp = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_MCP]

    # Vector from knuckle (proximal) to tip (distal).
    dx = tip.x - mcp.x
    dy = tip.y - mcp.y

    # Decide primary axis; MediaPipe image Y grows downward, so positive dy means visually "down". [web:1]
    if abs(dx) > abs(dy):
        return RIGHT if dx > 0 else LEFT
    else:
        return DOWN if dy > 0 else UP


def main():
    # Open default webcam (index 0). Check availability with isOpened(). [web:6][web:12]
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    # Request frame size; some cameras may not honor these settings. [web:12]
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, SCREEN_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, SCREEN_HEIGHT)

    game = SnakeGame()
    current_direction = game.direction

    while cap.isOpened():  # Loop until window close or 'q'.
        success, image = cap.read()
        if not success:
            # Handle intermittent camera read failures gracefully. [web:6]
            print("Ignoring empty camera frame.")
            continue

        # Mirror the camera feed for intuitive control (right hand move looks right). [web:12]
        image = cv2.flip(image, 1)

        # Allocate a separate canvas for the game board (decouples logic from camera frame). [web:12]
        game_board = np.zeros((SCREEN_HEIGHT, SCREEN_WIDTH, 3), dtype=np.uint8)

        # MediaPipe prefers RGB input; OpenCV uses BGR, so convert colorspace. [web:1]
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = hands.process(image_rgb)  # Landmarks detection. [web:1]

        # If a hand is detected, draw landmarks and update the intended direction.
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)  # Visual overlay. [web:1]
                if not game.game_over:
                    # Update requested direction every frame; movement is still paced by update_interval. [web:1]
                    current_direction = get_hand_direction(hand_landmarks)

        # Advance game state according to pacing and directional input. [web:12]
        game.update(current_direction)

        # Render game state to the game canvas. [web:12]
        game.draw(game_board)

        # Show both the webcam feed and game window.
        cv2.imshow("Hand Control", image)
        cv2.imshow("Snake Game", game_board)

        # Poll for keystrokes; 'q' quits, 'r' restarts when game over. [web:12]
        key = cv2.waitKey(5) & 0xFF
        if key == ord('q'):
            break
        if key == ord('r') and game.game_over:
            game.reset()
            current_direction = game.direction

    # Cleanly release camera and close windows. [web:12]
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
