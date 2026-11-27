"""
AI traffic: cars that follow the track's centerline (offset into a lane)
at a randomly chosen cruising speed, wrapping around the loop forever.
"""

import math
import random
import pygame
from . import settings as S


class AICar:
    def __init__(self, track, progress, lane_offset, speed, color):
        self.track = track
        self.progress = progress
        self.lane_offset = lane_offset
        self.speed = speed
        self.color = color
        self.x, self.y, self.heading = track.position_at_progress(progress, lane_offset)
        self._surface = self._build_sprite()

    def _build_sprite(self):
        w, h = S.CAR_LENGTH, S.CAR_WIDTH
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(surf, self.color, (2, 2, w - 4, h - 4), border_radius=6)
        pygame.draw.rect(surf, (210, 225, 235), (w * 0.35, 4, w * 0.3, h - 8), border_radius=3)
        pygame.draw.rect(surf, (255, 250, 210), (w - 5, 3, 3, 5))
        pygame.draw.rect(surf, (255, 250, 210), (w - 5, h - 8, 3, 5))
        return surf

    def update(self, dt):
        self.progress += self.speed * dt
        self.progress %= self.track.total_length
        self.x, self.y, self.heading = self.track.position_at_progress(
            self.progress, self.lane_offset)

    def rect_center(self):
        return self.x, self.y

    def draw(self, surf):
        rotated = pygame.transform.rotate(self._surface, -self.heading)
        r = rotated.get_rect(center=(self.x, self.y))
        surf.blit(rotated, r)


class TrafficManager:
    """Owns a pool of AI cars spread around both lanes of the loop."""

    def __init__(self, track, count=S.AI_CAR_COUNT):
        self.track = track
        self.cars = []
        lanes = [-S.LANE_OFFSET, S.LANE_OFFSET]
        # spread cars evenly with jitter so they don't spawn stacked
        gap = track.total_length / (count / len(lanes))
        for i in range(count):
            lane = lanes[i % len(lanes)]
            # offset by half a gap so no car starts near progress 0, which is
            # where the player spawns
            base_progress = ((i // len(lanes)) + 0.5) * gap
            progress = (base_progress + random.uniform(-30, 30)) % track.total_length
            speed = random.uniform(S.AI_MIN_SPEED, S.AI_MAX_SPEED)
            # oncoming lane traffic drives the "other way" along the loop
            if lane < 0:
                speed = -speed
            color = random.choice(S.AI_CAR_COLORS)
            self.cars.append(AICar(track, progress, lane, speed, color))

    def update(self, dt):
        for c in self.cars:
            c.update(dt)

    def draw(self, surf):
        for c in self.cars:
            c.draw(surf)

    def check_collision(self, player_x, player_y, radius=S.CAR_COLLISION_RADIUS):
        for c in self.cars:
            if math.hypot(c.x - player_x, c.y - player_y) < radius:
                return True
        return False
