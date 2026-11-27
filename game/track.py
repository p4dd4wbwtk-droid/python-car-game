"""
Track represented as a closed loop of waypoints (a rounded-rectangle circuit).

Anything that needs to know "where is the road" asks this class:
 - distance_from_center(x, y)      -> signed-ish lateral offset info for curb checks
 - closest_point_progress(x, y)    -> arclength progress along the loop
 - position_at(progress, lane_offset) -> (x, y, heading_deg) for AI cars
 - a rectangular "infield" area is exposed for the parking-lot mission
"""

import math
import pygame
from . import settings as S


def _rounded_rect_waypoints(cx, cy, half_w, half_h, corner_r, points_per_corner=14):
    """Build a closed loop of points tracing a rounded rectangle path."""
    pts = []

    def arc(center, start_deg, end_deg):
        for i in range(points_per_corner + 1):
            t = i / points_per_corner
            ang = math.radians(start_deg + (end_deg - start_deg) * t)
            pts.append((center[0] + corner_r * math.cos(ang),
                        center[1] + corner_r * math.sin(ang)))

    # corners centers
    tr = (cx + half_w - corner_r, cy - half_h + corner_r)
    br = (cx + half_w - corner_r, cy + half_h - corner_r)
    bl = (cx - half_w + corner_r, cy + half_h - corner_r)
    tl = (cx - half_w + corner_r, cy - half_h + corner_r)

    arc(tr, -90, 0)
    arc(br, 0, 90)
    arc(bl, 90, 180)
    arc(tl, 180, 270)

    return pts


