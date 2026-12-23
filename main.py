"""Sinek Avlama Oyunu (Fly Swatter) - Pygame Arcade Game."""

from __future__ import annotations

import array
import json
import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pygame

# --- Configuration Constants ---
WINDOW_WIDTH = 960
WINDOW_HEIGHT = 640
FPS = 60
GAME_DURATION_SECONDS = 60.0
HUD_HEIGHT = 76
HIGH_SCORE_FILE = Path(__file__).with_name("high_score.json")

# --- Color Palette ---
COLOR_BG_TOP = (244, 248, 236)
COLOR_BG_BOTTOM = (224, 238, 212)
COLOR_GRID_LINE = (212, 228, 198)
COLOR_HUD_BG = (34, 44, 40)
COLOR_HUD_BORDER = (62, 82, 72)
COLOR_TEXT_LIGHT = (245, 250, 246)
COLOR_TEXT_MUTED = (182, 198, 188)
COLOR_TEXT_DARK = (32, 42, 38)
COLOR_ACCENT_GREEN = (74, 196, 118)
COLOR_ACCENT_GOLD = (245, 194, 48)
COLOR_ACCENT_RED = (232, 78, 78)
COLOR_ACCENT_BLUE = (72, 162, 235)
COLOR_PANEL_BG = (255, 255, 255)


class SoundBank:
    """Generates retro-crisp procedural PCM sound effects without external assets."""

    def __init__(self) -> None:
        self.enabled = False
        self.muted = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._build_sounds()
        except pygame.error:
            self.enabled = False

    def _build_sounds(self) -> None:
        self.sounds["hit"] = self._synth_hit()
        self.sounds["gold"] = self._synth_gold()
        self.sounds["miss"] = self._synth_miss()
        self.sounds["bee"] = self._synth_bee()
        self.sounds["gameover"] = self._synth_gameover()

    @staticmethod
    def _make_sound(samples: list[int]) -> pygame.mixer.Sound:
        buf = array.array("h", samples)
        return pygame.mixer.Sound(buffer=buf)

    def _synth_hit(self) -> pygame.mixer.Sound:
        sr = 22050
        duration = 0.14
        n = int(sr * duration)
        rng = random.Random(42)
        samples: list[int] = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 28.0)
            noise = rng.uniform(-1.0, 1.0) * math.exp(-t * 55.0)
            tone = math.sin(2.0 * math.pi * (520.0 + 380.0 * t * 6.0) * t)
            val = (0.55 * noise + 0.45 * tone) * env * 18000
            samples.append(max(-32767, min(32767, int(val))))
        return self._make_sound(samples)

    def _synth_gold(self) -> pygame.mixer.Sound:
        sr = 22050
        notes = [659.25, 880.0, 1174.66]
        samples: list[int] = []
        for freq in notes:
            n = int(sr * 0.065)
            for i in range(n):
                t = i / sr
                env = math.exp(-t * 16.0)
                val = math.sin(2.0 * math.pi * freq * t) * env * 16500
                samples.append(max(-32767, min(32767, int(val))))
        return self._make_sound(samples)

    def _synth_miss(self) -> pygame.mixer.Sound:
        sr = 22050
        n = int(sr * 0.09)
        rng = random.Random(99)
        samples: list[int] = []
        for i in range(n):
            t = i / sr
            env = math.sin(math.pi * (i / n)) * math.exp(-t * 12.0)
            whoosh = rng.uniform(-0.7, 0.7) * 0.4 + math.sin(2.0 * math.pi * (240.0 - 900.0 * t) * t) * 0.6
            val = whoosh * env * 11000
            samples.append(max(-32767, min(32767, int(val))))
        return self._make_sound(samples)

    def _synth_bee(self) -> pygame.mixer.Sound:
        sr = 22050
        n = int(sr * 0.24)
        samples: list[int] = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 8.0)
            freq = 165.0 - 180.0 * t
            raw = math.sin(2.0 * math.pi * freq * t) + 0.5 * math.sin(2.0 * math.pi * (freq * 2.0) * t)
            val = raw * env * 14000
            samples.append(max(-32767, min(32767, int(val))))
        return self._make_sound(samples)

    def _synth_gameover(self) -> pygame.mixer.Sound:
        sr = 22050
        notes = [523.25, 440.0, 392.0, 329.63]
        samples: list[int] = []
        for idx, freq in enumerate(notes):
            dur = 0.11 if idx < 3 else 0.25
            n = int(sr * dur)
            for i in range(n):
                t = i / sr
                env = math.exp(-t * 7.5)
                val = math.sin(2.0 * math.pi * freq * t) * env * 14500
                samples.append(max(-32767, min(32767, int(val))))
        return self._make_sound(samples)

    def play(self, name: str) -> None:
        if self.enabled and not self.muted and name in self.sounds:
            self.sounds[name].play()

    def toggle_mute(self) -> None:
        self.muted = not self.muted


