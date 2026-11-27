"""
Apex Drive - a top-down driving game built with pygame.

Run with:  python main.py

State machine: MENU -> PLAYING -> END_SCREEN -> (MENU | PLAYING)
"""

import sys
import pygame

from game import settings as S
from game.track import Track
from game.car import Car
from game.traffic import TrafficManager
from game.missions import MISSION_REGISTRY
from game.hud import HUD
from game.menu import MainMenu, Button, draw_end_overlay

MENU, PLAYING, END_SCREEN = "menu", "playing", "end"


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(S.TITLE)
        self.screen = pygame.display.set_mode((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.hud = HUD()
        self.main_menu = MainMenu(MISSION_REGISTRY)

        self.state = MENU
        self.track = None
        self.player = None
        self.traffic = None
        self.mission = None

        w, h, gap = 220, 56, 20
        cx = S.SCREEN_WIDTH // 2
        cy = S.SCREEN_HEIGHT // 2 + 40
        self.retry_btn = Button((cx - w - gap // 2, cy, w, h), "RETRY", "retry")
        self.menu_btn = Button((cx + gap // 2, cy, w, h), "MAIN MENU", "menu")

        self._g_prev_down = False

    def start_mission(self, key):
        self.track = Track()
        start_x, start_y, start_heading = self.track.position_at_progress(0, S.PLAYER_LANE_OFFSET)
        self.player = Car(start_x, start_y, start_heading)
        self.traffic = TrafficManager(self.track)
        self.mission = MISSION_REGISTRY[key]()
        self.mission.start(self.player, self.track)
        self.state = PLAYING

    def run(self):
        while True:
            dt = self.clock.tick(S.FPS) / 1000.0
            dt = min(dt, 1 / 20)  # clamp huge dt spikes (e.g. window drag)
            mouse_pos = pygame.mouse.get_pos()
            clicked = False

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit(0)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    clicked = True
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.state = MENU
                    if event.key == pygame.K_g and self.state == PLAYING:
                        self.player.try_shift_gear()

            if self.state == MENU:
                chosen = self.main_menu.draw_and_handle(self.screen, mouse_pos, clicked)
                if chosen:
                    self.start_mission(chosen)

            elif self.state == PLAYING:
                self._update_playing(dt)
                self._draw_playing()
                if self.mission.state != "running":
                    self.state = END_SCREEN

            elif self.state == END_SCREEN:
                self._draw_playing()
                success = self.mission.state == "success"
                draw_end_overlay(self.screen, success, self.mission.fail_reason,
                                  self.retry_btn, self.menu_btn)
                self.retry_btn.update_hover(mouse_pos)
                self.menu_btn.update_hover(mouse_pos)
                if self.retry_btn.clicked(mouse_pos, clicked):
                    self.start_mission(self._current_key())
                if self.menu_btn.clicked(mouse_pos, clicked):
                    self.state = MENU

            pygame.display.flip()

    def _current_key(self):
        for k, cls in MISSION_REGISTRY.items():
            if isinstance(self.mission, cls):
                return k
        return "speed"

    def _update_playing(self, dt):
        keys = pygame.key.get_pressed()
        self.player.handle_input(keys, dt)
        self.player.update(dt)
        self.traffic.update(dt)
        self.mission.update(dt, self.player, self.track, self.traffic)

    def _draw_playing(self):
        self.track.draw(self.screen)
        self.traffic.draw(self.screen)
        if hasattr(self.mission, "vip") and self.mission.vip is not None:
            self.mission.vip.draw(self.screen)
        self.player.draw_skidmarks(self.screen)
        self.player.draw(self.screen)
        self.hud.draw(self.screen, self.player, self.mission)


if __name__ == "__main__":
    Game().run()
