"""
Mission framework. Every mission implements:
    start(player, track)          -> called once when mission begins
    update(dt, player, track)     -> called every frame; may set self.state
    hud_lines()                   -> list of (label, value) strings for the HUD
    progress_fraction()           -> 0..1 for a progress bar, or None

Mission.state is one of: "running", "success", "failed"
Mission.fail_reason holds a short message to show on the game-over screen.
"""

import math
from . import settings as S
from .traffic import AICar


class Mission:
    name = "Mission"
    description = ""

    def __init__(self):
        self.state = "running"
        self.fail_reason = ""
        self.elapsed = 0.0

    def start(self, player, track):
        pass

    def update(self, dt, player, track, traffic):
        self.elapsed += dt

    def hud_lines(self):
        return []

    def progress_fraction(self):
        return None

    def _fail(self, reason):
        if self.state == "running":
            self.state = "failed"
            self.fail_reason = reason

    def _succeed(self):
        if self.state == "running":
            self.state = "success"


class SpeedMission(Mission):
    name = "Speed Run"
    description = f"Complete {S.SPEED_MISSION_LAPS} laps before time runs out."

    def __init__(self):
        super().__init__()
        self.laps_done = 0
        self.last_progress = 0.0
        self.time_limit = S.SPEED_MISSION_TIME_LIMIT

    def start(self, player, track):
        _, _, _, prog = track.closest_info(player.x, player.y)
        self.last_progress = prog
        self.total_length = track.total_length

    def update(self, dt, player, track, traffic):
        super().update(dt, player, track, traffic)
        _, _, lateral, prog = track.closest_info(player.x, player.y)

        if lateral > S.TRACK_WIDTH / 2 + 6:
            self._fail("You hit the curb!")
            return
        if traffic.check_collision(player.x, player.y):
            self._fail("Collision with traffic!")
            return

        # detect forward lap crossing (progress wrapped from near-end to near-zero)
        if self.last_progress > self.total_length * 0.8 and prog < self.total_length * 0.2:
            self.laps_done += 1
        self.last_progress = prog

        if self.laps_done >= S.SPEED_MISSION_LAPS:
            self._succeed()
            return

        if self.elapsed >= self.time_limit:
            self._fail("Out of time!")

    def hud_lines(self):
        remaining = max(0.0, self.time_limit - self.elapsed)
        return [
            ("LAP", f"{min(self.laps_done + 1, S.SPEED_MISSION_LAPS)}/{S.SPEED_MISSION_LAPS}"),
            ("TIME", f"{remaining:0.1f}s"),
        ]

    def progress_fraction(self):
        return self.laps_done / S.SPEED_MISSION_LAPS


class ParkingMission(Mission):
    name = "Valet Parking"
    description = "Park inside the marked bay without hitting the curb."

    def __init__(self):
        super().__init__()
        self.time_limit = S.PARKING_TIME_LIMIT
        self._settle_timer = 0.0

    def start(self, player, track):
        self.bay = track.parking_bay

    def update(self, dt, player, track, traffic):
        super().update(dt, player, track, traffic)
        _, _, lateral, _ = track.closest_info(player.x, player.y)
        in_bay_zone = self.bay.inflate(30, 30).collidepoint(player.x, player.y)

        # curb hit only counts on the actual road, not while maneuvering
        # near the bay
        if lateral > S.TRACK_WIDTH / 2 + 6 and not in_bay_zone:
            self._fail("You hit the curb!")
            return
        if traffic.check_collision(player.x, player.y):
            self._fail("Collision with traffic!")
            return

        inside = self.bay.collidepoint(player.x, player.y)
        slow_enough = abs(player.speed) < 20

        if inside and slow_enough:
            self._settle_timer += dt
            if self._settle_timer >= 1.2:
                self._succeed()
                return
        else:
            self._settle_timer = 0.0

        if self.elapsed >= self.time_limit:
            self._fail("Out of time!")

    def hud_lines(self):
        remaining = max(0.0, self.time_limit - self.elapsed)
        status = "PARKED!" if self._settle_timer > 0 else "Pull in & stop"
        return [("TIME", f"{remaining:0.1f}s"), ("STATUS", status)]

    def progress_fraction(self):
        return min(1.0, self._settle_timer / 1.2)


