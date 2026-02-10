# stack_tap
# stacker game: drop moving blocks, perfect drops build streak + bonus.


import math
import sys
import pygame

WIDTH, HEIGHT = 520, 760
FPS = 60

BLOCK_H = 28
BASE_W = 300

BG = (11, 15, 20)
GRID = (35, 46, 62)
WHITE = (230, 237, 243)
OVERLAY = (0, 0, 0, 140)

BEST_FILE = "stacktap_best.txt"


class Game:
    def __init__(self):
        self.running = True
        self.score = 0
        self.best = self.load_best()
        self.streak = 0

        # FAST SETTINGS
        self.speed = 240.0          # start faster (was 140)
        self.speed_cap = 700.0      # higher cap (was 420)
        self.speed_add = 20.0       # ramps faster (was +10)
        self.speed_mult = 1.5       # extra multiplier in update (optional boost)

        self.perfect_window = 6.0
        self.stack = []
        self.mover = None
        self.sound_on = True
        self.msg = "Space / Click to drop • Perfects build streak"

        self.reset()

    def load_best(self):
        try:
            with open(BEST_FILE, "r", encoding="utf-8") as f:
                return int(f.read().strip() or "0")
        except Exception:
            return 0

    def save_best(self):
        try:
            with open(BEST_FILE, "w", encoding="utf-8") as f:
                f.write(str(self.best))
        except Exception:
            pass

    def reset(self):
        self.running = True
        self.score = 0
        self.streak = 0

        # FAST SETTINGS (reset)
        self.speed = 240.0
        self.perfect_window = 6.0

        self.stack = []
        self.mover = None
        self.msg = "Space / Click to drop • Perfects build streak"

        base_x = (WIDTH - BASE_W) / 2
        base_y = HEIGHT - 90
        self.stack.append(pygame.Rect(int(base_x), int(base_y), BASE_W, BLOCK_H))
        self.spawn_mover()

    def spawn_mover(self):
        top = self.stack[-1]
        start_left = (pygame.time.get_ticks() % 2) == 0
        w = max(40, top.width)
        y = top.y - (BLOCK_H + 10)
        x = -w if start_left else WIDTH
        direction = 1 if start_left else -1
        self.mover = {"rect": pygame.Rect(int(x), int(y), int(w), BLOCK_H), "dir": direction}

    def beep(self, freq=440, dur_ms=60, vol=0.25):
        if not self.sound_on:
            return

        sample_rate = 44100
        n_samples = int(sample_rate * (dur_ms / 1000.0))
        buf = bytearray()
        amp = int(32767 * vol)

        for i in range(n_samples):
            t = i / sample_rate
            s = int(math.sin(2 * math.pi * freq * t) * amp)
            buf += int(s).to_bytes(2, byteorder="little", signed=True)

        sound = pygame.mixer.Sound(buffer=bytes(buf))
        sound.play()

    def drop(self):
        if not self.running:
            self.reset()
            return
        if not self.mover:
            return

        top = self.stack[-1]
        m = self.mover["rect"]

        left = max(m.left, top.left)
        right = min(m.right, top.right)
        overlap = right - left

        if overlap <= 0:
            self.running = False
            self.mover = None
            self.msg = "Game Over • Space/Click to restart"
            self.beep(140, 120, 0.35)
            return

        dx = abs(m.centerx - top.centerx)
        perfect = dx <= self.perfect_window

        if perfect:
            placed = pygame.Rect(top.left, m.top, top.width, BLOCK_H)
        else:
            placed = pygame.Rect(left, m.top, overlap, BLOCK_H)

        self.stack.append(placed)

        # scoring & feedback
        if perfect:
            self.streak += 1
            bonus = min(10, self.streak)
            self.score += 10 + bonus * 2
            self.perfect_window = min(10.0, self.perfect_window + 0.2)
            self.beep(700 + self.streak * 18, 55, 0.20)
            self.msg = f"Perfect! x{self.streak}"
        else:
            self.streak = 0
            self.score += 10
            self.perfect_window = 6.0
            self.beep(360, 55, 0.18)
            self.msg = "Nice"

        # FAST difficulty ramp
        self.speed = min(self.speed_cap, self.speed + self.speed_add)

        if self.score > self.best:
            self.best = self.score
            self.save_best()

        # shift down if too high
        if placed.top < 160:
            shift = 220
            for i in range(len(self.stack)):
                self.stack[i].y += shift

        self.spawn_mover()

    def update(self, dt):
        if self.running and self.mover:
            m = self.mover["rect"]
            # FAST movement multiplier
            m.x += int(self.mover["dir"] * self.speed * dt * self.speed_mult)

            # bounce off edges (off-screen)
            if m.right <= 0:
                m.left = -m.width
                self.mover["dir"] = 1
            elif m.left >= WIDTH:
                m.left = WIDTH
                self.mover["dir"] = -1

    def draw(self, screen, font, small):
        screen.fill(BG)

        # grid
        for y in range(40, HEIGHT, 40):
            pygame.draw.line(screen, GRID, (0, y), (WIDTH, y), 1)

        # stack blocks
        for i, b in enumerate(self.stack):
            shade = 140 + (i * 6) % 80
            col = (shade, min(255, shade + 30), min(255, shade + 60))
            pygame.draw.rect(screen, col, b, border_radius=10)

        # mover + guide
        if self.mover:
            m = self.mover["rect"]
            pygame.draw.rect(screen, WHITE, m, border_radius=10)
            top = self.stack[-1]
            px = top.centerx
            pygame.draw.line(screen, (230, 237, 243), (px, m.top - 20), (px, m.top - 4), 2)

        # HUD
        hud1 = font.render(f"Score: {self.score}", True, WHITE)
        hud2 = font.render(f"Best: {self.best}", True, WHITE)
        hud3 = font.render(f"Streak: {self.streak}", True, WHITE)
        hud4 = small.render(f"Speed: {int(self.speed)}", True, (200, 210, 220))

        screen.blit(hud1, (14, 12))
        screen.blit(hud2, (190, 12))
        screen.blit(hud3, (370, 12))
        screen.blit(hud4, (14, 40))

        msg = small.render(self.msg + "   (R restart, M mute)", True, (200, 210, 220))
        screen.blit(msg, (14, HEIGHT - 28))

        # game over overlay
        if not self.running:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill(OVERLAY)
            screen.blit(overlay, (0, 0))

            t1 = font.render("Game Over", True, WHITE)
            t2 = small.render("Space / Click to restart", True, (210, 220, 230))
            screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, HEIGHT // 2 - 40))
            screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, HEIGHT // 2 + 10))


def main():
    pygame.init()
    pygame.mixer.init(frequency=44100, size=-16, channels=1)

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Stack Tap (Python) - Fast")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("systemui", 22, bold=True)
    small = pygame.font.SysFont("systemui", 16)

    game = Game()

    while True:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)

            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    game.drop()
                elif event.key == pygame.K_r:
                    game.reset()
                elif event.key == pygame.K_m:
                    game.sound_on = not game.sound_on
                    if game.sound_on:
                        game.beep(520, 50, 0.18)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.drop()

        game.update(dt)
        game.draw(screen, font, small)
        pygame.display.flip()


if __name__ == "__main__":
    main()
