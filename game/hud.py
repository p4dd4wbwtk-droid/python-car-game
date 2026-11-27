"""
On-screen HUD: speedometer dial, gear indicator, and a mission info panel
with a progress bar. Kept purely presentational - reads state, draws it.
"""

import math
import pygame
from . import settings as S


class HUD:
    def __init__(self):
        self.font_big = pygame.font.SysFont("arial", 34, bold=True)
        self.font_mid = pygame.font.SysFont("arial", 22, bold=True)
        self.font_small = pygame.font.SysFont("arial", 16)
        self.font_tiny = pygame.font.SysFont("arial", 13)

    def draw(self, surf, player, mission):
        self._draw_speedometer(surf, player)
        self._draw_mission_panel(surf, mission)
        self._draw_controls_hint(surf)

    # ---- speedometer ----
    def _draw_speedometer(self, surf, player):
        cx, cy, r = 90, S.SCREEN_HEIGHT - 90, 70
        panel = pygame.Rect(cx - r - 14, cy - r - 14, (r + 14) * 2, (r + 14) * 2)
        self._panel_bg(surf, panel)

        start_ang, end_ang = 135, 405  # degrees, sweeping clockwise
        pygame.draw.arc(surf, S.COL_PANEL_BORDER,
                         (cx - r, cy - r, r * 2, r * 2),
                         math.radians(-end_ang), math.radians(-start_ang), 10)

        speed_ratio = min(1.0, player.speed_kmh / (S.MAX_SPEED_FORWARD * 0.18))
        needle_ang = math.radians(-(start_ang + (end_ang - start_ang) * speed_ratio))
        nx = cx + math.cos(needle_ang) * (r - 10)
        ny = cy + math.sin(needle_ang) * (r - 10)
        color = S.COL_GOOD if speed_ratio < 0.8 else S.COL_BAD
        pygame.draw.line(surf, color, (cx, cy), (nx, ny), 4)
        pygame.draw.circle(surf, S.COL_ACCENT, (cx, cy), 5)

        speed_text = self.font_big.render(f"{int(player.speed_kmh)}", True, S.COL_TEXT)
        surf.blit(speed_text, speed_text.get_rect(center=(cx, cy + 26)))
        unit_text = self.font_tiny.render("km/h", True, S.COL_TEXT_DIM)
        surf.blit(unit_text, unit_text.get_rect(center=(cx, cy + 48)))

        gear_color = S.COL_ACCENT if player.gear_flash else S.COL_TEXT
        gear_bg = pygame.Rect(cx - 22, cy - 46, 44, 30)
        pygame.draw.rect(surf, S.COL_PANEL, gear_bg, border_radius=6)
        pygame.draw.rect(surf, gear_color, gear_bg, 2, border_radius=6)
        gear_text = self.font_mid.render(player.gear, True, gear_color)
        surf.blit(gear_text, gear_text.get_rect(center=gear_bg.center))

    # ---- mission info panel ----
    def _draw_mission_panel(self, surf, mission):
        panel = pygame.Rect(S.SCREEN_WIDTH - 320, 20, 300, 26 + 30 * (len(mission.hud_lines()) + 1))
        self._panel_bg(surf, panel)

        title = self.font_mid.render(mission.name, True, S.COL_ACCENT)
        surf.blit(title, (panel.x + 16, panel.y + 10))

        y = panel.y + 44
        for label, value in mission.hud_lines():
            row = self.font_small.render(f"{label}", True, S.COL_TEXT_DIM)
            val = self.font_small.render(f"{value}", True, S.COL_TEXT)
            surf.blit(row, (panel.x + 16, y))
            surf.blit(val, (panel.right - 16 - val.get_width(), y))
            y += 26

        frac = mission.progress_fraction()
        if frac is not None:
            bar_rect = pygame.Rect(panel.x + 16, panel.bottom - 16, panel.width - 32, 8)
            pygame.draw.rect(surf, S.COL_PANEL_BORDER, bar_rect, border_radius=4)
            fill = bar_rect.copy()
            fill.width = int(bar_rect.width * S.clamp(frac, 0, 1))
            pygame.draw.rect(surf, S.COL_GOOD, fill, border_radius=4)

    def _draw_controls_hint(self, surf):
        text = self.font_tiny.render(
            "WASD/Arrows: drive   G: shift gear   Space: handbrake   Esc: menu",
            True, S.COL_TEXT_DIM)
        surf.blit(text, (16, S.SCREEN_HEIGHT - 24))

    def _panel_bg(self, surf, rect):
        s = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (*S.COL_PANEL, 210), s.get_rect(), border_radius=10)
        surf.blit(s, rect.topleft)
        pygame.draw.rect(surf, S.COL_PANEL_BORDER, rect, 2, border_radius=10)