class Track:
    def __init__(self):
        cx, cy = S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 + 10
        half_w = S.SCREEN_WIDTH // 2 - S.TRACK_MARGIN
        half_h = S.SCREEN_HEIGHT // 2 - S.TRACK_MARGIN
        corner_r = min(half_w, half_h) * 0.75

        self.center = (cx, cy)
        self.waypoints = _rounded_rect_waypoints(cx, cy, half_w, half_h, corner_r)
        self.n = len(self.waypoints)

        # precompute cumulative arc length for progress-based placement
        self.seg_len = []
        total = 0.0
        for i in range(self.n):
            a = self.waypoints[i]
            b = self.waypoints[(i + 1) % self.n]
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            self.seg_len.append(d)
            total += d
        self.total_length = total

        # Parking bay: a rectangle carved into the bottom-left infield area
        self.parking_bay = pygame.Rect(cx - half_w + 40, cy + 40, 150, 90)

        # VIP destination marker: far side of the loop from the player's
        # start point (progress 0, near the top edge), so the escort has
        # real distance to cover
        self.vip_destination = (cx + half_w - 90, cy + half_h - 90)

    # ---------- geometry helpers ----------

    def _segment_closest(self, i, x, y):
        """Closest point on segment i to (x,y). Returns (px, py, t, dist)."""
        a = self.waypoints[i]
        b = self.waypoints[(i + 1) % self.n]
        abx, aby = b[0] - a[0], b[1] - a[1]
        seg_len2 = abx * abx + aby * aby
        if seg_len2 == 0:
            t = 0.0
        else:
            t = ((x - a[0]) * abx + (y - a[1]) * aby) / seg_len2
            t = S.clamp(t, 0.0, 1.0)
        px, py = a[0] + abx * t, a[1] + aby * t
        dist = math.hypot(x - px, y - py)
        return px, py, t, dist

    def closest_info(self, x, y):
        """Find nearest segment, returning (seg_index, t, lateral_dist, progress)."""
        best = None
        for i in range(self.n):
            px, py, t, dist = self._segment_closest(i, x, y)
            if best is None or dist < best[3]:
                best = (i, t, dist, dist)
        i, t, dist, _ = best
        # progress = arc length up to this segment + t * seg length
        progress = sum(self.seg_len[:i]) + t * self.seg_len[i]
        return i, t, dist, progress

    def distance_from_center(self, x, y):
        """How far a point is from the track centerline (for curb detection)."""
        _, _, dist, _ = self.closest_info(x, y)
        return dist

    def is_on_road(self, x, y):
        # also allow points inside the parking bay / infield without penalty
        if self.parking_bay.inflate(20, 20).collidepoint(x, y):
            return True
        return self.distance_from_center(x, y) <= S.TRACK_WIDTH / 2

    def heading_at_segment(self, i):
        a = self.waypoints[i]
        b = self.waypoints[(i + 1) % self.n]
        return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))

    def position_at_progress(self, progress, lane_offset=0.0):
        """Given arclength progress (wraps), return (x, y, heading_deg)."""
        progress %= self.total_length
        acc = 0.0
        for i in range(self.n):
            seg = self.seg_len[i]
            if acc + seg >= progress or i == self.n - 1:
                t = 0.0 if seg == 0 else (progress - acc) / seg
                a = self.waypoints[i]
                b = self.waypoints[(i + 1) % self.n]
                x = a[0] + (b[0] - a[0]) * t
                y = a[1] + (b[1] - a[1]) * t
                heading = self.heading_at_segment(i)
                # offset perpendicular to heading (lane placement)
                nx = math.sin(math.radians(heading))
                ny = -math.cos(math.radians(heading))
                x += nx * lane_offset
                y += ny * lane_offset
                return x, y, heading
            acc += seg
        # fallback
        return self.waypoints[0][0], self.waypoints[0][1], 0.0

    # ---------- drawing ----------

    def draw(self, surf):
        surf.fill(S.COL_BG)
        # grass background with a subtle checker for texture
        tile = 64
        for yy in range(0, S.SCREEN_HEIGHT, tile):
            for xx in range(0, S.SCREEN_WIDTH, tile):
                c = S.COL_GRASS if ((xx // tile) + (yy // tile)) % 2 == 0 else S.COL_GRASS_DARK
                pygame.draw.rect(surf, c, (xx, yy, tile, tile))

        outer = [self._offset_point(i, S.TRACK_WIDTH / 2 + 10) for i in range(self.n)]
        inner = [self._offset_point(i, -(S.TRACK_WIDTH / 2 + 10)) for i in range(self.n)]

        # road surface
        road_outer = [self._offset_point(i, S.TRACK_WIDTH / 2) for i in range(self.n)]
        road_inner = [self._offset_point(i, -S.TRACK_WIDTH / 2) for i in range(self.n)]
        pygame.draw.polygon(surf, S.COL_ROAD, road_outer)
        pygame.draw.polygon(surf, S.COL_GRASS, road_inner)

        # curb stripes (alternating red/white) just outside/inside the road
        self._draw_curb(surf, S.TRACK_WIDTH / 2 + 4)
        self._draw_curb(surf, -(S.TRACK_WIDTH / 2 + 4))

        # lane divider (dashed)
        for i in range(0, self.n, 2):
            p1 = self.waypoints[i]
            p2 = self.waypoints[(i + 1) % self.n]
            pygame.draw.line(surf, S.COL_LANE_LINE, p1, p2, 3)

        # edge lines
        pygame.draw.lines(surf, S.COL_ROAD_EDGE, True, road_outer, 2)
        pygame.draw.lines(surf, S.COL_ROAD_EDGE, True, road_inner, 2)

        # parking bay
        pygame.draw.rect(surf, (70, 70, 78), self.parking_bay)
        pygame.draw.rect(surf, S.COL_ACCENT, self.parking_bay, 3)
        for k in range(1, 3):
            x = self.parking_bay.left + k * self.parking_bay.width // 3
            pygame.draw.line(surf, S.COL_CURB_WHITE,
                              (x, self.parking_bay.top), (x, self.parking_bay.bottom), 2)

        # VIP destination flag
        fx, fy = self.vip_destination
        pygame.draw.circle(surf, S.COL_ACCENT, (int(fx), int(fy)), 18, 3)
        pygame.draw.circle(surf, S.COL_ACCENT, (int(fx), int(fy)), 4)

    def _offset_point(self, i, offset):
        heading = self.heading_at_segment(i if i < self.n else 0)
        a = self.waypoints[i]
        nx = math.sin(math.radians(heading))
        ny = -math.cos(math.radians(heading))
        return (a[0] + nx * offset, a[1] + ny * offset)

    def _draw_curb(self, surf, offset):
        stripe = 3
        for i in range(0, self.n - stripe, stripe * 2):
            pts = [self._offset_point(j, offset) for j in range(i, min(i + stripe + 1, self.n))]
            if len(pts) >= 2:
                color = S.COL_CURB_RED if (i // stripe) % 2 == 0 else S.COL_CURB_WHITE
                pygame.draw.lines(surf, color, False, pts, 6)
