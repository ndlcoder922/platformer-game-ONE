import pygame
import math


pygame.init()
pygame.display.set_caption("Platformer Game")
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()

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

platforms = [
    pygame.Rect(0, 550, 3000, 50),    
    pygame.Rect(200, 430, 180, 20),
    pygame.Rect(480, 320, 180, 20),
    pygame.Rect(780, 220, 200, 20),   
    pygame.Rect(1080, 350, 220, 20),  
    pygame.Rect(1300, 250, 200, 20)
]

healing = [
    pygame.Rect(250, 405, 20, 20)
    ]

enemy = pygame.Rect(500, 280, 40, 40)
enemy_speed = 3
enemy_max_hp = 3
enemy_hp = 3
blasts = []


running = True
while running:
    keys = pygame.key.get_pressed()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                blast_timer = 15
                if facing == 1:
                    rect = pygame.Rect(player.right, player.y + 15, 15, 10)
                else:
                    rect = pygame.Rect(player.left - 15, player.y + 15, 15, 10)
                blasts.append({"rect": rect, "dir": facing})
            elif event.key == pygame.K_w and jumps_left > 0:
                if jumps_left == 2:
                    jump_anim_timer = 4
                elif jumps_left == 1:
                    flip_timer = 16
                velocity_y = -14    
                jumps_left -= 1

    if blast_timer > 0:
        blast_timer -= 1
    if jump_anim_timer > 0:
        jump_anim_timer -= 1
    if flip_timer > 0:
        flip_timer -= 1

    if invincible_timer > 0:
        invincible_timer -= 1
    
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
    
    if player.left < 0:
        player.left = 0
    #if player.right > 800:
        #player.right = 800

    for plat in platforms:
        if player.colliderect(plat):
            if keys[pygame.K_d]:
                player.right = plat.left
            elif keys[pygame.K_a]:
                player.left = plat.right

    velocity_y += 0.7
    player.y += velocity_y

    for plat in platforms:
        if player.colliderect(plat):
            if velocity_y > 0:
                player.bottom = plat.top
                velocity_y = 0
                jumps_left = 2
            # comment this out if you want to allow the player to jump through platforms from below
            elif velocity_y < 0:
                player.top = plat.bottom
                velocity_y = 0
    
    for blast in blasts[:]:
        blast["rect"].x += 12 * blast["dir"]
        if abs(blast["rect"].x - player.x) > 800:
            blasts.remove(blast)
        elif enemy and blast["rect"].colliderect(enemy):
                blasts.remove(blast)
                enemy_hp -= 1
                if enemy_hp <= 0:
                    enemy = None
        else:
            for plat in platforms: 
                if blast["rect"].colliderect(plat):
                    blasts.remove(blast)
                    break
        

    if enemy:
        enemy.x += enemy_speed
        if enemy.left < 480 or enemy.right > 660:
            enemy_speed *= -1
        if player.colliderect(enemy) and invincible_timer <= 0:
                player_hp -= 1
                invincible_timer = 60  # Make the player invincible for 60 frames
                if player_hp <= 0:
                    print("Game Over")

    for heal in healing:
        if player.colliderect(heal):
            if player_hp < player_max_hp:
                player_hp += 1
                healing.remove(heal)
            elif player_hp == player_max_hp:
                pass

    camera_x = player.centerx - 400
    camera_y = player.centery - 300

    screen.fill((30, 30, 40))

    for plat in platforms:
        pygame.draw.rect(screen, (80, 200, 120), plat.move(-camera_x, -camera_y))

    p = player.move(-camera_x, -camera_y)
    front_color = (40, 200, 255)
    back_color = (20, 130, 185)

    def draw_limb(pts, color, width=5):
        pygame.draw.lines(screen, color, False, pts, width)
        for pt in pts:
            pygame.draw.circle(screen, color, (int(pt[0]), int(pt[1])), width // 2)

    cx = p.centerx
    cy = p.centery

    # --- STATE 1: 4-FRAME DOUBLE JUMP FLIP ---
    if flip_timer > 0:
        # Maps 16..1 into 4 distinct 90-degree flip frames (0, 1, 2, 3)
        flip_frame = (16 - flip_timer) // 4
        angle = flip_frame * (math.pi / 2) * facing  # 0°, 90°, 180°, 270°

        def rot(ox, oy):
            rx = ox * math.cos(angle) - oy * math.sin(angle)
            ry = ox * math.sin(angle) + oy * math.cos(angle)
            return (cx + rx, cy + ry)

        # Tucked back leg
        draw_limb([rot(0, 6), rot(facing * 7, 7), rot(facing * 3, 15)], back_color, 5)

        # Tucked somersault pose rotated through 4 angles
        pygame.draw.circle(screen, front_color, (int(rot(0, -14)[0]), int(rot(0, -14)[1])), 8)
        draw_limb([rot(0, -7), rot(0, 6)], front_color, 6)
        # Tucked front leg
        draw_limb([rot(0, 6), rot(facing * 10, 4), rot(facing * 6, 13)], front_color, 5)
        # Tucked arms
        draw_limb([rot(0, -4), rot(facing * 9, -2), rot(facing * 7, 5)], front_color, 4)

    # --- STATE 2: 4-FRAME GROUND JUMP (2 FRAMES SQUAT, 2 FRAMES PUSH-OFF) ---
    elif jump_anim_timer > 0:
        if jump_anim_timer >= 3:
            # Frames 1-2: Deep crouch/squat before launch
            head_y, hip_y = p.y + 22, p.y + 44
            pygame.draw.circle(screen, front_color, (cx + facing * 3, head_y), 9)
            draw_limb([(cx + facing * 3, head_y + 7), (cx, hip_y)], front_color, 6)
            # Bent knees squatting low
            draw_limb([(cx, hip_y), (cx + 11, hip_y + 4), (cx + 7, p.bottom - 2)], front_color, 5)
            draw_limb([(cx, hip_y), (cx - 11, hip_y + 4), (cx - 7, p.bottom - 2)], front_color, 5)
            # Arms pulled back ready to swing up
            draw_limb([(cx + facing * 2, head_y + 11), (cx - facing * 10, head_y + 16), (cx - facing * 14, head_y + 12)], front_color, 4)
        else:
            # Frames 3-4: Explosive upward stretch & push-off
            head_y, hip_y = p.y + 4, p.y + 32
            pygame.draw.circle(screen, front_color, (cx, head_y), 9)
            draw_limb([(cx, head_y + 7), (cx, hip_y)], front_color, 6)
            # Straight extended legs pushing off
            draw_limb([(cx, hip_y), (cx - 3, p.bottom)], front_color, 5)
            draw_limb([(cx, hip_y), (cx + 3, p.bottom)], front_color, 5)
            # Arms thrust upward
            draw_limb([(cx, head_y + 11), (cx - 7, head_y + 2), (cx - 5, head_y - 6)], front_color, 4)
            draw_limb([(cx, head_y + 11), (cx + 7, head_y + 2), (cx + 5, head_y - 6)], front_color, 4)

    # --- STATE 3: MID-AIR SOARING STANCE (WHEN IN AIR & NOT FLIPPING) ---
    elif jumps_left < 2:
        # Sleek, aerodynamic soaring pose tilted slightly into the jump
        tilt = facing * 6
        head_x, head_y = cx + tilt, p.y + 12
        shoulder_x, shoulder_y = cx + (tilt // 2), p.y + 22
        hip_x, hip_y = cx - (tilt // 2), p.y + 36

        draw_limb([(hip_x, hip_y), (hip_x - tilt + 3, p.bottom - 5)], back_color, 5)
        if blast_timer == 0:
            draw_limb([(shoulder_x, shoulder_y), (shoulder_x - facing * 8, shoulder_y + 11)], back_color, 4)
        

        pygame.draw.circle(screen, front_color, (head_x, head_y), 9)
        draw_limb([(head_x, head_y + 7), (hip_x, hip_y)], front_color, 6)
        # Straight trailing legs
        draw_limb([(hip_x, hip_y), (hip_x - tilt - 2, p.bottom - 3)], front_color, 5)

        if blast_timer > 0:
            elbow_x, hand_x = shoulder_x + facing * 12, shoulder_x + facing * 24
            draw_limb([(shoulder_x, shoulder_y - 1), (elbow_x, shoulder_y - 4), (hand_x, shoulder_y - 2)], front_color, 4)
            draw_limb([(shoulder_x, shoulder_y + 2), (elbow_x, shoulder_y + 5), (hand_x, shoulder_y + 3)], front_color, 4)
            orb_pos = (hand_x + facing * 6, shoulder_y)
            pygame.draw.circle(screen, (150, 245, 255), orb_pos, 9)
            pygame.draw.circle(screen, (255, 255, 255), orb_pos, 5)
        else:
            # Arms swept back like soaring/gliding through the air
            draw_limb([(shoulder_x, shoulder_y), (shoulder_x - facing * 11, shoulder_y + 8)], front_color, 4)
            #draw_limb([(shoulder_x, shoulder_y), (shoulder_x - facing * 8, shoulder_y + 11)], back_color, 4)
    # --- STATE 4 & 5: GROUNDED (4-FRAME RUN OR IDLE) ---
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
    
    if enemy:
        enemy_screen_rect = enemy.move(-camera_x, -camera_y)
        pygame.draw.rect(screen, (255, 80, 80), enemy_screen_rect)

        bar_width = 40
        bar_height = 6
        bar_x = enemy_screen_rect.x
        bar_y = enemy_screen_rect.top - 12

        pygame.draw.rect(screen, (120, 30, 30), (bar_x, bar_y, bar_width, bar_height))
        green_width = int(bar_width * (enemy_hp / enemy_max_hp))
        pygame.draw.rect(screen, (50, 230, 90), (bar_x, bar_y, green_width, bar_height))

    if player:
            player_screen_rect = player.move(-camera_x, -camera_y)

            bar_width = 40
            bar_height = 6
            bar_x = player_screen_rect.x
            bar_y = player_screen_rect.top - 12
            
            pygame.draw.rect(screen, (120, 30, 30), (bar_x, bar_y, bar_width, bar_height))
            green_width = int(bar_width * (player_hp / player_max_hp))
            pygame.draw.rect(screen, (50, 230, 90), (bar_x, bar_y, green_width, bar_height))

    for blast in blasts:
        pygame.draw.rect(screen, (80, 230, 255), blast["rect"].move(-camera_x, -camera_y))

    for heal in healing:
        heal_screen = heal.move(-camera_x, -camera_y)
        cx, cy = heal_screen.center
        pygame.draw.circle(screen, (30, 180, 80), heal_screen.center, heal_screen.width // 2)

        pygame.draw.rect(screen, (255, 255, 255), (cx - 5, cy - 2, 10, 4))
        pygame.draw.rect(screen, (255, 255, 255), (cx - 2, cy - 5, 4, 10))

    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()