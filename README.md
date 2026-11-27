# Apex Drive

A top-down driving game built with **pygame**, featuring realistic-feeling
vehicle physics, AI traffic, collision detection, and four mission modes.

## Setup

```bash
pip install pygame
python main.py
```

Requires Python 3.9+ and pygame 2.x. No other assets or dependencies needed —
everything (cars, road, curbs, HUD) is drawn with pygame's own shapes.

## Controls

| Key                | Action                          |
|--------------------|----------------------------------|
| `W` / `↑`          | Throttle                        |
| `S` / `↓`          | Brake (or reverse, if in gear R)|
| `A` / `←`, `D` / `→` | Steer left / right             |
| `G`                | Shift gear (Drive ⇄ Reverse)    |
| `Space`            | Handbrake                       |
| `Esc`              | Return to main menu             |

You must be nearly stopped to shift gears — just like a real car, you can't
throw it into reverse while rolling forward.

## Missions

- **Speed Run** — complete 2 laps of the circuit before the clock runs out.
- **Valet Parking** — pull into the marked bay and come to a full stop,
  without clipping the curb, before time expires.
- **VIP Escort** — stay close behind the VIP car as it drives to its
  destination. Falling too far behind, or crashing, ends the mission.
- **Fuel Efficiency** — finish 2 laps before your fuel tank runs dry. Heavy
  throttle burns fuel faster, so smooth, steady driving is rewarded.

Any mission ends immediately if you clip the curb or collide with traffic.

## Project structure

```
main.py                 Game loop and state machine (menu / playing / end screen)
game/
  settings.py           All tunable constants (physics, colors, mission rules)
  car.py                Player vehicle: acceleration, braking, steering, gears
  traffic.py            AI traffic cars that cruise the track lanes
  track.py               Track geometry, curb/road detection, drawing
  missions.py            The four mission classes and win/lose logic
  hud.py                  Speedometer, gear indicator, mission panel
  menu.py                 Main menu and end-of-mission overlay
```

## Notes on the physics model

The car uses a simplified kinematic model: steering angle changes the car's
heading at a rate that scales with current speed (so a stopped car turns
slowly, just like easing off a tight parking maneuver, while a fast car needs
a wider line through corners). This means **you'll need to brake before sharp
corners** — flooring it through every turn will put you in the grass. Traffic
drives in the same direction as you in one lane and oncoming in the other;
watch out when overtaking.

## Extending it

Everything is deliberately modular:
- Add a new mission by subclassing `Mission` in `missions.py` and registering
  it in `MISSION_REGISTRY`.
- Tune the feel of driving by adjusting the constants at the top of
  `settings.py` (acceleration, max speed, turn rate, etc.) rather than hunting
  through the physics code.
- The track is generated procedurally from a handful of waypoints in
  `track.py`, so you can reshape the circuit by changing the corner radius or
  margins without touching drawing code.