@dataclass
class Fly:
    """Represents a target insect moving across the playfield."""

    x: float
    y: float
    vx: float
    vy: float
    radius: float
    kind: str  # "normal", "gold", "bee"
    points: int
    lifetime: float
    age: float = 0.0
    wing_phase: float = field(default_factory=lambda: random.uniform(0.0, math.tau))
    turn_timer: float = field(default_factory=lambda: random.uniform(0.35, 1.1))

    @property
    def expired(self) -> bool:
        return self.age >= self.lifetime

    def update(self, dt: float) -> None:
        self.age += dt
        self.wing_phase += dt * (44.0 if self.kind == "gold" else 34.0)
        self.turn_timer -= dt

        if self.turn_timer <= 0.0:
            speed = math.hypot(self.vx, self.vy)
            angle = math.atan2(self.vy, self.vx) + random.uniform(-1.3, 1.3)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
            self.turn_timer = random.uniform(0.3, 0.95) if self.kind == "gold" else random.uniform(0.45, 1.35)

        # Subtle organic jitter
        jitter = 160.0 if self.kind == "gold" else 90.0
        self.vx += random.uniform(-jitter, jitter) * dt
        self.vy += random.uniform(-jitter, jitter) * dt

        # Clamp speed to a balanced range
        min_speed = 150.0 if self.kind == "gold" else 95.0
        max_speed = 340.0 if self.kind == "gold" else 230.0
        speed = math.hypot(self.vx, self.vy)
        if speed > max_speed:
            scale = max_speed / speed
            self.vx *= scale
            self.vy *= scale
        elif speed < min_speed and speed > 1e-3:
            scale = min_speed / speed
            self.vx *= scale
            self.vy *= scale

        self.x += self.vx * dt
        self.y += self.vy * dt

        margin = self.radius + 12.0
        top_bound = HUD_HEIGHT + margin
        if self.x < margin:
            self.x = margin
            self.vx = abs(self.vx)
        elif self.x > WINDOW_WIDTH - margin:
            self.x = WINDOW_WIDTH - margin
            self.vx = -abs(self.vx)

        if self.y < top_bound:
            self.y = top_bound
            self.vy = abs(self.vy)
        elif self.y > WINDOW_HEIGHT - margin:
            self.y = WINDOW_HEIGHT - margin
            self.vy = -abs(self.vy)

    def contains_point(self, px: float, py: float, hit_padding: float = 10.0) -> bool:
        return math.hypot(self.x - px, self.y - py) <= (self.radius + hit_padding)

    def draw(self, surface: pygame.Surface) -> None:
        ix, iy = int(self.x), int(self.y)
        r = int(self.radius)

        # Fade-out warning near end of lifetime
        remaining = self.lifetime - self.age
        if remaining < 0.8 and int(self.age * 16) % 2 == 0:
            return

        # Soft drop shadow
        shadow_surf = pygame.Surface((r * 3, r * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 38), (4, r // 2, r * 2, r))
        surface.blit(shadow_surf, (ix - r - 2, iy + r // 2))

        # Flapping wings
        wing_flap = math.sin(self.wing_phase) * 0.45
        wing_color = (235, 248, 255, 190) if self.kind != "gold" else (255, 250, 210, 210)
        wing_surf = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
        cx, cy = r * 2, r * 2
        wing_w = int(r * 1.15)
        wing_h = max(6, int(r * (0.65 + wing_flap * 0.35)))
        pygame.draw.ellipse(wing_surf, wing_color, (cx - wing_w - 2, cy - wing_h - 4, wing_w, wing_h))
        pygame.draw.ellipse(wing_surf, wing_color, (cx + 2, cy - wing_h - 4, wing_w, wing_h))
        pygame.draw.ellipse(wing_surf, (170, 195, 210, 160), (cx - wing_w - 2, cy - wing_h - 4, wing_w, wing_h), 1)
        pygame.draw.ellipse(wing_surf, (170, 195, 210, 160), (cx + 2, cy - wing_h - 4, wing_w, wing_h), 1)
        surface.blit(wing_surf, (ix - cx, iy - cy))

        # Body by insect type
        if self.kind == "gold":
            # Sparkle halo
            halo_r = int(r * (1.35 + 0.15 * math.sin(self.age * 12.0)))
            halo_surf = pygame.Surface((halo_r * 2 + 4, halo_r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(halo_surf, (255, 215, 64, 75), (halo_r + 2, halo_r + 2), halo_r)
            surface.blit(halo_surf, (ix - halo_r - 2, iy - halo_r - 2))

            pygame.draw.ellipse(surface, (218, 158, 16), (ix - r, iy - int(r * 0.75), r * 2, int(r * 1.5)))
            pygame.draw.ellipse(surface, (255, 218, 72), (ix - r + 2, iy - int(r * 0.65), r * 2 - 4, int(r * 1.25)))
            eye_color = (255, 255, 255)
        elif self.kind == "bee":
            pygame.draw.ellipse(surface, (245, 196, 24), (ix - r, iy - int(r * 0.8), r * 2, int(r * 1.6)))
            # Black stripes
            for offset in (-r // 2, 0, r // 2):
                pygame.draw.line(
                    surface,
                    (28, 24, 20),
                    (ix + offset, iy - int(r * 0.72)),
                    (ix + offset, iy + int(r * 0.72)),
                    4,
                )
            pygame.draw.ellipse(surface, (28, 24, 20), (ix - r, iy - int(r * 0.8), r * 2, int(r * 1.6)), 2)
            eye_color = (232, 60, 60)
        else:
            pygame.draw.ellipse(surface, (42, 46, 52), (ix - r, iy - int(r * 0.75), r * 2, int(r * 1.5)))
            pygame.draw.ellipse(surface, (74, 82, 92), (ix - r + 3, iy - int(r * 0.6), r * 2 - 6, int(r * 0.9)))
            eye_color = (218, 58, 58)

        # Head + Eyes facing movement direction
        facing = 1 if self.vx >= 0 else -1
        head_x = ix + facing * int(r * 0.82)
        head_y = iy - 2
        pygame.draw.circle(surface, (30, 32, 36), (head_x, head_y), max(5, r // 2))
        pygame.draw.circle(surface, eye_color, (head_x + facing * 2, head_y - 3), max(3, r // 4))
        pygame.draw.circle(surface, eye_color, (head_x + facing * 2, head_y + 3), max(3, r // 4))


@dataclass
class Particle:
    """Visual burst particle created on hit or miss."""

    x: float
    y: float
    vx: float
    vy: float
    radius: float
    color: tuple[int, int, int]
    lifetime: float
    age: float = 0.0

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime

    def update(self, dt: float) -> None:
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 320.0 * dt
        self.vx *= 0.96

    def draw(self, surface: pygame.Surface) -> None:
        progress = self.age / self.lifetime
        alpha = max(0, int(255 * (1.0 - progress)))
        r = max(1, int(self.radius * (1.0 - progress * 0.55)))
        psurf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(psurf, (*self.color, alpha), (r + 1, r + 1), r)
        surface.blit(psurf, (int(self.x) - r - 1, int(self.y) - r - 1))


@dataclass
class Shockwave:
    """Expanding circular ring on swatter click."""

    x: float
    y: float
    color: tuple[int, int, int]
    max_radius: float = 46.0
    lifetime: float = 0.25
    age: float = 0.0

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime

    def update(self, dt: float) -> None:
        self.age += dt

    def draw(self, surface: pygame.Surface) -> None:
        progress = self.age / self.lifetime
        radius = int(10 + (self.max_radius - 10) * progress)
        alpha = max(0, int(220 * (1.0 - progress)))
        ring_surf = pygame.Surface((radius * 2 + 6, radius * 2 + 6), pygame.SRCALPHA)
        pygame.draw.circle(ring_surf, (*self.color, alpha), (radius + 3, radius + 3), radius, 3)
        surface.blit(ring_surf, (int(self.x) - radius - 3, int(self.y) - radius - 3))


@dataclass
class FloatingText:
    """Score popup text rising and fading from the hit location."""

    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    lifetime: float = 0.85
    age: float = 0.0

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime

    def update(self, dt: float) -> None:
        self.age += dt
        self.y -= 55.0 * dt

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        alpha = max(0, int(255 * (1.0 - self.age / self.lifetime)))
        rendered = font.render(self.text, True, self.color)
        shadow = font.render(self.text, True, (25, 30, 28))
        rendered.set_alpha(alpha)
        shadow.set_alpha(alpha)
        rect = rendered.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(shadow, (rect.x + 2, rect.y + 2))
        surface.blit(rendered, rect)


def load_high_score() -> int:
    try:
        if HIGH_SCORE_FILE.exists():
            data = json.loads(HIGH_SCORE_FILE.read_text(encoding="utf-8"))
            return max(0, int(data.get("high_score", 0)))
    except (OSError, ValueError, TypeError):
        pass
    return 0


def save_high_score(score: int) -> None:
    try:
        HIGH_SCORE_FILE.write_text(json.dumps({"high_score": score}, indent=2), encoding="utf-8")
    except OSError:
        pass


def build_background() -> pygame.Surface:
    """Pre-renders a clean pastel gradient with a subtle grid pattern."""
    bg = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    for y in range(WINDOW_HEIGHT):
        t = y / max(1, WINDOW_HEIGHT - 1)
        r = int(COLOR_BG_TOP[0] + (COLOR_BG_BOTTOM[0] - COLOR_BG_TOP[0]) * t)
        g = int(COLOR_BG_TOP[1] + (COLOR_BG_BOTTOM[1] - COLOR_BG_TOP[1]) * t)
        b = int(COLOR_BG_TOP[2] + (COLOR_BG_BOTTOM[2] - COLOR_BG_TOP[2]) * t)
        pygame.draw.line(bg, (r, g, b), (0, y), (WINDOW_WIDTH, y))

    step = 48
    for x in range(0, WINDOW_WIDTH, step):
        pygame.draw.line(bg, COLOR_GRID_LINE, (x, HUD_HEIGHT), (x, WINDOW_HEIGHT), 1)
    for y in range(HUD_HEIGHT, WINDOW_HEIGHT, step):
        pygame.draw.line(bg, COLOR_GRID_LINE, (0, y), (WINDOW_WIDTH, y), 1)
    return bg


def draw_swatter(surface: pygame.Surface, pos: tuple[int, int], swat_timer: float) -> None:
    """Draws a custom animated fly swatter centered at the cursor position."""
    mx, my = pos
    scale = 0.84 if swat_timer > 0.0 else 1.0
    head_w = int(42 * scale)
    head_h = int(48 * scale)

    # Handle
    handle_start = (mx + int(10 * scale), my + int(22 * scale))
    handle_end = (mx + int(34 * scale), my + int(76 * scale))
    pygame.draw.line(surface, (46, 128, 86), handle_start, handle_end, 7)
    pygame.draw.line(surface, (74, 184, 126), handle_start, handle_end, 3)

    # Mesh head
    head_rect = pygame.Rect(mx - head_w // 2, my - head_h // 2, head_w, head_h)
    mesh_surf = pygame.Surface((head_w + 4, head_h + 4), pygame.SRCALPHA)
    pygame.draw.rect(mesh_surf, (62, 168, 112, 110), (2, 2, head_w, head_h), border_radius=8)
    for gx in range(8, head_w, 8):
        pygame.draw.line(mesh_surf, (38, 112, 74, 175), (gx + 2, 4), (gx + 2, head_h), 1)
    for gy in range(8, head_h, 8):
        pygame.draw.line(mesh_surf, (38, 112, 74, 175), (4, gy + 2), (head_w, gy + 2), 1)
    pygame.draw.rect(mesh_surf, (32, 98, 64, 240), (2, 2, head_w, head_h), width=3, border_radius=8)
    surface.blit(mesh_surf, (head_rect.x - 2, head_rect.y - 2))


class FlySwatterGame:
    """Main game controller managing state, entities, rendering, and input."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Sinek Avlama Oyunu")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.background = build_background()
        self.sounds = SoundBank()

        self.font_title = pygame.font.SysFont("segoeui", 52, bold=True)
        self.font_large = pygame.font.SysFont("segoeui", 32, bold=True)
        self.font_hud = pygame.font.SysFont("segoeui", 22, bold=True)
        self.font_body = pygame.font.SysFont("segoeui", 19)
        self.font_small = pygame.font.SysFont("segoeui", 15, bold=True)

        self.state = "menu"  # "menu", "playing", "paused", "gameover"
        self.high_score = load_high_score()
        self.is_new_record = False

        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.hits = 0
        self.clicks = 0
        self.time_left = GAME_DURATION_SECONDS

        self.flies: list[Fly] = []
        self.particles: list[Particle] = []
        self.shockwaves: list[Shockwave] = []
        self.floating_texts: list[FloatingText] = []

        self.spawn_timer = 0.0
        self.swat_timer = 0.0
        self.shake_timer = 0.0
        self.shake_magnitude = 0.0

        self.play_button = pygame.Rect(WINDOW_WIDTH // 2 - 125, WINDOW_HEIGHT - 135, 250, 56)

    def start_new_game(self) -> None:
        self.state = "playing"
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.hits = 0
        self.clicks = 0
        self.time_left = GAME_DURATION_SECONDS
        self.is_new_record = False
        self.flies.clear()
        self.particles.clear()
        self.shockwaves.clear()
        self.floating_texts.clear()
        self.spawn_timer = 0.1
        self.swat_timer = 0.0
        self.shake_timer = 0.0
        pygame.mouse.set_visible(False)

        for _ in range(3):
            self.spawn_fly(force_kind="normal")

    def spawn_fly(self, force_kind: str | None = None) -> None:
        elapsed_ratio = 1.0 - (self.time_left / GAME_DURATION_SECONDS)
        if force_kind is not None:
            kind = force_kind
        else:
            roll = random.random()
            if roll < 0.14:
                kind = "gold"
            elif roll < 0.28:
                kind = "bee"
            else:
                kind = "normal"

        margin = 48
        x = random.uniform(margin, WINDOW_WIDTH - margin)
        y = random.uniform(HUD_HEIGHT + margin, WINDOW_HEIGHT - margin)
        angle = random.uniform(0.0, math.tau)

        if kind == "gold":
            speed = random.uniform(210.0, 290.0) + elapsed_ratio * 55.0
            radius = 15.0
            points = 30
            lifetime = 4.2
        elif kind == "bee":
            speed = random.uniform(115.0, 175.0) + elapsed_ratio * 45.0
            radius = 19.0
            points = -15
            lifetime = 6.5
        else:
            speed = random.uniform(120.0, 185.0) + elapsed_ratio * 65.0
            radius = 18.0
            points = 10
            lifetime = 7.5

        self.flies.append(
            Fly(
                x=x,
                y=y,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                radius=radius,
                kind=kind,
                points=points,
                lifetime=lifetime,
            )
        )

    def spawn_particles(self, x: float, y: float, color: tuple[int, int, int], count: int) -> None:
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            speed = random.uniform(60.0, 250.0)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed - 40.0,
                    radius=random.uniform(3.0, 7.0),
                    color=color,
                    lifetime=random.uniform(0.28, 0.55),
                )
            )

    def handle_swat(self, pos: tuple[int, int]) -> None:
        px, py = pos
        if py < HUD_HEIGHT:
            return

        self.clicks += 1
        self.swat_timer = 0.12

        # Check top-most drawn fly first
        hit_index: int | None = None
        for idx in range(len(self.flies) - 1, -1, -1):
            if self.flies[idx].contains_point(px, py):
                hit_index = idx
                break

        if hit_index is None:
            self.combo = 0
            self.sounds.play("miss")
            self.shockwaves.append(Shockwave(px, py, (145, 165, 152), max_radius=34.0))
            self.spawn_particles(px, py, (160, 180, 166), 5)
            return

        fly = self.flies.pop(hit_index)
        if fly.kind == "bee":
            self.combo = 0
            self.score = max(0, self.score + fly.points)
            self.sounds.play("bee")
            self.shake_timer = 0.22
            self.shake_magnitude = 8.0
            self.shockwaves.append(Shockwave(fly.x, fly.y, COLOR_ACCENT_RED, max_radius=56.0))
            self.spawn_particles(fly.x, fly.y, COLOR_ACCENT_RED, 18)
            self.floating_texts.append(FloatingText(fly.x, fly.y, "-15 ARII!", COLOR_ACCENT_RED))
            return

        self.hits += 1
        self.combo += 1
        self.max_combo = max(self.max_combo, self.combo)
        multiplier = min(5, 1 + (self.combo - 1) // 3)
        gained = fly.points * multiplier
        self.score += gained

        if fly.kind == "gold":
            self.sounds.play("gold")
            self.shake_timer = 0.14
            self.shake_magnitude = 5.0
            self.shockwaves.append(Shockwave(fly.x, fly.y, COLOR_ACCENT_GOLD, max_radius=62.0))
            self.spawn_particles(fly.x, fly.y, COLOR_ACCENT_GOLD, 22)
            label = f"+{gained} ALTIN!" if multiplier == 1 else f"+{gained} x{multiplier}!"
            self.floating_texts.append(FloatingText(fly.x, fly.y, label, (215, 148, 12)))
        else:
            self.sounds.play("hit")
            self.shockwaves.append(Shockwave(fly.x, fly.y, COLOR_ACCENT_GREEN, max_radius=46.0))
            self.spawn_particles(fly.x, fly.y, COLOR_ACCENT_GREEN, 14)
            label = f"+{gained}" if multiplier == 1 else f"+{gained} (x{multiplier})"
            self.floating_texts.append(FloatingText(fly.x, fly.y, label, (32, 138, 72)))

    def finish_game(self) -> None:
        self.state = "gameover"
        pygame.mouse.set_visible(True)
        self.sounds.play("gameover")
        if self.score > self.high_score:
            self.high_score = self.score
            self.is_new_record = True
            save_high_score(self.high_score)

    def update(self, dt: float) -> None:
        if self.swat_timer > 0.0:
            self.swat_timer = max(0.0, self.swat_timer - dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)

        if self.state != "playing":
            return

        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left <= 0.0:
            self.finish_game()
            return

        # Dynamic spawn rate & max concurrent flies
        elapsed_ratio = 1.0 - (self.time_left / GAME_DURATION_SECONDS)
        max_flies = 5 + int(elapsed_ratio * 5)
        spawn_interval = max(0.38, 1.05 - elapsed_ratio * 0.55)

        self.spawn_timer -= dt
        if self.spawn_timer <= 0.0 and len(self.flies) < max_flies:
            self.spawn_fly()
            self.spawn_timer = spawn_interval

        for fly in self.flies:
            fly.update(dt)
        self.flies = [f for f in self.flies if not f.expired]

        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]

        for s in self.shockwaves:
            s.update(dt)
        self.shockwaves = [s for s in self.shockwaves if s.alive]

        for ft in self.floating_texts:
            ft.update(dt)
        self.floating_texts = [ft for ft in self.floating_texts if ft.alive]

    def draw_hud(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, COLOR_HUD_BG, (0, 0, WINDOW_WIDTH, HUD_HEIGHT))
        pygame.draw.line(surface, COLOR_HUD_BORDER, (0, HUD_HEIGHT - 1), (WINDOW_WIDTH, HUD_HEIGHT - 1), 2)

        # Score
        score_text = self.font_hud.render(f"SKOR: {self.score}", True, COLOR_TEXT_LIGHT)
        surface.blit(score_text, (22, 14))
        best_text = self.font_small.render(f"REKOR: {max(self.high_score, self.score)}", True, COLOR_ACCENT_GOLD)
        surface.blit(best_text, (22, 46))

        # Combo & Accuracy
        multiplier = min(5, 1 + max(0, self.combo - 1) // 3) if self.combo > 0 else 1
        combo_color = COLOR_ACCENT_GOLD if multiplier >= 3 else COLOR_ACCENT_GREEN if self.combo >= 2 else COLOR_TEXT_MUTED
        combo_text = self.font_hud.render(f"KOMBO: {self.combo} (x{multiplier})", True, combo_color)
        surface.blit(combo_text, (215, 14))
        accuracy = int((self.hits / self.clicks) * 100) if self.clicks > 0 else 100
        acc_text = self.font_small.render(f"İSABET: %{accuracy}  |  AV: {self.hits}", True, COLOR_TEXT_MUTED)
        surface.blit(acc_text, (215, 46))

        # Timer + Progress Bar
        urgent = self.time_left <= 10.0 and int(self.time_left * 4) % 2 == 0
        timer_color = COLOR_ACCENT_RED if urgent else COLOR_TEXT_LIGHT
        timer_label = self.font_hud.render(f"SÜRE: {math.ceil(self.time_left):02d} sn", True, timer_color)
        surface.blit(timer_label, (560, 12))

        bar_rect = pygame.Rect(560, 46, 220, 14)
        pygame.draw.rect(surface, (54, 68, 62), bar_rect, border_radius=7)
        ratio = max(0.0, min(1.0, self.time_left / GAME_DURATION_SECONDS))
        fill_w = int(bar_rect.width * ratio)
        bar_color = COLOR_ACCENT_RED if self.time_left <= 10.0 else COLOR_ACCENT_GOLD if self.time_left <= 25.0 else COLOR_ACCENT_GREEN
        if fill_w > 0:
            pygame.draw.rect(surface, bar_color, (bar_rect.x, bar_rect.y, fill_w, bar_rect.height), border_radius=7)

        # Controls hint & Mute status
        mute_label = "SES: KAPALI (M)" if self.sounds.muted or not self.sounds.enabled else "SES: AÇIK (M)"
        mute_surf = self.font_small.render(mute_label, True, COLOR_TEXT_MUTED)
        surface.blit(mute_surf, (WINDOW_WIDTH - mute_surf.get_width() - 20, 16))
        pause_surf = self.font_small.render("DURAKLAT (P)", True, COLOR_TEXT_MUTED)
        surface.blit(pause_surf, (WINDOW_WIDTH - pause_surf.get_width() - 20, 44))

    def draw_menu(self, surface: pygame.Surface) -> None:
        card = pygame.Rect(WINDOW_WIDTH // 2 - 310, 88, 620, 468)
        pygame.draw.rect(surface, (192, 208, 184), card.move(6, 8), border_radius=20)
        pygame.draw.rect(surface, COLOR_PANEL_BG, card, border_radius=20)
        pygame.draw.rect(surface, COLOR_ACCENT_GREEN, card, width=3, border_radius=20)

        title = self.font_title.render("SİNEK AVLAMA", True, COLOR_TEXT_DARK)
        surface.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 150)))

        subtitle = self.font_body.render("60 saniyede en yüksek skoru yap, arılardan uzak dur!", True, (92, 106, 98))
        surface.blit(subtitle, subtitle.get_rect(center=(WINDOW_WIDTH // 2, 198)))

        # Legend items
        items = [
            ("Normal Sinek", "+10 Puan  |  Kombo ile x5'e kadar çarpan", (50, 56, 62)),
            ("Altın Sinek", "+30 Puan  |  Hızlı ve kısa ömürlü bonus!", (224, 166, 20)),
            ("Yaban Arısı", "-15 Puan  |  Vurursan kombo sıfırlanır!", COLOR_ACCENT_RED),
        ]
        for i, (name, desc, color) in enumerate(items):
            y = 252 + i * 62
            pygame.draw.circle(surface, color, (card.x + 74, y), 14)
            name_s = self.font_hud.render(name, True, COLOR_TEXT_DARK)
            desc_s = self.font_body.render(desc, True, (92, 104, 98))
            surface.blit(name_s, (card.x + 105, y - 20))
            surface.blit(desc_s, (card.x + 105, y + 6))

        record = self.font_hud.render(f"En Yüksek Skor: {self.high_score}", True, (196, 142, 12))
        surface.blit(record, record.get_rect(center=(WINDOW_WIDTH // 2, 456)))

        hovered = self.play_button.collidepoint(pygame.mouse.get_pos())
        btn_color = (56, 174, 100) if hovered else COLOR_ACCENT_GREEN
        pygame.draw.rect(surface, btn_color, self.play_button, border_radius=14)
        btn_label = self.font_large.render("BAŞLA", True, (255, 255, 255))
        surface.blit(btn_label, btn_label.get_rect(center=self.play_button.center))

    def draw_pause_overlay(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 28, 24, 155))
        surface.blit(overlay, (0, 0))
        title = self.font_title.render("DURAKLATILDI", True, COLOR_TEXT_LIGHT)
        hint = self.font_body.render("Devam etmek için P veya SPACE, menü için ESC", True, COLOR_TEXT_MUTED)
        surface.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 24)))
        surface.blit(hint, hint.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 30)))

    def draw_gameover(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 28, 24, 165))
        surface.blit(overlay, (0, 0))

        card = pygame.Rect(WINDOW_WIDTH // 2 - 260, 118, 520, 412)
        pygame.draw.rect(surface, COLOR_PANEL_BG, card, border_radius=20)
        pygame.draw.rect(surface, COLOR_ACCENT_GOLD if self.is_new_record else COLOR_ACCENT_GREEN, card, width=3, border_radius=20)

        heading = "YENİ REKOR!" if self.is_new_record else "SÜRE DOLDU!"
        head_color = (210, 146, 12) if self.is_new_record else COLOR_TEXT_DARK
        title = self.font_title.render(heading, True, head_color)
        surface.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 178)))

        accuracy = int((self.hits / self.clicks) * 100) if self.clicks > 0 else 0
        stats = [
            f"Toplam Skor: {self.score}",
            f"En Yüksek Skor: {self.high_score}",
            f"Yakalanan Sinek: {self.hits}",
            f"İsabet Oranı: %{accuracy}   |   Maks. Kombo: {self.max_combo}",
        ]
        for idx, line in enumerate(stats):
            font = self.font_large if idx == 0 else self.font_body
            color = COLOR_ACCENT_GREEN if idx == 0 else COLOR_TEXT_DARK
            surf = font.render(line, True, color)
            surface.blit(surf, surf.get_rect(center=(WINDOW_WIDTH // 2, 248 + idx * 42)))

        hovered = self.play_button.collidepoint(pygame.mouse.get_pos())
        btn_color = (56, 174, 100) if hovered else COLOR_ACCENT_GREEN
        pygame.draw.rect(surface, btn_color, self.play_button, border_radius=14)
        btn_label = self.font_large.render("TEKRAR OYNA", True, (255, 255, 255))
        surface.blit(btn_label, btn_label.get_rect(center=self.play_button.center))

    def render(self) -> None:
        canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        canvas.blit(self.background, (0, 0))

        if self.state in ("playing", "paused", "gameover"):
            for s in self.shockwaves:
                s.draw(canvas)
            for fly in self.flies:
                fly.draw(canvas)
            for p in self.particles:
                p.draw(canvas)
            for ft in self.floating_texts:
                ft.draw(canvas, self.font_hud)
            self.draw_hud(canvas)

        if self.state == "menu":
            self.draw_menu(canvas)
        elif self.state == "paused":
            self.draw_pause_overlay(canvas)
        elif self.state == "gameover":
            self.draw_gameover(canvas)
        elif self.state == "playing":
            draw_swatter(canvas, pygame.mouse.get_pos(), self.swat_timer)

        offset_x = 0
        offset_y = 0
        if self.shake_timer > 0.0:
            mag = int(self.shake_magnitude * (self.shake_timer / 0.22))
            if mag > 0:
                offset_x = random.randint(-mag, mag)
                offset_y = random.randint(-mag, mag)

        self.screen.fill(COLOR_HUD_BG)
        self.screen.blit(canvas, (offset_x, offset_y))
        pygame.display.flip()

    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    self.sounds.toggle_mute()
                elif self.state == "menu" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.start_new_game()
                elif self.state == "gameover" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.start_new_game()
                elif self.state == "playing" and event.key in (pygame.K_p, pygame.K_ESCAPE):
                    self.state = "paused"
                    pygame.mouse.set_visible(True)
                elif self.state == "paused":
                    if event.key in (pygame.K_p, pygame.K_SPACE):
                        self.state = "playing"
                        pygame.mouse.set_visible(False)
                    elif event.key == pygame.K_ESCAPE:
                        self.state = "menu"
                elif self.state in ("menu", "gameover") and event.key == pygame.K_ESCAPE:
                    return False

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == "playing":
                    self.handle_swat(event.pos)
                elif self.state in ("menu", "gameover") and self.play_button.collidepoint(event.pos):
                    self.start_new_game()

        return True

    def run(self) -> None:
        running = True
        while running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            running = self.handle_events()
            self.update(dt)
            self.render()

        pygame.mouse.set_visible(True)
        pygame.quit()


def main() -> None:
    game = FlySwatterGame()
    game.run()


if __name__ == "__main__":
    main()
