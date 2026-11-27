"""
Global constants for the driving game.
Kept in one place so tuning physics / visuals doesn't require hunting
through every file.
"""

import math

# --- Window ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 800
FPS = 60
TITLE = "Apex Drive - Career Missions"

# --- Colors (r, g, b) ---
COL_BG = (34, 40, 49)
COL_GRASS = (46, 92, 58)
COL_GRASS_DARK = (40, 82, 51)
COL_ROAD = (58, 58, 64)
COL_ROAD_EDGE = (230, 230, 230)
COL_LANE_LINE = (235, 220, 90)
COL_CURB_RED = (200, 40, 40)
COL_CURB_WHITE = (235, 235, 235)
COL_TEXT = (240, 240, 240)
COL_TEXT_DIM = (170, 175, 185)
COL_ACCENT = (255, 176, 32)
COL_PANEL = (18, 20, 26)
COL_PANEL_BORDER = (60, 66, 80)
COL_PLAYER_BODY = (219, 60, 60)
COL_PLAYER_ACCENT = (255, 220, 200)
COL_VIP_BODY = (60, 110, 220)
COL_GOOD = (90, 200, 110)
COL_BAD = (220, 70, 70)

AI_CAR_COLORS = [
    (60, 120, 200), (230, 200, 60), (140, 140, 150),
    (80, 170, 90), (170, 90, 190), (230, 140, 40),
]

# --- Track geometry ---
# The track is a rounded-rectangle loop described by waypoints.
TRACK_WIDTH = 190          # total road width (curb to curb)
LANE_OFFSET = 45           # distance of each lane's center from track centerline
TRACK_MARGIN = 160         # margin from screen edge to outer track path

# Lane sign convention: traffic.py treats the NEGATIVE lane offset as the
# oncoming lane (AI speed flipped negative there) and the POSITIVE lane
# offset as the same-direction lane. The player and any "ahead of you"
# AI (like the VIP) must always use PLAYER_LANE_OFFSET so nobody spawns
# driving head-on into oncoming traffic by mistake.
PLAYER_LANE_OFFSET = LANE_OFFSET

# --- Car physics ---
CAR_LENGTH = 46
CAR_WIDTH = 22

ACCEL_RATE = 260.0          # px/s^2 while throttle held
BRAKE_RATE = 420.0          # px/s^2 while braking
REVERSE_ACCEL_RATE = 170.0
FRICTION = 90.0             # natural deceleration px/s^2
HANDBRAKE_RATE = 620.0

MAX_SPEED_FORWARD = 480.0   # px/s
MAX_SPEED_REVERSE = 180.0

MAX_STEER_ANGLE = 32.0      # degrees, max wheel turn
STEER_RESPONSE = 220.0      # deg/s the wheel angle can change
TURN_RATE_MAX = 130.0       # deg/s of heading change at full steer & full speed
TURN_RATE_LOW_SPEED_FLOOR = 0.3  # fraction of TURN_RATE_MAX available near-standstill

STOP_THRESHOLD = 6.0        # speed below which the car is "stopped" (for gear shifts)

# --- AI traffic ---
AI_MIN_SPEED = 90.0
AI_MAX_SPEED = 190.0
AI_SPAWN_GAP = 260.0        # min arc-length gap between AI cars in the same lane
AI_CAR_COUNT = 8

# --- Collision ---
CAR_COLLISION_RADIUS = 26.0

# --- Missions ---
SPEED_MISSION_LAPS = 2
SPEED_MISSION_TIME_LIMIT = 75.0

PARKING_TIME_LIMIT = 60.0
PARKING_MAX_ENTRY_SPEED = 140.0  # must be under this to not scrape when entering bay

VIP_ESCORT_TIME_LIMIT = 90.0
VIP_MAX_FOLLOW_DISTANCE = 260.0

FUEL_START = 100.0
FUEL_CONSUMPTION_PER_THROTTLE = 3.6   # per second at full throttle
FUEL_CONSUMPTION_IDLE = 0.35
FUEL_MISSION_LAPS = 2

def clamp(value, lo, hi):
    return max(lo, min(hi, value))

def deg2rad(d):
    return d * math.pi / 180.0
