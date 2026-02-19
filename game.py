import pygame
import random
import math
import json

# --- KONFIGURASI SPACE GLOW ---
FPS = 60
BG_COLOR = (5, 5, 15)
GLOW_BLUE = (0, 255, 255)
GLOW_PINK = (255, 0, 255)
GLOW_GREEN = (50, 255, 50)
WHITE = (255, 255, 255)
RED = (255, 50, 50)

class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        
        try:
            pygame.mixer.music.load("bgm.mp3")
            pygame.mixer.music.play(-1)
            self.shoot_sound = pygame.mixer.Sound("shoot.mp3")
        except:
            self.shoot_sound = None

        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.WIDTH, self.HEIGHT = self.screen.get_size()
        pygame.display.set_caption("Py Space Hunter")
        
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Consolas", 24)
        self.state = "MENU"
        self.level = 1
        self.high_score = self.load_high_score()
        self.reset_game()

    def load_high_score(self):
        try:
            with open("highscore.json", "r") as f:
                return json.load(f)["score"]
        except: return 0

    def save_high_score(self):
        with open("highscore.json", "w") as f:
            json.dump({"score": self.high_score}, f)

    def reset_game(self):
        self.player = Player(self.WIDTH // 2, self.HEIGHT // 2)
        self.enemies = [Enemy(self.level, self.WIDTH, self.HEIGHT) for _ in range(self.level + 2)]
        self.bullets = []
        self.enemy_bullets = []
        self.particles = []

    def run(self):
        running = True
        while running:
            self.screen.fill(BG_COLOR)
            mx, my = pygame.mouse.get_pos()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    running = False
                
                if event.type == pygame.MOUSEBUTTONDOWN and self.state == "MENU":
                    if self.HEIGHT//2 - 100 < my < self.HEIGHT//2 + 100:
                        self.state = "PLAYING"

            if self.state == "MENU":
                self.draw_menu()
            elif self.state == "PLAYING":
                self.update_game()
                self.draw_game()

            pygame.display.flip()
            self.clock.tick(FPS)
        pygame.quit()

    def update_game(self):
        self.player.update(self.WIDTH, self.HEIGHT)
        
        keys = pygame.key.get_pressed()
        if keys[pygame.K_q]: self.player.activate_spin_skill()
        if keys[pygame.K_e]: self.player.activate_shield()
        if keys[pygame.K_SPACE]:
            nb = self.player.shoot()
            if nb: 
                self.bullets.append(nb)
                if self.shoot_sound: self.shoot_sound.play()

        for b in self.bullets[:]:
            b.update()
            if b.x < 0 or b.x > self.WIDTH: self.bullets.remove(b)

        for eb in self.enemy_bullets[:]:
            eb.update()
            if eb.rect.colliderect(self.player.rect):
                if not self.player.shield_active: self.player.hp -= 10
                self.enemy_bullets.remove(eb)
            elif eb.x < 0 or eb.x > self.WIDTH or eb.y < 0 or eb.y > self.HEIGHT: 
                self.enemy_bullets.remove(eb)

        for e in self.enemies[:]:
            e.update(self.player.pos)
            
            # Anti-Tembus & Damage
            dist = math.hypot(self.player.pos[0] - e.x, self.player.pos[1] - e.y)
            if dist < 45:
                if not self.player.shield_active: self.player.hp -= 0.5
            
            # Skill Damage: Spinning Blade
            if self.player.spin_active and dist < 120:
                e.hp -= 2
                self.create_particles(e.x, e.y, GLOW_BLUE)

            for b in self.bullets[:]:
                if e.rect.colliderect(pygame.Rect(b.x, b.y, 10, 10)):
                    e.hp -= 20
                    self.create_particles(e.x, e.y, GLOW_PINK)
                    if b in self.bullets: self.bullets.remove(b)

            # Enemy Shoot - FIX: Mengirim posisi player ke fungsi shoot musuh
            eb = e.shoot(self.player.pos)
            if eb: self.enemy_bullets.append(eb)

            if e.hp <= 0:
                self.enemies.remove(e)
                self.player.score += 10
                self.create_particles(e.x, e.y, WHITE)

        for p in self.particles[:]:
            p.update()
            if p.lifetime <= 0: self.particles.remove(p)

        if not self.enemies:
            self.level += 1
            self.enemies = [Enemy(self.level, self.WIDTH, self.HEIGHT) for _ in range(self.level + 2)]

        if self.player.hp <= 0:
            if self.player.score > self.high_score:
                self.high_score = self.player.score
                self.save_high_score()
            self.state = "MENU"
            self.reset_game()

    def draw_menu(self):
        title = pygame.font.SysFont("Consolas", 80, bold=True).render("Py Space Hunter", True, GLOW_BLUE)
        self.screen.blit(title, (self.WIDTH//2 - 350, self.HEIGHT//3))
        start_txt = self.font.render("CLICK TO START | ESC TO EXIT", True, WHITE)
        self.screen.blit(start_txt, (self.WIDTH//2 - 180, self.HEIGHT//2))
        info_txt = self.font.render("Q: SPIN BLADE | E: SHIELD | SPACE: SHOOT", True, GLOW_GREEN)
        self.screen.blit(info_txt, (self.WIDTH//2 - 230, self.HEIGHT//2 + 80))

    def draw_game(self):
        for p in self.particles: p.draw(self.screen)
        self.player.draw(self.screen)
        for e in self.enemies: e.draw(self.screen)
        for b in self.bullets: pygame.draw.rect(self.screen, GLOW_GREEN, (b.x, b.y, 15, 4))
        for eb in self.enemy_bullets: pygame.draw.circle(self.screen, GLOW_PINK, (int(eb.x), int(eb.y)), 6)
        
        # Player HUD
        pygame.draw.rect(self.screen, (30, 30, 30), (50, 50, 200, 15))
        pygame.draw.rect(self.screen, GLOW_BLUE, (50, 50, max(0, self.player.hp * 2), 15))
        self.screen.blit(self.font.render(f"SCORE: {self.player.score} LVL: {self.level}", True, WHITE), (50, 80))

    def create_particles(self, x, y, color):
        for _ in range(5):
            self.particles.append(Particle(x, y, color))

class Player:
    def __init__(self, x, y):
        self.pos = [x, y]
        self.rect = pygame.Rect(x, y, 40, 40)
        self.hp = 100
        self.score = 0
        self.facing = 1
        self.last_shot = 0
        self.shield_active = False
        self.shield_time = 0
        self.spin_active = False
        self.spin_time = 0
        self.spin_angle = 0

    def update(self, w, h):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] and self.pos[0] > 0: self.pos[0] -= 7; self.facing = -1
        if keys[pygame.K_d] and self.pos[0] < w-40: self.pos[0] += 7; self.facing = 1
        if keys[pygame.K_w] and self.pos[1] > 0: self.pos[1] -= 7
        if keys[pygame.K_s] and self.pos[1] < h-40: self.pos[1] += 7
        self.rect.topleft = self.pos
        
        now = pygame.time.get_ticks()
        if self.shield_active and now - self.shield_time > 3000: self.shield_active = False
        if self.spin_active:
            self.spin_angle += 20
            if now - self.spin_time > 5000: self.spin_active = False

    def activate_shield(self):
        if not self.shield_active:
            self.shield_active = True
            self.shield_time = pygame.time.get_ticks()

    def activate_spin_skill(self):
        if not self.spin_active:
            self.spin_active = True
            self.spin_time = pygame.time.get_ticks()

    def shoot(self):
        now = pygame.time.get_ticks()
        if now - self.last_shot > 250:
            self.last_shot = now
            return Bullet(self.pos[0]+20, self.pos[1]+20, self.facing)
        return None

    def draw(self, surf):
        if self.shield_active:
            pygame.draw.circle(surf, WHITE, (self.pos[0]+20, self.pos[1]+20), 50, 2)
        
        if self.spin_active:
            for i in range(3):
                angle = math.radians(self.spin_angle + (i * 120))
                bx = self.pos[0] + 20 + math.cos(angle) * 80
                by = self.pos[1] + 20 + math.sin(angle) * 80
                pygame.draw.line(surf, GLOW_BLUE, (self.pos[0]+20, self.pos[1]+20), (bx, by), 4)
                pygame.draw.circle(surf, GLOW_BLUE, (int(bx), int(by)), 10)

        pygame.draw.rect(surf, GLOW_BLUE, self.rect, 2, border_radius=5)
        eye_x = self.pos[0] + 25 if self.facing == 1 else self.pos[0] + 5
        pygame.draw.rect(surf, WHITE, (eye_x, self.pos[1]+10, 10, 10))

class Enemy:
    def __init__(self, lvl, w, h):
        self.x, self.y = random.choice([( -50, random.randint(0, h)), (w + 50, random.randint(0, h))])
        self.rect = pygame.Rect(self.x, self.y, 40, 40)
        self.max_hp = 30 + (lvl * 15)
        self.hp = self.max_hp
        self.speed = 2 + (lvl * 0.2)
        self.last_shot = pygame.time.get_ticks() + random.randint(0, 1000)

    def update(self, p_pos):
        angle = math.atan2(p_pos[1] - self.y, p_pos[0] - self.x)
        self.x += math.cos(angle) * self.speed
        self.y += math.sin(angle) * self.speed
        self.rect.topleft = (self.x, self.y)

    def shoot(self, p_pos): # FIX: Sekarang menerima p_pos
        now = pygame.time.get_ticks()
        if now - self.last_shot > 2500:
            self.last_shot = now
            return EnemyBullet(self.x+20, self.y+20, p_pos)
        return None

    def draw(self, surf):
        pygame.draw.rect(surf, GLOW_PINK, self.rect, 2, border_radius=10)
        hp_percent = max(0, self.hp / self.max_hp)
        bar_color = GLOW_GREEN if hp_percent > 0.5 else RED
        pygame.draw.rect(surf, (50, 50, 50), (self.rect.x, self.rect.y - 15, 40, 6))
        pygame.draw.rect(surf, bar_color, (self.rect.x, self.rect.y - 15, int(40 * hp_percent), 6))

class Bullet:
    def __init__(self, x, y, d):
        self.x, self.y, self.d = x, y, d
    def update(self): self.x += 15 * self.d

class EnemyBullet:
    def __init__(self, x, y, p_pos):
        self.x, self.y = x, y
        self.rect = pygame.Rect(x, y, 10, 10)
        angle = math.atan2(p_pos[1] - y, p_pos[0] - x)
        self.speed = 6
        self.dx = math.cos(angle) * self.speed
        self.dy = math.sin(angle) * self.speed

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.rect.topleft = (self.x, self.y)

class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        self.color = color
        self.vx, self.vy = random.uniform(-3, 3), random.uniform(-3, 3)
        self.lifetime = 255
    def update(self):
        self.x += self.vx; self.y += self.vy
        self.lifetime -= 15
    def draw(self, surf):
        if self.lifetime > 0:
            s = pygame.Surface((4,4))
            s.set_alpha(self.lifetime)
            s.fill(self.color)
            surf.blit(s, (self.x, self.y))

if __name__ == "__main__":
    Game().run()