class VIPEscortMission(Mission):
    name = "VIP Escort"
    description = "Escort the VIP car to the marked destination."

    def __init__(self):
        super().__init__()
        self.time_limit = S.VIP_ESCORT_TIME_LIMIT
        self.vip = None
        self.target_progress = None
        self.arrived = False

    def start(self, player, track):
        _, _, _, prog = track.closest_info(player.x, player.y)
        lead = S.PLAYER_LANE_OFFSET
        vip_progress = (prog + 90) % track.total_length
        self.vip = AICar(track, vip_progress, lead, 120.0, S.COL_VIP_BODY)
        _, _, _, self.target_progress = track.closest_info(*track.vip_destination)
        self.total_length = track.total_length
        self._dest = track.vip_destination

    def update(self, dt, player, track, traffic):
        super().update(dt, player, track, traffic)
        self.vip.update(dt)

        _, _, lateral, _ = track.closest_info(player.x, player.y)
        if lateral > S.TRACK_WIDTH / 2 + 6:
            self._fail("You hit the curb!")
            return
        if traffic.check_collision(player.x, player.y):
            self._fail("Collision with traffic!")
            return

        dist_to_vip = math.hypot(self.vip.x - player.x, self.vip.y - player.y)
        if dist_to_vip > S.VIP_MAX_FOLLOW_DISTANCE:
            self._fail("You lost the VIP!")
            return

        dist_to_dest = math.hypot(self.vip.x - track.vip_destination[0],
                                   self.vip.y - track.vip_destination[1])
        if dist_to_dest < 40:
            self._succeed()
            return

        if self.elapsed >= self.time_limit:
            self._fail("Out of time!")

    def hud_lines(self):
        remaining = max(0.0, self.time_limit - self.elapsed)
        dest = getattr(self, "_dest", (0, 0))
        dist = math.hypot(self.vip.x - dest[0], self.vip.y - dest[1]) if self.vip else 0
        return [("TIME", f"{remaining:0.1f}s"), ("VIP DIST", f"{int(dist)}px")]

    def progress_fraction(self):
        return None


class FuelEfficiencyMission(Mission):
    name = "Fuel Efficiency"
    description = f"Complete {S.FUEL_MISSION_LAPS} laps without running out of fuel."

    def __init__(self):
        super().__init__()
        self.fuel = S.FUEL_START
        self.laps_done = 0
        self.last_progress = 0.0

    def start(self, player, track):
        _, _, _, prog = track.closest_info(player.x, player.y)
        self.last_progress = prog
        self.total_length = track.total_length

    def update(self, dt, player, track, traffic):
        super().update(dt, player, track, traffic)
        _, _, lateral, prog = track.closest_info(player.x, player.y)

        if lateral > S.TRACK_WIDTH / 2 + 6:
            self._fail("You hit the curb!")
            return
        if traffic.check_collision(player.x, player.y):
            self._fail("Collision with traffic!")
            return

        # fuel burns faster with harder throttle and higher speed
        speed_ratio = abs(player.speed) / S.MAX_SPEED_FORWARD
        burn = S.FUEL_CONSUMPTION_IDLE + player.throttle_input * S.FUEL_CONSUMPTION_PER_THROTTLE * (0.4 + speed_ratio)
        self.fuel -= burn * dt
        self.fuel = max(0.0, self.fuel)

        if self.last_progress > self.total_length * 0.8 and prog < self.total_length * 0.2:
            self.laps_done += 1
        self.last_progress = prog

        if self.laps_done >= S.FUEL_MISSION_LAPS:
            self._succeed()
            return
        if self.fuel <= 0:
            self._fail("Out of fuel!")

    def hud_lines(self):
        return [
            ("LAP", f"{min(self.laps_done + 1, S.FUEL_MISSION_LAPS)}/{S.FUEL_MISSION_LAPS}"),
            ("FUEL", f"{self.fuel:0.0f}%"),
        ]

    def progress_fraction(self):
        return self.fuel / S.FUEL_START


MISSION_REGISTRY = {
    "speed": SpeedMission,
    "parking": ParkingMission,
    "vip": VIPEscortMission,
    "fuel": FuelEfficiencyMission,
}
