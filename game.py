
import pygame
import random
import math
import sys

pygame.init()

# ---------------- GAME SETTINGS ----------------

WIDTH = 1100
HEIGHT = 700
PANEL = 250
ARENA_W = WIDTH - PANEL

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("TARGET HUNTER - Ultimate Arena")

clock = pygame.time.Clock()

WHITE = (240, 245, 255)
BLACK = (10, 13, 25)
CYAN = (30, 220, 255)
GREEN = (60, 240, 150)
RED = (255, 75, 90)
YELLOW = (255, 220, 80)
PURPLE = (180, 100, 255)
GREY = (90, 105, 130)

font = pygame.font.SysFont("consolas", 20)
small = pygame.font.SysFont("consolas", 15)
big = pygame.font.SysFont("consolas", 38, bold=True)

# ---------------- WEAPONS ----------------

weapons = [
    {
        "name": "PULSE BLASTER",
        "damage": 1,
        "cooldown": 300,
        "color": CYAN,
        "description": "Balanced energy shots"
    },
    {
        "name": "RAPID BLASTER",
        "damage": 1,
        "cooldown": 110,
        "color": GREEN,
        "description": "Fast energy shots"
    },
    {
        "name": "BURST BLASTER",
        "damage": 2,
        "cooldown": 450,
        "color": PURPLE,
        "description": "Powerful energy shots"
    },
    {
        "name": "PRECISION BLASTER",
        "damage": 3,
        "cooldown": 650,
        "color": YELLOW,
        "description": "High precision shots"
    }
]

weapon_index = 0
last_shot = 0

# ---------------- GAME VARIABLES ----------------

score = 0
level = 1
health = 100

targets = []
particles = []

scope = False
paused = False
game_over = False

target_count = 5
teleport_timer = 0

# ---------------- TARGET CLASS ----------------

