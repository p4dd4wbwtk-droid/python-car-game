"""
Player-controlled car: acceleration, braking, gear shifts, and steering.

The model is a simplified kinematic bicycle model - good enough to feel
responsive and "real" without needing a full physics engine.
"""

import math
import pygame
from . import settings as S


class Car:
    def __init__(self, x, y, heading=0.0):
        self.x = x
        self.y = y
        self.heading = heading      # degrees, 0 = facing +x
        self.speed = 0.0            # signed: + forward, - reverse
        self.steer_angle = 0.0      # current wheel angle, degrees
        self.gear = "D"             # "D" or "R"
        self.throttle_input = 0.0   # 0..1, for fuel / HUD display
        self._gear_flash_timer = 0.0
        self._skidmarks = []        # list of (x, y, heading) while braking hard
        self.is_skidding = False

        self._surface = self._build_sprite()

    # ---------------- sprite ----------------

    def _build_sprite(self):
        w, h = S.CAR_LENGTH, S.CAR_WIDTH
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        body_rect = pygame.Rect(2, 2, w - 4, h - 4)
        pygame.draw.rect(surf, S.COL_PLAYER_BODY, body_rect, border_radius=7)
        # windshield
        pygame.draw.rect(surf, S.COL_PLAYER_ACCENT,
                          (w * 0.55, 4, w * 0.28, h - 8), border_radius=4)
        # headlights
        pygame.draw.rect(surf, (255, 250, 210), (w - 5, 3, 3, 5))
        pygame.draw.rect(surf, (255, 250, 210), (w - 5, h - 8, 3, 5))
        # taillights
        pygame.draw.rect(surf, (60, 10, 10), (2, 3, 3, 5))
        pygame.draw.rect(surf, (60, 10, 10), (2, h - 8, 3, 5))
        return surf

    # ---------------- physics ----------------

    def handle_input(self, keys, dt):
        throttle = keys[pygame.K_UP] or keys[pygame.K_w]
        brake = keys[pygame.K_DOWN] or keys[pygame.K_s]
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        handbrake = keys[pygame.K_SPACE]

        self.throttle_input = 0.0

        # --- longitudinal (speed) ---
        self.is_skidding = handbrake and abs(self.speed) > 60
        if handbrake:
            self._apply_decel(S.HANDBRAKE_RATE, dt)
        elif throttle and not brake:
            if self.gear == "D":
                self.speed += S.ACCEL_RATE * dt
                self.throttle_input = 1.0
            else:  # gear R, throttle acts as brake back toward 0
                self._apply_decel(S.BRAKE_RATE, dt)
        elif brake and not throttle:
            if self.speed > 0:
                # still moving forward: brake pedal slows you down
                self._apply_decel(S.BRAKE_RATE, dt)
            elif self.gear == "R":
                # stopped (or already reversing) and in Reverse: accelerate backward
                self.speed -= S.REVERSE_ACCEL_RATE * dt
                self.throttle_input = 1.0
            # else: stopped and still in Drive - holding brake does nothing,
            # matching a real car (must shift to R with G to reverse)
        else:
            self._apply_decel(S.FRICTION, dt)

        self.speed = S.clamp(self.speed, -S.MAX_SPEED_REVERSE, S.MAX_SPEED_FORWARD)

        # --- steering ---
        target_steer = 0.0
        if left and not right:
            target_steer = -S.MAX_STEER_ANGLE
        elif right and not left:
            target_steer = S.MAX_STEER_ANGLE

        max_delta = S.STEER_RESPONSE * dt
        if self.steer_angle < target_steer:
            self.steer_angle = min(self.steer_angle + max_delta, target_steer)
        else:
            self.steer_angle = max(self.steer_angle - max_delta, target_steer)

        # yaw rate depends on speed: faster => sharper turn per second,
        # but nearly stationary cars barely turn (like a real car).
        speed_factor = S.clamp(abs(self.speed) / S.MAX_SPEED_FORWARD, 0.0, 1.0)
        direction = 1 if self.speed >= 0 else -1
        # yaw_rate is in degrees/second; scaled by how much steering is applied
        # and how fast the car is going (a stationary car turns more slowly).
        floor = S.TURN_RATE_LOW_SPEED_FLOOR
        yaw_rate = (self.steer_angle / S.MAX_STEER_ANGLE) * S.TURN_RATE_MAX * \
            (floor + (1 - floor) * speed_factor) * direction
        self.heading += yaw_rate * dt

    def _apply_decel(self, rate, dt):
        if self.speed > 0:
            self.speed = max(0.0, self.speed - rate * dt)
        elif self.speed < 0:
            self.speed = min(0.0, self.speed + rate * dt)

    def try_shift_gear(self):
        """Toggle D/R - only allowed near a standstill, like a real car."""
        if abs(self.speed) < S.STOP_THRESHOLD:
            self.gear = "R" if self.gear == "D" else "D"
            self.speed = 0.0
            self._gear_flash_timer = 0.6
            return True
        return False

    def update(self, dt):
        rad = math.radians(self.heading)
        self.x += math.cos(rad) * self.speed * dt
        self.y += math.sin(rad) * self.speed * dt
        if self._gear_flash_timer > 0:
            self._gear_flash_timer -= dt

        if self.is_skidding:
            self._skidmarks.append((self.x, self.y, self.heading))
            if len(self._skidmarks) > 90:
                self._skidmarks.pop(0)

    @property
    def gear_flash(self):
        return self._gear_flash_timer > 0

    @property
    def speed_kmh(self):
        return abs(self.speed) * 0.18  # arbitrary px/s -> km/h feel

    def rect(self):
        return pygame.Rect(self.x - S.CAR_LENGTH / 2, self.y - S.CAR_WIDTH / 2,
                            S.CAR_LENGTH, S.CAR_WIDTH)

    def draw_skidmarks(self, surf):
        n = len(self._skidmarks)
        for i, (mx, my, mheading) in enumerate(self._skidmarks):
            alpha = int(90 * (i / max(1, n - 1))) if n > 1 else 40
            rad = math.radians(mheading)
            perp = rad + math.pi / 2
            for side in (-1, 1):
                ox = math.cos(perp) * (S.CAR_WIDTH * 0.28) * side
                oy = math.sin(perp) * (S.CAR_WIDTH * 0.28) * side
                mark = pygame.Surface((6, 6), pygame.SRCALPHA)
                pygame.draw.circle(mark, (15, 15, 15, alpha), (3, 3), 3)
                surf.blit(mark, (mx + ox - 3, my + oy - 3))

    def draw(self, surf):
        shadow = pygame.Surface((S.CAR_LENGTH, S.CAR_WIDTH), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 70), shadow.get_rect())
        rotated_shadow = pygame.transform.rotate(shadow, -self.heading)
        shadow_rect = rotated_shadow.get_rect(center=(self.x + 3, self.y + 4))
        surf.blit(rotated_shadow, shadow_rect)

        rotated = pygame.transform.rotate(self._surface, -self.heading)
        rect = rotated.get_rect(center=(self.x, self.y))
        surf.blit(rotated, rect)
