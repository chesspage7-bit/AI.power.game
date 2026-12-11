"""
TARGET HUNTER — Ultimate Arena
Controls: LMB (hold) shoot | RMB scope: slow-motion + precision, drains FOCUS
          1-4 / mouse wheel / click card: weapon | P pause | R restart | ESC quit
"""
import math
import random
import sys
from dataclasses import dataclass

import pygame as pg

# ───────────────────────────── CONFIG ─────────────────────────────
W, H, PANEL = 1100, 700, 250
AW = W - PANEL                 # arena width
TOP, DANGER = 60, H - 70       # spawn line / danger line
FPS = 60

COL = {
    "bg": (10, 13, 25), "grid": (25, 35, 55), "panel": (18, 24, 42),
    "white": (240, 245, 255), "cyan": (30, 220, 255), "green": (60, 240, 150),
    "red": (255, 75, 90), "yellow": (255, 220, 80), "purple": (180, 100, 255),
    "orange": (255, 150, 60), "pink": (255, 110, 200), "grey": (90, 105, 130),
}


@dataclass(frozen=True)
class Weapon:
    name: str
    dmg: int
    cd: int       # cooldown in ms
    splash: int   # splash radius in px (0 = none)
    color: str
    info: str


WEAPONS = (
    Weapon("PULSE BLASTER", 1, 260, 0, "cyan", "Balanced shots"),
    Weapon("RAPID BLASTER", 1, 100, 0, "green", "Very fast fire rate"),
    Weapon("BURST BLASTER", 2, 480, 50, "purple", "Splash damage"),
    Weapon("PRECISION", 3, 650, 0, "yellow", "x2 dmg on bullseye"),
)

# hp, radius range, speed mult, colour, points, damage on escape, unlock level, spawn weight
KINDS = {
    "basic":    dict(hp=1, r=(18, 24), spd=1.0, col="red",    pts=10,  dmg=10, lvl=1,  w=10),
    "zigzag":   dict(hp=1, r=(16, 20), spd=1.1, col="green",  pts=15,  dmg=10, lvl=2,  w=4),
    "medic":    dict(hp=1, r=(13, 15), spd=1.5, col="pink",   pts=5,   dmg=0,  lvl=2,  w=1),
    "shield":   dict(hp=1, r=(20, 25), spd=0.8, col="cyan",   pts=20,  dmg=10, lvl=3,  w=3),
    "teleport": dict(hp=1, r=(17, 22), spd=1.0, col="purple", pts=20,  dmg=10, lvl=3,  w=3),
    "splitter": dict(hp=2, r=(25, 29), spd=0.8, col="orange", pts=25,  dmg=15, lvl=4,  w=3),
    "phantom":  dict(hp=1, r=(18, 22), spd=1.0, col="white",  pts=30,  dmg=10, lvl=5,  w=2),
    "bomber":   dict(hp=1, r=(12, 14), spd=1.8, col="yellow", pts=25,  dmg=25, lvl=6,  w=2),
    "mini":     dict(hp=1, r=(11, 13), spd=1.5, col="orange", pts=10,  dmg=5,  lvl=99, w=0),
    "boss":     dict(hp=30, r=(48, 48), spd=0.5, col="purple", pts=300, dmg=50, lvl=99, w=0),
}

pg.init()
screen = pg.display.set_mode((W, H))
pg.display.set_caption("TARGET HUNTER - Ultimate Arena")
clock = pg.time.Clock()
FONT = {k: pg.font.SysFont("consolas", n, bold=b) for k, n, b in
        (("s", 15, False), ("m", 20, False), ("l", 38, True))}


# ───────────────────────────── HELPERS ─────────────────────────────
def text(msg, size, color, pos, center=False):
    surf = FONT[size].render(str(msg), True, COL.get(color, color) if isinstance(color, str) else color)
    screen.blit(surf, surf.get_rect(center=pos) if center else pos)


def bar(x, y, w, h, frac, color, back="red"):
    pg.draw.rect(screen, COL[back], (x, y, w, h))
    pg.draw.rect(screen, COL[color], (x, y, w * max(0.0, min(frac, 1.0)), h))


def ease(d):
    """Smooth, saturating difficulty curve: 0 at the start, slowly approaches 1."""
    return 1 - math.exp(-d / 9)