class Target:

    def __init__(self):
        self.radius = random.randint(17, 25)
        self.x = random.randint(50, ARENA_W - 50)
        self.y = random.randint(80, HEIGHT - 130)

        self.speed = 1.5 + level * 0.35

        self.dx = random.choice([-1, 1]) * self.speed
        self.dy = random.choice([-1, 1]) * self.speed

        self.color = random.choice([
            RED, PURPLE, GREEN, YELLOW
        ])

        self.hp = 1 + level // 4
        self.teleport = random.random() < 0.25

    def move(self):

        self.x += self.dx
        self.y += self.dy

        # Arena boundaries

        if self.x < self.radius or self.x > ARENA_W - self.radius:
            self.dx *= -1

        if self.y < self.radius + 45 or self.y > HEIGHT - self.radius - 65:
            self.dy *= -1

        # Faster movement at higher levels

        self.speed = 1.5 + level * 0.35

        # Teleporting targets

        if self.teleport:
            if random.random() < 0.003 + level * 0.0005:
                self.x = random.randint(40, ARENA_W - 40)
                self.y = random.randint(80, HEIGHT - 100)

    def draw(self):

        pygame.draw.circle(
            screen, self.color,
            (int(self.x), int(self.y)), self.radius
        )

        pygame.draw.circle(
            screen, WHITE,
            (int(self.x), int(self.y)),
            self.radius, 2
        )

        pygame.draw.circle(
            screen, BLACK,
            (int(self.x), int(self.y)), 5
        )

        # Target health indicator

        pygame.draw.rect(
            screen, RED,
            (self.x - 20, self.y - 34, 40, 5)
        )

        pygame.draw.rect(
            screen, GREEN,
            (self.x - 20, self.y - 34,
             40 * self.hp / (1 + level // 4), 5)
        )


# ---------------- PARTICLES ----------------

def create_particles(x, y, color):

    for _ in range(9):

        particles.append([
            x, y,
            random.uniform(-3, 3),
            random.uniform(-3, 3),
            20,
            color
        ])


def update_particles():

    for p in particles[:]:

        p[0] += p[2]
        p[1] += p[3]
        p[4] -= 1

        if p[4] <= 0:
            particles.remove(p)
        else:
            pygame.draw.circle(
                screen, p[5],
                (int(p[0]), int(p[1])), 3
            )


# ---------------- CREATE TARGETS ----------------

def spawn_targets():

    global targets

    targets = []

    for _ in range(target_count):
        targets.append(Target())


spawn_targets()


# ---------------- SHOOTING ----------------

def shoot(position):

    global score, last_shot, health

    now = pygame.time.get_ticks()
    weapon = weapons[weapon_index]

    if now - last_shot < weapon["cooldown"]:
        return

    last_shot = now

    mx, my = position

    if mx >= ARENA_W:
        return

    # Check target collision

    for target in targets[:]:

        distance = math.hypot(
            target.x - mx,
            target.y - my
        )

        if distance <= target.radius + 8:

            target.hp -= weapon["damage"]

            create_particles(
                target.x, target.y, weapon["color"]
            )

            if target.hp <= 0:

                targets.remove(target)

                score += 10 * level

            return


# ---------------- LEVEL SYSTEM ----------------

def next_level():

    global level, target_count

    level += 1

    target_count = min(5 + level, 18)

    spawn_targets()


# ---------------- DRAW ARENA ----------------

def draw_arena():

    screen.fill(BLACK)

    # Background grid

    for x in range(0, ARENA_W, 40):
        pygame.draw.line(
            screen, (25, 35, 55),
            (x, 0), (x, HEIGHT)
        )

    for y in range(0, HEIGHT, 40):
        pygame.draw.line(
            screen, (25, 35, 55),
            (0, y), (ARENA_W, y)
        )

    # Arena boundary

    pygame.draw.rect(
        screen, CYAN,
        (5, 5, ARENA_W - 10, HEIGHT - 10), 2
    )

    title = big.render("TARGET HUNTER", True, CYAN)
    screen.blit(title, (25, 15))


# ---------------- SIDE PANEL ----------------

def draw_panel():

    pygame.draw.rect(
        screen, (18, 24, 42),
        (ARENA_W, 0, PANEL, HEIGHT)
    )

    pygame.draw.line(
        screen, CYAN,
        (ARENA_W, 0), (ARENA_W, HEIGHT), 3
    )

    x = ARENA_W + 20

    screen.blit(
        font.render("CONTROL PANEL", True, CYAN),
        (x, 20)
    )

    screen.blit(
        font.render(f"SCORE: {score}", True, WHITE),
        (x, 75)
    )

    screen.blit(
        font.render(f"LEVEL: {level}", True, YELLOW),
        (x, 110)
    )

    screen.blit(
        font.render(f"HEALTH: {health}%", True, GREEN),
        (x, 145)
    )

    # Health bar

    pygame.draw.rect(
        screen, RED, (x, 180, 200, 12)
    )

    pygame.draw.rect(
        screen, GREEN,
        (x, 180, 200 * health / 100, 12)
    )

    screen.blit(
        font.render("WEAPONS", True, CYAN),
        (x, 225)
    )

    for i, weapon in enumerate(weapons):

        y = 265 + i * 70

        selected = i == weapon_index

        color = weapon["color"] if selected else GREY

        pygame.draw.rect(
            screen, color,
            (x, y, 205, 55), 2
        )

        screen.blit(
            small.render(
                f"{i + 1}. {weapon['name']}",
                True, color
            ),
            (x + 8, y + 8)
        )

        screen.blit(
            small.render(
                weapon["description"],
                True, WHITE
            ),
            (x + 8, y + 30)
        )

    # Scope status

    screen.blit(
        font.render(
            "SCOPE: " + ("ON" if scope else "OFF"),
            True, YELLOW
        ),
        (x, 565)
    )

    screen.blit(
        small.render("LEFT CLICK: SHOOT", True, WHITE),
        (x, 610)
    )

    screen.blit(
        small.render("RIGHT CLICK: SCOPE", True, WHITE),
        (x, 635)
    )

    screen.blit(
        small.render("P: PAUSE | R: RESTART", True, WHITE),
        (x, 660)
    )


# ---------------- SCOPE EFFECT ----------------

def draw_scope():

    mx, my = pygame.mouse.get_pos()

    if not scope or mx >= ARENA_W:
        return

    # Circular scope overlay

    pygame.draw.circle(
        screen, WHITE, (mx, my), 100, 2
    )

    pygame.draw.circle(
        screen, WHITE, (mx, my), 5, 1
    )

    pygame.draw.line(
        screen, WHITE,
        (mx - 120, my), (mx + 120, my), 1
    )

    pygame.draw.line(
        screen, WHITE,
        (mx, my - 120), (mx, my + 120), 1
    )

    # Scope zoom view

    pygame.draw.circle(
        screen, CYAN, (mx, my), 110, 1
    )


# ---------------- RESTART ----------------

def restart():

    global score, level, health, game_over
    global target_count, weapon_index, scope

    score = 0
    level = 1
    health = 100
    target_count = 5
    weapon_index = 0
    scope = False
    game_over = False

    particles.clear()

    spawn_targets()


# ---------------- MAIN GAME LOOP ----------------

running = True

while running:

    clock.tick(60)

    draw_arena()

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_p:
                paused = not paused

            if event.key == pygame.K_r:
                restart()

            if event.key in [
                pygame.K_1, pygame.K_2,
                pygame.K_3, pygame.K_4
            ]:
                weapon_index = event.key - pygame.K_1

        if event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 3:
                scope = not scope

            if event.button == 1:
                if not paused and not game_over:
                    shoot(event.pos)

    if not paused and not game_over:

        # Update targets

        for target in targets:
            target.move()
            target.draw()

        update_particles()

        # Targets reaching danger zone

        for target in targets[:]:

            if target.y > HEIGHT - 90:

                health -= 10

                targets.remove(target)

                if health <= 0:
                    health = 0
                    game_over = True

        # Complete level

        if len(targets) == 0:
            next_level()

    else:

        for target in targets:
            target.draw()

        update_particles()

    draw_scope()
    draw_panel()

    # Pause screen

    if paused:

        text = big.render("PAUSED", True, YELLOW)

        screen.blit(
            text,
            (ARENA_W // 2 - 80, HEIGHT // 2)
        )

    # Game over screen

    if game_over:

        pygame.draw.rect(
            screen, (10, 10, 25),
            (100, 230, ARENA_W - 200, 180)
        )

        screen.blit(
            big.render("GAME OVER", True, RED),
            (ARENA_W // 2 - 130, 260)
        )

        screen.blit(
            font.render(
                f"FINAL SCORE: {score}",
                True, WHITE
            ),
            (ARENA_W // 2 - 100, 320)
        )

        screen.blit(
            font.render("PRESS R TO RESTART", True, CYAN),
            (ARENA_W // 2 - 120, 360)
        )

    pygame.display.flip()

pygame.quit()
sys.exit()
