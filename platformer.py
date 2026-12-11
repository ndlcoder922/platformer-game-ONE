import pygame
import math
import random

# ==========================================
# 1. INITIALIZATION & WINDOW SETUP
# ==========================================
pygame.init()
pygame.display.set_caption("Platformer Game")
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()

# ==========================================
# 2. PLAYER, WORLD & ENTITY VARIABLES
# ==========================================
# Player hitbox, physics, animation timers, and health
player = pygame.Rect(100, 400, 44, 56)
run_timer = 0
velocity_y = 0
jumps_left = 2
jump_anim_timer = 0
flip_timer = 0
facing = 1
blast_timer = 0
player_hp = 5
player_max_hp = 5
invincible_timer = 0

# World platforms, collectibles, enemies, and projectiles
platforms = [
    pygame.Rect(0, 550, 3000, 50),
    # pygame.Rect(200, 430, 180, 20),
    # pygame.Rect(480, 320, 180, 20),
    # pygame.Rect(780, 220, 200, 20),
    # pygame.Rect(1080, 350, 220, 20),
    # pygame.Rect(1300, 250, 200, 20)
]
healing = []
enemies = []
blasts = []
farthest_x = 800

# Legacy single-enemy variables (kept for reference)
enemy = pygame.Rect(500, 280, 40, 40)
enemy_speed = 3
enemy_max_hp = 3
enemy_hp = 3

# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================
def generate_world():
    """Procedurally generates floor chunks, floating platforms, enemies, and healing orbs ahead of the player."""
    global farthest_x
    while farthest_x < player.x + 1200:
        # 1. Main floor chunk (with occasional jumpable gaps)
        gap = random.choice([0, 0, 140])
        floor_width = random.randint(450, 650)
        farthest_x += gap
        platforms.append(pygame.Rect(farthest_x, 550, floor_width, 50))

        # 2. Spawn 1 clean floating platform centered in this chunk (no overlapping)
        plat_w = random.randint(160, 220)
        plat_x = farthest_x + (floor_width - plat_w) // 2
        plat_y = random.choice([300, 380, 440])
        platforms.append(pygame.Rect(plat_x, plat_y, plat_w, 20))

        # 3. 50% chance for ONE enemy (either on the floating platform OR the floor)
        if random.random() < 0.5:
            if random.random() < 0.5:
                enemies.append({
                    "rect": pygame.Rect(plat_x + 20, plat_y - 40, 40, 40),
                    "speed": random.choice([-2, 2]),
                    "hp": 3,
                    "max_hp": 3,
                    "min_x": plat_x,
                    "max_x": plat_x + plat_w
                })
            else:
                enemies.append({
                    "rect": pygame.Rect(farthest_x + 60, 510, 40, 40),
                    "speed": random.choice([-3, 3]),
                    "hp": 3,
                    "max_hp": 3,
                    "min_x": farthest_x + 20,
                    "max_x": farthest_x + floor_width - 20
                })

        # 4. 25% chance for a healing orb high above the floating platform
        if random.random() < 0.25:
            healing.append(pygame.Rect(plat_x + plat_w // 2 - 10, plat_y - 30, 20, 20))

        farthest_x += floor_width


def draw_limb(pts, color, width=5):
    """Draws a multi-segment limb with rounded joints."""
    pygame.draw.lines(screen, color, False, pts, width)
    for pt in pts:
        pygame.draw.circle(screen, color, (int(pt[0]), int(pt[1])), width // 2)

def create_brick_tile():
    """Create a 120x60 seamless stone brick surface to tile across the background."""
    tile_w, tile_h = 120, 60
    tile = pygame.Surface((tile_w, tile_h))
    mortar_color = (12, 12, 16) # Shadow Mortar
    stone_color = (26, 27, 34) # Dark castle stone
    highlight_color = (35, 37, 46) # Subtle chipped top edge
    shadow_color = (18, 19, 25) # Bottom bevel shadow

    tile.fill (mortar_color)

    # Top Row: 2 bricks
    for col in range(2):
        bx = col * 60 + 2
        pygame.draw.rect (tile, stone_color, (bx, 2, 56, 26))
        pygame.draw.rect (tile, highlight_color, (bx, 2, 56, 2))
        pygame.draw.rect (tile, shadow_color, (bx, 25, 56, 3))

    # Bottom Row: Staggered Offset
    for col in range(-1,2):
        bx = col * 60 + 2 
        pygame.draw.rect(tile, stone_color, (bx, 32, 56, 26))
        pygame.draw.rect(tile, highlight_color, (bx, 32, 56, 2))
        pygame.draw.rect(tile, shadow_color, (bx, 55, 56, 3))

    return tile

def create_torch_glow(radius=140):
    """Pre-renders a soft warm light circle for fast additive blending"""
    surf = pygame.Surface((radius * 2, radius * 2))
    surf.fill((0, 0, 0))
    for r in range(radius, 0, -4):
        # Smooth quadratic falloff from warm gold center to black edge
        intensity = (1 - r / radius) ** 2
        color = (
            int(110 * intensity), # Red
            int(60 * intensity), # Green
            int(15 * intensity) # Blue
        )
        pygame.draw.circle(surf, color, (radius, radius), r)
    return surf
        
brick_tile = create_brick_tile()
torch_glow = create_torch_glow(140)

# ==========================================
# 4. MAIN GAME LOOP
# ==========================================
running = True
while running:
    # ------------------------------------------
    # A. INPUT & EVENT HANDLING
    # ------------------------------------------
    keys = pygame.key.get_pressed()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            # Fire Kamehameha blast
            if event.key == pygame.K_SPACE:
                blast_timer = 15
                if facing == 1:
                    rect = pygame.Rect(player.right, player.y + 15, 15, 10)
                else:
                    rect = pygame.Rect(player.left - 15, player.y + 15, 15, 10)
                blasts.append({"rect": rect, "dir": facing})
            # Single & double jump triggers
            elif event.key == pygame.K_w and jumps_left > 0:
                if jumps_left == 2:
                    jump_anim_timer = 4
                elif jumps_left == 1:
                    flip_timer = 16
                velocity_y = -14
                jumps_left -= 1

    # ------------------------------------------
    # B. WORLD GENERATION & CLEANUP
    # ------------------------------------------
    generate_world()
    platforms = [p for p in platforms if p.right > player.x - 1200]
    healing = [h for h in healing if h.right > player.x - 1200]
    enemies = [e for e in enemies if e["rect"].right > player.x - 1200]

    # ------------------------------------------
    # C. TIMERS & PLAYER MOVEMENT / PHYSICS
    # ------------------------------------------
    # Decrement active animation & invincibility timers
    if blast_timer > 0:
        blast_timer -= 1
    if jump_anim_timer > 0:
        jump_anim_timer -= 1
    if flip_timer > 0:
        flip_timer -= 1
    if invincible_timer > 0:
        invincible_timer -= 1

    # Horizontal movement
    moving = False
    if keys[pygame.K_a]:
        player.x -= 5
        facing = -1
        moving = True
    if keys[pygame.K_d]:
        player.x += 5
        facing = 1
        moving = True

    if moving and jumps_left > 0:
        run_timer += 0.2
    else:
        run_timer = 0

    # Left world boundary
    if player.left < 0:
        player.left = 0
    # if player.right > 800:
    #     player.right = 800

    # Horizontal platform collisions
    for plat in platforms:
        if player.colliderect(plat):
            if keys[pygame.K_d]:
                player.right = plat.left
            elif keys[pygame.K_a]:
                player.left = plat.right

    # Gravity & vertical movement
    velocity_y += 0.7
    player.y += velocity_y
    if player.top > 700:
        print("Fell into the abyss! Game Over")
        running = False

    # Vertical platform collisions (landing & head-bonks)
    for plat in platforms:
        if player.colliderect(plat):
            if velocity_y > 0:
                player.bottom = plat.top
                velocity_y = 0
                jumps_left = 2
            # Comment this out if you want to allow jumping through platforms from below
            elif velocity_y < 0:
                player.top = plat.bottom
                velocity_y = 0

    # ------------------------------------------
    # D. PROJECTILES, ENEMIES & COLLECTIBLES LOGIC
    # ------------------------------------------
    # Move blasts and check collisions with enemies & platforms
    for blast in blasts[:]:
        blast["rect"].x += 12 * blast["dir"]
        if abs(blast["rect"].x - player.x) > 800:
            blasts.remove(blast)
            continue

        hit_something = False
        for e in enemies[:]:
            if blast["rect"].colliderect(e["rect"]):
                blasts.remove(blast)
                e["hp"] -= 1
                if e["hp"] <= 0:
                    enemies.remove(e)
                hit_something = True
                break

        if not hit_something:
            for plat in platforms:
                if blast["rect"].colliderect(plat):
                    blasts.remove(blast)
                    break

    # Update enemy patrol & player damage collisions
    for e in enemies:
        e["rect"].x += e["speed"]
        if e["rect"].left < e["min_x"] or e["rect"].right > e["max_x"]:
            e["speed"] *= -1
        if player.colliderect(e["rect"]) and invincible_timer <= 0:
            player_hp -= 1
            invincible_timer = 60
            if player_hp <= 0:
                print("Game Over")
                running = False
                

    # Collect healing orbs if missing HP
    for heal in healing[:]:
        if player.colliderect(heal):
            if player_hp < player_max_hp:
                player_hp += 1
                healing.remove(heal)

    # ------------------------------------------
    # E. CAMERA & RENDERING
    # ------------------------------------------
    camera_x = player.centerx - 400
    camera_y = player.centery - 300

    parallax_x = int(camera_x * 0.4) % 120
    parallax_y = int(camera_y * 0.4) % 60
    for x in range(-parallax_x, 800, 120):
        for y in range(-parallax_y, 600, 60):
            screen.blit(brick_tile, (x, y))

    # Draw repeating wall torches & warm light halos on the background wall
    bg_cam_x = int(camera_x * 0.4)
    bg_cam_y = int(camera_y * 0.4)
    torch_spacing = 360  # One torch every 3 brick tiles horizontally
    torch_world_y = 260  # Wall height where torches are mounted

    first_torch_x = (bg_cam_x // torch_spacing) * torch_spacing
    for tx_world in range(first_torch_x, bg_cam_x + 800 + torch_spacing, torch_spacing):
        tx = tx_world - bg_cam_x
        ty = torch_world_y - bg_cam_y

        # Subtle deterministic flicker per torch using math.sin
        flicker = math.sin(pygame.time.get_ticks() * 0.012 + tx_world) * 3

        # 1. Warm light glow blended onto the dark bricks
        glow_pos = (tx - torch_glow.get_width() // 2, int(ty - 14 - torch_glow.get_height() // 2))
        screen.blit(torch_glow, glow_pos, special_flags=pygame.BLEND_RGB_ADD)

        # 2. Iron wall bracket & wooden torch handle
        pygame.draw.rect(screen, (20, 20, 24), (tx - 6, ty - 2, 12, 4))
        pygame.draw.polygon(screen, (95, 58, 30), [(tx - 3, ty - 8), (tx + 3, ty - 8), (tx + 2, ty + 14), (tx - 2, ty + 14)])
        pygame.draw.rect(screen, (35, 35, 42), (tx - 4, ty - 9, 8, 3))

        # 3. Layered flickering flame (outer orange, inner yellow, white-hot core)
        pygame.draw.polygon(screen, (255, 110, 20), [(tx - 6, ty - 9), (tx + 6, ty - 9), (tx + flicker * 0.4, ty - 25 - flicker)])
        pygame.draw.polygon(screen, (255, 210, 60), [(tx - 3, ty - 9), (tx + 3, ty - 9), (tx + flicker * 0.2, ty - 19 - flicker * 0.6)])
        pygame.draw.circle(screen, (255, 250, 220), (tx, ty - 11), 2)

    # Draw platforms
    for plat in platforms:
        pygame.draw.rect(screen, (80, 200, 120), plat.move(-camera_x, -camera_y))

    # Draw animated stickman player
    p = player.move(-camera_x, -camera_y)
    front_color = (40, 200, 255)
    back_color = (20, 130, 185)
    cx = p.centerx
    cy = p.centery

    # State 1: 4-frame double jump flip
    if flip_timer > 0:
        flip_frame = (16 - flip_timer) // 4
        angle = flip_frame * (math.pi / 2) * facing

        def rot(ox, oy):
            rx = ox * math.cos(angle) - oy * math.sin(angle)
            ry = ox * math.sin(angle) + oy * math.cos(angle)
            return (cx + rx, cy + ry)

        draw_limb([rot(0, 6), rot(facing * 7, 7), rot(facing * 3, 15)], back_color, 5)
        pygame.draw.circle(screen, front_color, (int(rot(0, -14)[0]), int(rot(0, -14)[1])), 8)
        draw_limb([rot(0, -7), rot(0, 6)], front_color, 6)
        draw_limb([rot(0, 6), rot(facing * 10, 4), rot(facing * 6, 13)], front_color, 5)
        draw_limb([rot(0, -4), rot(facing * 9, -2), rot(facing * 7, 5)], front_color, 4)

    # State 2: 4-frame ground jump (2 frames squat, 2 frames push-off)
    elif jump_anim_timer > 0:
        if jump_anim_timer >= 3:
            head_y, hip_y = p.y + 22, p.y + 44
            pygame.draw.circle(screen, front_color, (cx + facing * 3, head_y), 9)
            draw_limb([(cx + facing * 3, head_y + 7), (cx, hip_y)], front_color, 6)
            draw_limb([(cx, hip_y), (cx + 11, hip_y + 4), (cx + 7, p.bottom - 2)], front_color, 5)
            draw_limb([(cx, hip_y), (cx - 11, hip_y + 4), (cx - 7, p.bottom - 2)], front_color, 5)
            draw_limb([(cx + facing * 2, head_y + 11), (cx - facing * 10, head_y + 16), (cx - facing * 14, head_y + 12)], front_color, 4)
        else:
            head_y, hip_y = p.y + 4, p.y + 32
            pygame.draw.circle(screen, front_color, (cx, head_y), 9)
            draw_limb([(cx, head_y + 7), (cx, hip_y)], front_color, 6)
            draw_limb([(cx, hip_y), (cx - 3, p.bottom)], front_color, 5)
            draw_limb([(cx, hip_y), (cx + 3, p.bottom)], front_color, 5)
            draw_limb([(cx, head_y + 11), (cx - 7, head_y + 2), (cx - 5, head_y - 6)], front_color, 4)
            draw_limb([(cx, head_y + 11), (cx + 7, head_y + 2), (cx + 5, head_y - 6)], front_color, 4)

    # State 3: Mid-air soaring stance (in air & not flipping)
    elif jumps_left < 2:
        tilt = facing * 6
        head_x, head_y = cx + tilt, p.y + 12
        shoulder_x, shoulder_y = cx + (tilt // 2), p.y + 22
        hip_x, hip_y = cx - (tilt // 2), p.y + 36

        draw_limb([(hip_x, hip_y), (hip_x - tilt + 3, p.bottom - 5)], back_color, 5)
        if blast_timer == 0:
            draw_limb([(shoulder_x, shoulder_y), (shoulder_x - facing * 8, shoulder_y + 11)], back_color, 4)

        pygame.draw.circle(screen, front_color, (head_x, head_y), 9)
        draw_limb([(head_x, head_y + 7), (hip_x, hip_y)], front_color, 6)
        draw_limb([(hip_x, hip_y), (hip_x - tilt - 2, p.bottom - 3)], front_color, 5)

        if blast_timer > 0:
            elbow_x, hand_x = shoulder_x + facing * 12, shoulder_x + facing * 24
            draw_limb([(shoulder_x, shoulder_y - 1), (elbow_x, shoulder_y - 4), (hand_x, shoulder_y - 2)], front_color, 4)
            draw_limb([(shoulder_x, shoulder_y + 2), (elbow_x, shoulder_y + 5), (hand_x, shoulder_y + 3)], front_color, 4)
            orb_pos = (hand_x + facing * 6, shoulder_y)
            pygame.draw.circle(screen, (150, 245, 255), orb_pos, 9)
            pygame.draw.circle(screen, (255, 255, 255), orb_pos, 5)
        else:
            draw_limb([(shoulder_x, shoulder_y), (shoulder_x - facing * 11, shoulder_y + 8)], front_color, 4)

    # State 4 & 5: Grounded (4-frame run or idle stance)
    else:
        lean = facing * 4 if run_timer > 0 else 0
        head_x, head_y = cx + lean, p.y + 10
        shoulder_x, shoulder_y = cx + (lean // 2), p.y + 21
        hip_x, hip_y = cx, p.y + 36
        frame = int(run_timer) % 4

        leg_frames = [
            {"f_knee": (8, 9),  "f_foot": (14, 18), "b_knee": (-6, 10), "b_foot": (-14, 17)},
            {"f_knee": (1, 10), "f_foot": (-2, 18), "b_knee": (4, 6),   "b_foot": (-5, 13)},
            {"f_knee": (11, 7), "f_foot": (9, 15),  "b_knee": (-8, 10), "b_foot": (-16, 18)},
            {"f_knee": (10, 8), "f_foot": (15, 16), "b_knee": (-3, 8),  "b_foot": (-12, 12)},
        ]
        arm_frames = [
            {"f_elbow": (-8, 7), "f_hand": (-3, 13), "b_elbow": (7, 6),  "b_hand": (13, 2)},
            {"f_elbow": (-2, 8), "f_hand": (3, 13),  "b_elbow": (1, 8),  "b_hand": (6, 12)},
            {"f_elbow": (7, 6),  "f_hand": (13, 2),  "b_elbow": (-8, 7), "b_hand": (-3, 13)},
            {"f_elbow": (4, 7),  "f_hand": (10, 6),  "b_elbow": (-5, 7), "b_hand": (0, 12)},
        ]

        if run_timer > 0:
            lf = leg_frames[frame]
            bk = (hip_x + lf["b_knee"][0] * facing, hip_y + lf["b_knee"][1])
            bf = (hip_x + lf["b_foot"][0] * facing, hip_y + lf["b_foot"][1])
            draw_limb([(hip_x, hip_y), bk, bf], back_color, 5)
            pygame.draw.circle(screen, back_color, (int(bf[0] + facing * 2), int(bf[1])), 3)

            if blast_timer == 0:
                af = arm_frames[frame]
                be = (shoulder_x + af["b_elbow"][0] * facing, shoulder_y + af["b_elbow"][1])
                bh = (shoulder_x + af["b_hand"][0] * facing, shoulder_y + af["b_hand"][1])
                draw_limb([(shoulder_x, shoulder_y), be, bh], back_color, 4)

        pygame.draw.circle(screen, front_color, (head_x, head_y), 9)
        draw_limb([(head_x, head_y + 7), (hip_x, hip_y)], front_color, 6)

        if run_timer > 0:
            lf = leg_frames[frame]
            fk = (hip_x + lf["f_knee"][0] * facing, hip_y + lf["f_knee"][1])
            ff = (hip_x + lf["f_foot"][0] * facing, hip_y + lf["f_foot"][1])
            draw_limb([(hip_x, hip_y), fk, ff], front_color, 5)
            pygame.draw.circle(screen, front_color, (int(ff[0] + facing * 2), int(ff[1])), 3)
        else:
            draw_limb([(hip_x, hip_y), (hip_x - 6, hip_y + 10), (hip_x - 9, p.bottom - 2)], front_color, 5)
            draw_limb([(hip_x, hip_y), (hip_x + 6, hip_y + 10), (hip_x + 9, p.bottom - 2)], front_color, 5)
            pygame.draw.circle(screen, front_color, (hip_x - 10, p.bottom - 2), 3)
            pygame.draw.circle(screen, front_color, (hip_x + 10, p.bottom - 2), 3)

        if blast_timer > 0:
            elbow_x, hand_x = shoulder_x + facing * 12, shoulder_x + facing * 24
            draw_limb([(shoulder_x, shoulder_y - 1), (elbow_x, shoulder_y - 4), (hand_x, shoulder_y - 2)], front_color, 4)
            draw_limb([(shoulder_x, shoulder_y + 2), (elbow_x, shoulder_y + 5), (hand_x, shoulder_y + 3)], front_color, 4)
            orb_pos = (hand_x + facing * 6, shoulder_y)
            pygame.draw.circle(screen, (150, 245, 255), orb_pos, 9)
            pygame.draw.circle(screen, (255, 255, 255), orb_pos, 5)
        elif run_timer > 0:
            af = arm_frames[frame]
            fe = (shoulder_x + af["f_elbow"][0] * facing, shoulder_y + af["f_elbow"][1])
            fh = (shoulder_x + af["f_hand"][0] * facing, shoulder_y + af["f_hand"][1])
            draw_limb([(shoulder_x, shoulder_y), fe, fh], front_color, 4)
        else:
            draw_limb([(shoulder_x, shoulder_y), (shoulder_x - 8, shoulder_y + 7), (shoulder_x - 6, shoulder_y + 14)], front_color, 4)
            draw_limb([(shoulder_x, shoulder_y), (shoulder_x + 8, shoulder_y + 7), (shoulder_x + 6, shoulder_y + 14)], front_color, 4)

    # Draw enemies and their health bars
    for e in enemies:
        e_screen = e["rect"].move(-camera_x, -camera_y)
        pygame.draw.rect(screen, (255, 80, 80), e_screen)

        bar_width = 40
        bar_height = 6
        pygame.draw.rect(screen, (120, 30, 30), (e_screen.x, e_screen.top - 12, bar_width, bar_height))
        green_width = int(bar_width * (e["hp"] / e["max_hp"]))
        pygame.draw.rect(screen, (50, 230, 90), (e_screen.x, e_screen.top - 12, green_width, bar_height))

    # Draw player health bar
    if player:
        player_screen_rect = player.move(-camera_x, -camera_y)
        bar_width = 40
        bar_height = 6
        bar_x = player_screen_rect.x
        bar_y = player_screen_rect.top - 12

        pygame.draw.rect(screen, (120, 30, 30), (bar_x, bar_y, bar_width, bar_height))
        green_width = int(bar_width * (player_hp / player_max_hp))
        pygame.draw.rect(screen, (50, 230, 90), (bar_x, bar_y, green_width, bar_height))

    # Draw blasts
    for blast in blasts:
        pygame.draw.rect(screen, (80, 230, 255), blast["rect"].move(-camera_x, -camera_y))

    # Draw healing orbs with white cross
    for heal in healing:
        heal_screen = heal.move(-camera_x, -camera_y)
        cx, cy = heal_screen.center
        pygame.draw.circle(screen, (30, 180, 80), heal_screen.center, heal_screen.width // 2)
        pygame.draw.rect(screen, (255, 255, 255), (cx - 5, cy - 2, 10, 4))
        pygame.draw.rect(screen, (255, 255, 255), (cx - 2, cy - 5, 4, 10))

    # Flip display and cap at 60 FPS
    pygame.display.flip()
    clock.tick(60)

pygame.quit()