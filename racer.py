import pygame
import random
import json
import os
import time

pygame.init()

window_width = 480
window_height = 720
screen = pygame.display.set_mode((window_width, window_height))
pygame.display.set_caption("Racer")
clock = pygame.time.Clock()
fps = 60


BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (100, 100, 100)
RED = (220, 50, 50)
GREEN = (50, 200, 80)
BLUE= (50, 120, 220)
YELLOW = (240, 200, 0)
ORANGE = (240, 130, 0)
CYAN = (0,200, 220)
PURPLE = (160, 40, 220)


road_x_pos = 80
road_width = 320
road_lane_number = 3
road_lane_width = road_width // road_lane_number
road_lanes = [road_x_pos + road_lane_width * i + road_lane_width // 2 for i in range(road_lane_number)]

race_finish_distance = 1000
settings_file_name = "settings.json"
leads_file_name = "leaderboard.json"

car_colors = {"Red": RED, "Blue": BLUE, "Green": GREEN, "Yellow": YELLOW, "Purple": PURPLE}
difficulties = ["Easy", "Normal", "Hard"]
difficulty_speed = {"Easy": 3, "Normal": 5, "Hard": 7}
difficulty_spawn = {"Easy": 180, "Normal": 110, "Hard": 70}
enemy_colors = [RED, BLUE, (180,160,0), GREEN, PURPLE]

# useful functions

def draw_text(surf, text, size, color, x, y, center=True):
    f = pygame.font.SysFont("consolas", size, bold=True)
    s = f.render(str(text), True, color)
    r = s.get_rect(center=(x, y)) if center else s.get_rect(topleft=(x, y))
    surf.blit(s, r)

def draw_btn(rect, label, color):
    c = tuple(min(255, v+50) for v in color) if rect.collidepoint(pygame.mouse.get_pos()) else color
    pygame.draw.rect(screen, c, rect)
    draw_text(screen, label, 22, WHITE, rect.centerx, rect.centery)

def check_button_click(rect, ev):
    return ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and rect.collidepoint(ev.pos)

# load/write data

def load_settings():
    d = {"car_color": "Red", "difficulty": "Normal"}
    if os.path.exists(settings_file_name):
        try:
            saved = json.load(open(settings_file_name))
            d.update(saved)
        except:
            pass
    return d

def save_settings(s):
    json.dump(s, open(settings_file_name, "w"), indent=4)

def load_lb():
    if os.path.exists(leads_file_name):
        return json.load(open(leads_file_name))
        
    return []

def save_lb(lb):
    json.dump(lb, open(leads_file_name, "w"), indent=4)

def push_score(lb, name, score, dist, coins):
    lb.append({"name": name, "score": score, "dist": int(dist), "coins": coins})
    lb.sort(key=lambda x: x["score"], reverse=True)
    return lb[:10]



def new_game(name):
    base = difficulty_speed[settings["difficulty"]]
    return {
        "player_name": name,
        "stripe_y":    0.0,
        "base_speed":  float(base),
        "player_lane": 1,
        "player_x":    float(road_lanes[1]),
        "player_y":    float(window_height - 120),
        "move_cd":     0,
        "shield":      False,
        "nitro":       False,
        "nitro_end":   0.0,
        "active_pu":   "",
        "pu_end":      0.0,
        "slow_until":  0.0,
        "score":       0,
        "coins":       0,
        "distance":    0.0,
        "enemy_t":     0,
        "obs_t":       0,
        "coin_t":      0,
        "pu_t":        0,
        "event_t":     0,
        "enemies":     [],
        "obstacles":   [],
        "coin_list":   [],
        "powerups":    [],
        "events":      [],
        "dead":        False,
        "finished":    False,
    }


def draw_road(stripe_y):
    screen.fill((60, 60, 60))
    pygame.draw.rect(screen, (55, 55, 55), (road_x_pos, 0, road_width, window_height))
    pygame.draw.line(screen, WHITE, (road_x_pos, 0), (road_x_pos, window_height), 3)
    pygame.draw.line(screen, WHITE, (road_x_pos+road_width, 0), (road_x_pos+road_width, window_height), 3)
    for lane in range(1, road_lane_number):
        x = road_x_pos + road_lane_width * lane
        y = int(stripe_y) - 60
        while y < window_height:
            pygame.draw.rect(screen, WHITE, (x-2, y, 4, 40))
            y += 100

def draw_player(g):
    x, y  = int(g["player_x"]), int(g["player_y"])
    color = car_colors[settings["car_color"]]
    pygame.draw.rect(screen, color, (x-18, y-30, 36, 60))

def draw_enemy(e):
    x, y = int(e["x"]), int(e["y"])
    pygame.draw.rect(screen, e["color"], (x-18, y-28, 36, 56))

def draw_obstacle(o):
    x, y = int(o["x"]), int(o["y"])
    k = o["kind"]
    if k == "oil":
        pygame.draw.ellipse(screen, (20,20,100), (x-24, y-10, 48, 20))
        pygame.draw.ellipse(screen, (60,60,180), (x-16, y-6, 32, 12), 2)
    elif k == "pothole":
        pygame.draw.ellipse(screen, (60, 60, 60), (x-20, y-10, 40, 20))
        pygame.draw.ellipse(screen, BLACK, (x-14, y-6, 28, 12))
    elif k == "barrier":
        pygame.draw.rect(screen, ORANGE, (x-24, y-10, 48, 20))
        for sx in range(x-24, x+24, 12):
            pygame.draw.rect(screen, BLACK, (sx, y-10, 6, 20))
    elif k == "bump":
        pygame.draw.rect(screen, GRAY, (x-24, y-8, 48, 16))
        pygame.draw.line(screen, WHITE, (x-18, y), (x+18, y), 2)

def draw_coin(c):
    x, y = int(c["x"]), int(c["y"])
    col  = {1: YELLOW, 5: ORANGE, 10: CYAN}[c["value"]]
    pygame.draw.circle(screen, col, (x, y), 12)
    draw_text(screen, str(c["value"]), 12, BLACK, x, y)

def draw_powerup(p):
    x, y = int(p["x"]), int(p["y"])
    col  = {"nitro": ORANGE, "shield": CYAN, "repair": GREEN}[p["kind"]]
    sym  = {"nitro": "N", "shield": "S", "repair": "R"}[p["kind"]]
    pygame.draw.rect(screen, col, (x-16, y-16, 32, 32))
    draw_text(screen, sym, 18, BLACK, x, y)

def draw_event(ev):
    x, y = int(ev["x"]), int(ev["y"])
    if ev["kind"] == "nitro_strip":
        pygame.draw.rect(screen, GREEN, (x-road_lane_width//2+4, y-10, road_lane_width-8, 20), border_radius=4)
        draw_text(screen, "NITRO", 12, BLACK, x, y)
    else:
        pygame.draw.rect(screen, RED,    (x-22, y-10, 44, 20), border_radius=3)
        pygame.draw.rect(screen, YELLOW, (x-22, y-10, 44, 20), 2, border_radius=3)

def draw_hud(g):
    # left panel
    pygame.draw.rect(screen, BLACK, (0, 0, road_x_pos-2, window_height))
    cx = road_x_pos // 2
    draw_text(screen, "SCORE", 13, WHITE,   cx, 30)
    draw_text(screen, g["score"], 18, WHITE,  cx, 52)
    draw_text(screen, "COINS", 13, WHITE,   cx, 80)
    draw_text(screen, g["coins"], 18, WHITE, cx, 100)
    draw_text(screen, "DIST", 13, WHITE,   cx, 128)
    draw_text(screen, f"{int(g['distance'])}m", 14, WHITE, cx, 148)
    # right panel
    rx = road_x_pos + road_width + 2
    cx2 = rx + (window_width - rx) // 2
    pygame.draw.rect(screen, BLACK, (rx, 0, window_width-rx, window_height))
    spd_mult = g["base_speed"] / difficulty_speed[settings["difficulty"]]
    draw_text(screen, "SPEED",     13, WHITE,   cx2, 30)
    draw_text(screen, f"x{spd_mult:.1f}", 18, WHITE if g["nitro"] else WHITE, cx2, 52)
    if g["shield"]:
        draw_text(screen, "SHIELD", 13, WHITE, cx2, 88)
        draw_text(screen, "ON", 16, WHITE, cx2, 108)
    if g["active_pu"]:
        rem = max(0, g["pu_end"] - time.time())
        draw_text(screen, g["active_pu"].upper(), 13, WHITE, cx2, 140)
        if rem < 9990:
            draw_text(screen, f"{rem:.1f}s", 16, WHITE, cx2, 160)
    # progress bar
    bx, by, bw, bh = road_x_pos, window_height-14, road_width, 10
    pygame.draw.rect(screen, (60, 60, 60), (bx, by, bw, bh), border_radius=4)
    prog = min(1.0, g["distance"] / race_finish_distance)
    pygame.draw.rect(screen, GREEN, (bx, by, int(bw*prog), bh), border_radius=4)

# game update
def update_game(g):
    now   = time.time()
    speed = g["base_speed"]
    if g["nitro"]:
        if now < g["nitro_end"]:
            speed *= 1.7
        else:
            g["nitro"] = False
    if now < g["slow_until"]:
        speed *= 0.5

    g["stripe_y"] = (g["stripe_y"] + speed) % 100
    g["distance"] += speed * 0.05
    g["score"]    += int(speed * 0.02)

    # player slide
    target = float(road_lanes[g["player_lane"]])
    g["player_x"] += (target - g["player_x"]) * 0.2
    if g["move_cd"] > 0:
        g["move_cd"] -= 1

    if g["distance"] >= race_finish_distance:
        g["score"]    += 2000
        g["finished"]  = True
        return

    # difficulty ramp
    ramp       = 1 + g["distance"] / 1200
    enemy_rate = max(40, int(difficulty_spawn[settings["difficulty"]] / ramp))

    # spawn enemies
    g["enemy_t"] += 1
    if g["enemy_t"] >= enemy_rate:
        g["enemy_t"] = 0
        lane = random.randint(0, road_lane_number-1)
        g["enemies"].append({
            "x":     float(road_lanes[lane]),
            "y":     -30.0,
            "speed": g["base_speed"] * random.uniform(0.8, 1.3),
            "color": random.choice(enemy_colors),
        })

    # spawn obstacles
    g["obs_t"] += 1
    if g["obs_t"] >= 150:
        g["obs_t"] = 0
        lane = random.randint(0, road_lane_number-1)
        g["obstacles"].append({
            "x":    float(road_lanes[lane]),
            "y":    -20.0,
            "kind": random.choice(["oil","pothole","barrier","bump"]),
        })

    # spawn coins
    g["coin_t"] += 1
    if g["coin_t"] >= 55:
        g["coin_t"] = 0
        lane  = random.randint(0, road_lane_number-1)
        val   = random.choices([1, 5, 10], weights=[60, 30, 10])[0]
        g["coin_list"].append({"x": float(road_lanes[lane]), "y": -15.0, "value": val})

    # spawn powerups
    g["pu_t"] += 1
    if g["pu_t"] >= 300:
        g["pu_t"] = 0
        lane = random.randint(0, road_lane_number-1)
        g["powerups"].append({
            "x":    float(road_lanes[lane]),
            "y":    -20.0,
            "kind": random.choice(["nitro","shield","repair"]),
            "born": now,
        })

    # spawn road events
    g["event_t"] += 1
    if g["event_t"] >= 450:
        g["event_t"] = 0
        lane = random.randint(0, road_lane_number-1)
        g["events"].append({
            "x":    float(road_lanes[lane]),
            "y":    -20.0,
            "kind": random.choice(["nitro_strip","moving_barrier"]),
            "dir":  1,
        })

    # move everything
    for e in g["enemies"]:
        e["y"] += e["speed"]
    for o in g["obstacles"]:
        o["y"] += speed
    for c in g["coin_list"]:
        c["y"] += speed
    for p in g["powerups"]:
        p["y"] += speed
    for ev in g["events"]:
        ev["y"] += speed
        if ev["kind"] == "moving_barrier":
            ev["x"] += ev["dir"] * 1.2
            if ev["x"] < road_x_pos+22 or ev["x"] > road_x_pos+road_width-22:
                ev["dir"] *= -1

    # remove off-screen
    g["enemies"]   = [e for e in g["enemies"]   if e["y"] < window_height+60]
    g["obstacles"] = [o for o in g["obstacles"] if o["y"] < window_height+60]
    g["coin_list"] = [c for c in g["coin_list"] if c["y"] < window_height+40]
    g["powerups"]  = [p for p in g["powerups"]  if p["y"] < window_height+40 and now-p["born"] < 8]
    g["events"]    = [ev for ev in g["events"]  if ev["y"] < window_height+40]

    # player rect
    px, py = int(g["player_x"]), int(g["player_y"])
    pr = pygame.Rect(px-18, py-30, 36, 60)

    # collide enemies
    for e in g["enemies"][:]:
        if pr.colliderect(pygame.Rect(int(e["x"])-18, int(e["y"])-28, 36, 56)):
            if g["shield"]:
                g["shield"]    = False
                g["active_pu"] = ""
                g["enemies"].remove(e)
            else:
                g["dead"] = True
            return

    # collide obstacles
    for o in g["obstacles"][:]:
        if pr.colliderect(pygame.Rect(int(o["x"])-24, int(o["y"])-10, 48, 20)):
            if o["kind"] == "barrier":
                if g["active_pu"] == "repair":
                    g["active_pu"] = ""
                    g["obstacles"].remove(o)
                elif g["shield"]:
                    g["shield"]    = False
                    g["active_pu"] = ""
                    g["obstacles"].remove(o)
                else:
                    g["dead"] = True
                    return
            else:
                g["slow_until"] = now + 1.5
                g["obstacles"].remove(o)

    # collect coins
    for c in g["coin_list"][:]:
        if pr.colliderect(pygame.Rect(int(c["x"])-12, int(c["y"])-12, 24, 24)):
            g["coins"] += c["value"]
            g["score"] += c["value"] * 10
            g["coin_list"].remove(c)

    # collect powerups (one at a time)
    for p in g["powerups"][:]:
        if pr.colliderect(pygame.Rect(int(p["x"])-16, int(p["y"])-16, 32, 32)):
            k = p["kind"]
            g["active_pu"] = k
            g["powerups"].remove(p)
            if k == "nitro":
                g["nitro"]     = True
                g["nitro_end"] = now + 4
                g["pu_end"]    = now + 4
            elif k == "shield":
                g["shield"]  = True
                g["pu_end"]  = now + 9999
            elif k == "repair":
                g["pu_end"]  = now + 9999
            break

    # road events
    for ev in g["events"][:]:
        if pr.colliderect(pygame.Rect(int(ev["x"])-22, int(ev["y"])-10, 44, 20)):
            if ev["kind"] == "nitro_strip":
                g["nitro"]     = True
                g["nitro_end"] = now + 3
                g["active_pu"] = "nitro"
                g["pu_end"]    = now + 3
                g["events"].remove(ev)
            elif ev["kind"] == "moving_barrier":
                if g["shield"]:
                    g["shield"]    = False
                    g["active_pu"] = ""
                else:
                    g["dead"] = True
                    return

# buttons sizes
# menu
btn_play = pygame.Rect(window_width//2-90, 270, 180, 48)
btn_lb   = pygame.Rect(window_width//2-90, 335, 180, 48)
btn_set  = pygame.Rect(window_width//2-90, 400, 180, 48)
btn_quit = pygame.Rect(window_width//2-90, 465, 180, 48)
# settings
btn_color_r = pygame.Rect(window_width//2-100, 200, 200, 46)
btn_diff_r  = pygame.Rect(window_width//2-100, 290, 200, 46)
btn_set_bk  = pygame.Rect(window_width//2-100, 420, 200, 46)
# leaderboard
btn_lb_bk   = pygame.Rect(window_width//2-70, window_height-70, 140, 42)
# gameover
btn_retry   = pygame.Rect(window_width//2-110, 460, 100, 44)
btn_gmenu   = pygame.Rect(window_width//2+10,  460, 100, 44)


settings = load_settings()
lb = load_lb()
current_scene = "menu"          # menu | username | settings | leaderboard | game | gameover
username_str = ""
menu_stripe = 0.0

game_data = {}


running = True

while running:
    clock.tick(fps)

    # events

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        

        elif current_scene == "menu":
            if check_button_click(btn_play,  event):
                current_scene = "username"
            if check_button_click(btn_lb,    event):
                current_scene = "leaderboard"
            if check_button_click(btn_set,   event):
                current_scene = "settings"
            if check_button_click(btn_quit,  event):
                running = False

        elif current_scene == "username":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and username_str.strip():
                    game_data = new_game(username_str.strip())
                    current_scene = "game"
                elif event.key == pygame.K_BACKSPACE:
                    username_str = username_str[:-1]
                elif len(username_str) < 14 and event.unicode.isprintable():
                    username_str += event.unicode

        elif current_scene == "settings":
            if check_button_click(btn_color_r, event):
                keys = list(car_colors.keys())
                settings["car_color"] = keys[(keys.index(settings["car_color"])+1) % len(keys)]
                save_settings(settings)
            if check_button_click(btn_diff_r, event):
                settings["difficulty"] = difficulties[(difficulties.index(settings["difficulty"])+1) % 3]
                save_settings(settings)
            if check_button_click(btn_set_bk, event):
                current_scene = "menu"

        elif current_scene == "leaderboard":
            if check_button_click(btn_lb_bk, event):
                current_scene = "menu"

        elif current_scene == "game":
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a) and game_data["move_cd"] == 0:
                    game_data["player_lane"] = max(0, game_data["player_lane"]-1)
                    game_data["move_cd"] = 12
                if event.key in (pygame.K_RIGHT, pygame.K_d) and game_data["move_cd"] == 0:
                    game_data["player_lane"] = min(road_lane_number-1, game_data["player_lane"]+1)
                    game_data["move_cd"] = 12

        elif current_scene == "gameover":
            if check_button_click(btn_retry, event):
                game_data = new_game(game_data["player_name"])
                current_scene = "game"
            if check_button_click(btn_gmenu, event):
                current_scene = "menu"

    # UPDATE 
    if current_scene == "menu":
        menu_stripe = (menu_stripe + 3) % 100

    elif current_scene == "game":
        update_game(game_data)
        if game_data["dead"] or game_data["finished"]:
            lb = push_score(lb, game_data["player_name"], game_data["score"], game_data["distance"], game_data["coins"])
            save_lb(lb)
            current_scene = "gameover"

    # DRAW
    if current_scene == "menu":
        screen.fill((0, 0, 0))
        
        draw_text(screen,"Racer", 68, WHITE, window_width//2, 110)
        draw_btn(btn_play, "PLAY", (60,60,60))
        draw_btn(btn_lb, "LEADERBOARD", (60,60,60))
        draw_btn(btn_set,"SETTINGS", (60,60,60))
        draw_btn(btn_quit, "QUIT", (60,60,60))

    elif current_scene == "username":
        screen.fill((0, 0, 0))
        draw_text(screen, "ENTER YOUR NAME", 30, WHITE, window_width//2, 200)
        box = pygame.Rect(window_width//2-120, 270, 240, 46)
        pygame.draw.rect(screen, GRAY, box)
        draw_text(screen, username_str, 26, WHITE, box.centerx, box.centery)

    elif current_scene == "settings":
        screen.fill((0, 0, 0))
        draw_text(screen, "SETTINGS", 36, WHITE, window_width//2, 80)
        draw_text(screen, "Car Color:", 18, WHITE, window_width//2, 170)
        draw_btn(btn_color_r, settings["car_color"], (60, 60, 60))
        draw_text(screen, "Difficulty:", 18, WHITE, window_width//2, 262)
        draw_btn(btn_diff_r, settings["difficulty"], (60, 60, 60))
        draw_btn(btn_set_bk, "Back", (60, 60, 60))

    elif current_scene == "leaderboard":
        screen.fill((0, 0, 0))
        draw_text(screen, "LEADERBOARD", 34, YELLOW, window_width//2, 50)
        col_x = [30, 80, 210, 320, 420]
        for p, d in enumerate(lb[:10], 1):
            y = 108 + p * 32
            print(d)
            for i, v in enumerate([str(p), d["name"][:8], str(d["score"]), f"{d["dist"]}m", str(d["coins"])]):
                draw_text(screen, v, 16, WHITE, col_x[i], y, center=False)
        draw_btn(btn_lb_bk, "Back", (60, 60, 60))

    elif current_scene == "game":
        draw_road(game_data["stripe_y"])
        for ev in game_data["events"]:
            draw_event(ev)
        for o in game_data["obstacles"]:
            draw_obstacle(o)
        for e in game_data["enemies"]:  
            draw_enemy(e)
        for c in game_data["coin_list"]:
            draw_coin(c)
        for p in game_data["powerups"]:
            draw_powerup(p)
        draw_player(game_data)
        draw_hud(game_data)

    elif current_scene == "gameover":
        overlay = pygame.Surface((window_width, window_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        if game_data["finished"]:
            title = "FINISH!"
        else:
            title = "GAME OVER!"
            
        draw_text(screen, title, 40, WHITE,  window_width//2, 190)
        draw_text(screen, f"Score: {game_data['score']}", 24, WHITE, window_width//2, 278)
        draw_text(screen, f"Distance: {int(game_data['distance'])}m", 24, WHITE, window_width//2, 316)
        draw_text(screen, f"Coins: {game_data['coins']}", 24, WHITE, window_width//2, 354)
        draw_text(screen, f"Player: {game_data['player_name']}", 20, WHITE, window_width//2, 392)
        draw_btn(btn_retry, "RETRY", (60, 60, 60))
        draw_btn(btn_gmenu, "MENU", (60, 60, 60))

    pygame.display.flip()

pygame.quit()