"""
Simple button-based menu system used for the main menu and
end-of-mission overlays. No external assets - everything is drawn.
"""

import pygame
from . import settings as S


class Button:
    def __init__(self, rect, text, value):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.value = value
        self.hovered = False

    def draw(self, surf, font):
        color = S.COL_ACCENT if self.hovered else S.COL_PANEL_BORDER
        bg = (50, 54, 64) if self.hovered else S.COL_PANEL
        pygame.draw.rect(surf, bg, self.rect, border_radius=10)
        pygame.draw.rect(surf, color, self.rect, 2, border_radius=10)
        label = font.render(self.text, True, S.COL_TEXT)
        surf.blit(label, label.get_rect(center=self.rect.center))

    def update_hover(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def clicked(self, mouse_pos, mouse_down):
        return mouse_down and self.rect.collidepoint(mouse_pos)


class MainMenu:
    def __init__(self, mission_registry):
        self.font_title = pygame.font.SysFont("arial", 58, bold=True)
        self.font_sub = pygame.font.SysFont("arial", 20)
        self.font_btn = pygame.font.SysFont("arial", 24, bold=True)
        self.font_desc = pygame.font.SysFont("arial", 16)

        labels = {
            "speed": "SPEED RUN",
            "parking": "VALET PARKING",
            "vip": "VIP ESCORT",
            "fuel": "FUEL EFFICIENCY",
        }
        self.buttons = []
        w, h, gap = 280, 64, 22
        total_h = len(mission_registry) * h + (len(mission_registry) - 1) * gap
        top = S.SCREEN_HEIGHT // 2 - total_h // 2 + 40
        x = S.SCREEN_WIDTH // 2 - w // 2
        for i, key in enumerate(mission_registry.keys()):
            rect = (x, top + i * (h + gap), w, h)
            self.buttons.append(Button(rect, labels.get(key, key.upper()), key))
        self.mission_registry = mission_registry

    def draw_and_handle(self, surf, mouse_pos, clicked):
        surf.fill(S.COL_BG)
        title = self.font_title.render("APEX DRIVE", True, S.COL_ACCENT)
        surf.blit(title, title.get_rect(center=(S.SCREEN_WIDTH // 2, 120)))
        sub = self.font_sub.render("Choose a mission to begin", True, S.COL_TEXT_DIM)
        surf.blit(sub, sub.get_rect(center=(S.SCREEN_WIDTH // 2, 170)))

        chosen = None
        for b in self.buttons:
            b.update_hover(mouse_pos)
            b.draw(surf, self.font_btn)
            if b.clicked(mouse_pos, clicked):
                chosen = b.value
            if b.hovered:
                cls = self.mission_registry[b.value]
                desc = self.font_desc.render(cls.description, True, S.COL_TEXT_DIM)
                surf.blit(desc, desc.get_rect(center=(S.SCREEN_WIDTH // 2, b.rect.bottom + 14)))

        self._draw_controls_footer(surf)
        return chosen

    def _draw_controls_footer(self, surf):
        lines = [
            "W/\u2191 throttle    S/\u2193 brake or reverse    A/D or \u2190/\u2192 steer",
            "G shift gear (Drive \u21c4 Reverse, must be nearly stopped)    Space handbrake    Esc menu",
        ]
        y = S.SCREEN_HEIGHT - 56
        for line in lines:
            text = self.font_desc.render(line, True, S.COL_TEXT_DIM)
            surf.blit(text, text.get_rect(center=(S.SCREEN_WIDTH // 2, y)))
            y += 22


def draw_end_overlay(surf, success, reason, retry_btn, menu_btn):
    overlay = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 10, 14, 190))
    surf.blit(overlay, (0, 0))

    font_big = pygame.font.SysFont("arial", 52, bold=True)
    font_small = pygame.font.SysFont("arial", 22)

    title = "MISSION COMPLETE" if success else "MISSION FAILED"
    color = S.COL_GOOD if success else S.COL_BAD
    t = font_big.render(title, True, color)
    surf.blit(t, t.get_rect(center=(S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 - 90)))

    if not success and reason:
        r = font_small.render(reason, True, S.COL_TEXT)
        surf.blit(r, r.get_rect(center=(S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 - 30)))

    retry_btn.draw(surf, pygame.font.SysFont("arial", 22, bold=True))
    menu_btn.draw(surf, pygame.font.SysFont("arial", 22, bold=True))