# ───────────────────────────── TARGET ─────────────────────────────
class Target:
    def __init__(self, kind, game, x=None, y=None):
        k = KINDS[kind]
        self.kind, self.color, self.pts, self.dmg = kind, COL[k["col"]], k["pts"], k["dmg"]
        self.r = random.randint(*k["r"])
        bonus = game.level * 3 if kind == "boss" else 0 if kind in ("mini", "medic") else (game.level - 1) // 4
        self.max_hp = self.hp = k["hp"] + bonus
        speed = 95 * k["spd"] * game.speed()
        self.x = x if x is not None else random.uniform(self.r + 10, AW - self.r - 10)
        self.y = y if y is not None else TOP + self.r
        self.vx = random.choice((-1, 1)) * speed * random.uniform(0.6, 1.0)
        self.vy = speed * (0.12 if kind == "boss" else random.uniform(0.3, 0.5))
        self.t = random.uniform(0, math.tau)
        self.shield = kind == "shield"
        self.timer = random.uniform(1.5, 3.0)       # teleport / boss-summon timer

    @property
    def visible(self):
        return self.kind != "phantom" or math.sin(self.t * 2.5) > -0.3

    def update(self, dt, game):
        self.t += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.kind == "zigzag":
            self.x += math.sin(self.t * 5) * 160 * dt
        lo, hi = self.r + 8, AW - self.r - 8
        if self.x < lo:
            self.x, self.vx = lo, abs(self.vx)
        elif self.x > hi:
            self.x, self.vx = hi, -abs(self.vx)

        self.timer -= dt
        if self.timer > 0:
            return
        if self.kind == "teleport":            # never teleports closer to the danger zone
            game.burst(self.x, self.y, self.color, 12)
            self.x = random.uniform(self.r + 10, AW - self.r - 10)
            self.y = random.uniform(TOP + self.r, max(TOP + self.r, self.y - 60))
            self.timer = random.uniform(1.5, 3.0)
        elif self.kind == "boss":              # boss summons minions
            game.targets.append(Target("mini", game, self.x, self.y + self.r))
            self.timer = max(1.0, 3.0 - game.level * 0.1)

    def hit(self, dmg):
        """None = shot passed through, False = damaged/shield broken, True = destroyed."""
        if not self.visible:
            return None
        if self.shield:
            self.shield = False
            return False
        self.hp -= dmg
        return self.hp <= 0

    def draw(self):
        pos = (int(self.x), int(self.y))
        if not self.visible:
            pg.draw.circle(screen, COL["grey"], pos, self.r, 1)
            return
        flash = self.kind == "bomber" and int(self.t * 8) % 2
        pg.draw.circle(screen, COL["white"] if flash else self.color, pos, self.r)
        pg.draw.circle(screen, COL["white"], pos, self.r, 2)
        pg.draw.circle(screen, COL["bg"], pos, max(4, self.r // 5))

        if self.shield:
            rect = pg.Rect(0, 0, self.r * 2 + 14, self.r * 2 + 14)
            rect.center = pos
            for a in (0, math.pi):
                pg.draw.arc(screen, COL["cyan"], rect, self.t * 3 + a, self.t * 3 + a + 2.2, 3)
        elif self.kind == "teleport":
            pg.draw.circle(screen, COL["purple"], pos, self.r + 4 + int(3 * math.sin(self.t * 6)), 1)
        elif self.kind == "splitter":
            pg.draw.line(screen, COL["bg"], (self.x - self.r + 4, self.y), (self.x + self.r - 4, self.y), 3)
        elif self.kind == "medic":
            pg.draw.line(screen, COL["white"], (self.x - 6, self.y), (self.x + 6, self.y), 3)
            pg.draw.line(screen, COL["white"], (self.x, self.y - 6), (self.x, self.y + 6), 3)

        if self.max_hp > 1:
            bar(self.x - self.r, self.y - self.r - 10, self.r * 2, 5, self.hp / self.max_hp, "green")


# ───────────────────────────── GAME ─────────────────────────────
class Game:
    def __init__(self):
        self.best = 0
        self.reset()

    def reset(self):
        self.best = max(self.best, getattr(self, "score", 0))
        self.score, self.level, self.health, self.kills = 0, 1, 100, 0
        self.targets, self.particles, self.popups = [], [], []
        self.weapon, self.last_shot = 0, -10_000
        self.combo, self.combo_t, self.focus = 0, 0.0, 100.0
        self.scope = self.paused = self.over = self.boss_spawned = False
        self.spawn_t, self.banner, self.flash = 0.6, 2.0, 0.0

    # ── smooth difficulty: rises with every kill, not only on level-up ──
    @property
    def quota(self): return 8 + self.level * 2
    @property
    def boss_level(self): return self.level % 5 == 0
    @property
    def scoped(self): return self.scope and self.focus > 0
    @property
    def multiplier(self): return 1 + min(self.combo // 3, 4)

    def diff(self): return ease(self.level - 1 + min(self.kills / self.quota, 1))
    def speed(self): return 1 + 1.6 * self.diff()
    def spawn_gap(self): return (1.5 - 1.15 * self.diff()) * (1.6 if self.boss_level else 1)
    def max_alive(self): return 4 + int(10 * self.diff())

    # ── effects ──
    def burst(self, x, y, color, n=10, power=180):
        for _ in range(n):
            a, v = random.uniform(0, math.tau), random.uniform(0.3, 1) * power
            self.particles.append([x, y, math.cos(a) * v, math.sin(a) * v, random.uniform(0.3, 0.6), color])

    def popup(self, x, y, msg, color="white"):
        self.popups.append([x, y, msg, color, 0.9])

    # ── gameplay ──
    def spawn(self, kind=None):
        if kind is None:
            pool = [(k, v["w"]) for k, v in KINDS.items() if v["w"] and v["lvl"] <= self.level]
            kind = random.choices([k for k, _ in pool], [w for _, w in pool])[0]
        self.targets.append(Target(kind, self))

    def shoot(self, pos):
        w, now = WEAPONS[self.weapon], pg.time.get_ticks()
        if self.paused or self.over or pos[0] >= AW or now - self.last_shot < w.cd:
            return
        self.last_shot = now
        mx, my = pos
        tol = 8 if self.scoped else 3
        hit, primary, color = False, None, COL[w.color]

        for t in reversed(self.targets):                      # top-most target first
            d = math.hypot(t.x - mx, t.y - my)
            if t.visible and d <= t.r + tol:
                crit = w.name == "PRECISION" and d < t.r * 0.35
                if crit:
                    self.popup(t.x, t.y - t.r - 18, "CRIT!", "yellow")
                primary, hit = t, self.damage(t, w.dmg * (2 if crit else 1), color)
                break

        if w.splash:
            self.burst(mx, my, color, 14, 260)
            for t in self.targets[:]:
                if t is not primary and math.hypot(t.x - mx, t.y - my) <= w.splash + t.r:
                    hit = self.damage(t, 1, color) or hit
        if not hit:
            self.combo = 0

    def damage(self, t, dmg, color):
        result = t.hit(dmg)
        if result is None:
            return False
        self.burst(t.x, t.y, color, 6, 120)
        if result:
            self.kill(t)
        return True

    def kill(self, t):
        if t not in self.targets:
            return
        self.targets.remove(t)
        self.kills += 1
        self.combo, self.combo_t = self.combo + 1, 1.6
        mult = self.multiplier
        pts = t.pts * self.level * mult
        self.score += pts
        self.burst(t.x, t.y, t.color, 30 if t.kind == "boss" else 14, 260)
        self.popup(t.x, t.y, f"+{pts}" + (f" x{mult}" if mult > 1 else ""), "yellow" if mult > 1 else "white")

        if t.kind == "splitter":
            for side in (-1, 1):
                mini = Target("mini", self, t.x, t.y)
                mini.vx = side * abs(mini.vx)
                self.targets.append(mini)
        elif t.kind == "medic":
            self.health = min(100, self.health + 15)
            self.popup(t.x, t.y + 20, "+15 HP", "green")

    def hurt(self, n):
        if n <= 0:
            return
        self.health = max(0, self.health - n)
        self.flash, self.combo = 0.3, 0
        if self.health == 0:
            self.over = True
            self.best = max(self.best, self.score)

    def level_up(self):
        self.level += 1
        self.kills, self.boss_spawned, self.banner = 0, False, 2.0
        self.health = min(100, self.health + 5)
        self.focus = 100

    def select_weapon_at(self, pos):
        for i in range(len(WEAPONS)):
            if pg.Rect(AW + 20, 305 + i * 62, 205, 52).collidepoint(pos):
                self.weapon = i

    def update(self, dt):
        self.flash = max(0, self.flash - dt)
        self.banner -= dt
        if self.paused or self.over:
            return

        scoped = self.scoped
        self.focus = max(0, min(100, self.focus + (-35 if scoped else 12) * dt))
        if self.focus == 0:
            self.scope = False
        gdt = dt * (0.4 if scoped else 1)                   # slow-motion while scoped

        self.combo_t -= dt
        if self.combo_t <= 0:
            self.combo = 0

        if self.boss_level and not self.boss_spawned:
            self.spawn("boss")
            self.boss_spawned = True
        self.spawn_t -= gdt
        if self.spawn_t <= 0 and len(self.targets) < self.max_alive():
            self.spawn()
            self.spawn_t = self.spawn_gap() * random.uniform(0.7, 1.3)

        for t in self.targets[:]:
            t.update(gdt, self)
            if t.y > DANGER:
                self.targets.remove(t)
                self.burst(t.x, DANGER, COL["red"], 12)
                self.hurt(t.dmg)

        for p in self.particles[:]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[4] <= 0:
                self.particles.remove(p)
        for p in self.popups[:]:
            p[1] -= 40 * dt
            p[4] -= dt
            if p[4] <= 0:
                self.popups.remove(p)

        boss_alive = any(t.kind == "boss" for t in self.targets)
        if (self.boss_level and self.boss_spawned and not boss_alive) or \
                (not self.boss_level and self.kills >= self.quota):
            self.level_up()

    # ── rendering ──
    def draw(self):
        screen.fill(COL["bg"])
        for x in range(0, AW, 40):
            pg.draw.line(screen, COL["grid"], (x, 0), (x, H))
        for y in range(0, H, 40):
            pg.draw.line(screen, COL["grid"], (0, y), (AW, y))

        zone = pg.Surface((AW, H - DANGER), pg.SRCALPHA)
        zone.fill((255, 60, 80, 40 + int(30 * math.sin(pg.time.get_ticks() / 200))))
        screen.blit(zone, (0, DANGER))
        pg.draw.line(screen, COL["red"], (0, DANGER), (AW, DANGER), 2)
        text("DANGER ZONE", "s", "red", (AW // 2, DANGER + 35), center=True)
        text("TARGET HUNTER", "l", "cyan", (25, 12))

        for t in self.targets:
            t.draw()
        for x, y, _, _, life, c in self.particles:
            pg.draw.circle(screen, c, (int(x), int(y)), 3 if life > 0.2 else 2)
        for x, y, msg, c, _ in self.popups:
            text(msg, "s", c, (x, y), center=True)

        pg.draw.rect(screen, COL["red"] if self.flash else COL["cyan"],
                     (5, 5, AW - 10, H - 10), 5 if self.flash else 2)

        if self.banner > 0 and not self.over:
            msg = "!! BOSS INCOMING !!" if self.boss_level else f"LEVEL {self.level}"
            text(msg, "l", "red" if self.boss_level else "yellow", (AW // 2, H // 2 - 60), center=True)

        self.draw_cursor()
        self.draw_panel()
        if self.over:
            self.overlay("GAME OVER", "red", [f"FINAL SCORE: {self.score}", f"BEST: {self.best}", "PRESS R TO RESTART"])
        elif self.paused:
            self.overlay("PAUSED", "yellow", ["PRESS P TO RESUME"])

    def draw_cursor(self):
        mx, my = pg.mouse.get_pos()
        pg.mouse.set_visible(mx >= AW)
        if mx >= AW:
            return
        w = WEAPONS[self.weapon]
        c = COL[w.color]
        size = 14
        if self.scoped:
            mask = pg.Surface((AW, H), pg.SRCALPHA)
            mask.fill((0, 0, 0, 160))
            pg.draw.circle(mask, (0, 0, 0, 0), (mx, my), 110)
            screen.blit(mask, (0, 0))
            pg.draw.circle(screen, COL["cyan"], (mx, my), 110, 2)
            size = 120
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pg.draw.line(screen, c, (mx + dx * 5, my + dy * 5), (mx + dx * size, my + dy * size), 1)
        pg.draw.circle(screen, c, (mx, my), 2)
        frac = min(1, (pg.time.get_ticks() - self.last_shot) / w.cd)
        if frac < 1:                                         # cooldown ring
            pg.draw.arc(screen, c, (mx - 18, my - 18, 36, 36), math.pi / 2, math.pi / 2 + math.tau * frac, 2)

    def draw_panel(self):
        x = AW + 20
        pg.draw.rect(screen, COL["panel"], (AW, 0, PANEL, H))
        pg.draw.line(screen, COL["cyan"], (AW, 0), (AW, H), 3)
        text("CONTROL PANEL", "m", "cyan", (x, 18))
        text(f"SCORE: {self.score}", "m", "white", (x, 55))
        text(f"BEST : {max(self.best, self.score)}", "s", "grey", (x, 80))
        text(f"LEVEL: {self.level}", "m", "yellow", (x, 105))

        if self.boss_level:
            boss = next((t for t in self.targets if t.kind == "boss"), None)
            frac, label = (boss.hp / boss.max_hp if boss else 0), "BOSS HP"
        else:
            frac, label = self.kills / self.quota, f"PROGRESS {self.kills}/{self.quota}"
        text(label, "s", "white", (x, 132))
        bar(x, 150, 205, 8, frac, "purple", "grid")

        text(f"HEALTH: {self.health}%", "m", "green", (x, 168))
        bar(x, 193, 205, 10, self.health / 100, "green")
        text(f"FOCUS : {int(self.focus)}%", "s", "cyan", (x, 212))
        bar(x, 231, 205, 6, self.focus / 100, "cyan", "grid")
        mult = self.multiplier
        text(f"COMBO: {self.combo}  x{mult}", "s", "orange" if mult > 1 else "grey", (x, 246))

        text("WEAPONS", "m", "cyan", (x, 275))
        for i, w in enumerate(WEAPONS):
            y, sel = 305 + i * 62, i == self.weapon
            c = COL[w.color] if sel else COL["grey"]
            pg.draw.rect(screen, c, (x, y, 205, 52), 3 if sel else 2, border_radius=6)
            text(f"{i + 1}. {w.name}", "s", c, (x + 8, y + 7))
            text(w.info, "s", "white", (x + 8, y + 29))

        for i, line in enumerate(("LMB: SHOOT   RMB: SCOPE", "1-4 / WHEEL: WEAPON",
                                  "P: PAUSE   R: RESTART", "ESC: QUIT")):
            text(line, "s", "grey", (x, 565 + i * 24))

    def overlay(self, title, color, lines):
        shade = pg.Surface((AW, H), pg.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        screen.blit(shade, (0, 0))
        text(title, "l", color, (AW // 2, H // 2 - 60), center=True)
        for i, line in enumerate(lines):
            text(line, "m", "cyan" if i == len(lines) - 1 else "white", (AW // 2, H // 2 + i * 34), center=True)


# ───────────────────────────── MAIN LOOP ─────────────────────────────
def main():
    game = Game()
    while True:
        dt = min(clock.tick(FPS) / 1000, 0.05)          # frame-rate independent, capped
        for e in pg.event.get():
            if e.type == pg.QUIT or (e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE):
                pg.quit()
                sys.exit()
            if e.type == pg.KEYDOWN:
                if e.key == pg.K_p and not game.over:
                    game.paused = not game.paused
                elif e.key == pg.K_r:
                    game.reset()
                elif pg.K_1 <= e.key <= pg.K_4:
                    game.weapon = e.key - pg.K_1
            elif e.type == pg.MOUSEWHEEL:
                game.weapon = (game.weapon - e.y) % len(WEAPONS)
            elif e.type == pg.MOUSEBUTTONDOWN:
                if e.button == 3:
                    game.scope = not game.scope and game.focus > 10
                elif e.button == 1 and e.pos[0] >= AW:
                    game.select_weapon_at(e.pos)

        if pg.mouse.get_pressed()[0]:                   # hold to fire
            game.shoot(pg.mouse.get_pos())

        game.update(dt)
        game.draw()
        pg.display.flip()


if __name__ == "__main__":
    main()