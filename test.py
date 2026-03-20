import tkinter as tk
import random
import math
import time

class MinecraftBoomerFinal:
    def __init__(self, root):
        self.root = root
        self.root.title("MINECRAFT BOOMER - ANIMATED STEVE")
        self.canvas = tk.Canvas(root, width=600, height=700, bg="#2d5a27", highlightthickness=0)
        self.canvas.pack()
        
        self.in_menu = True
        self.game_mode = None 
        self.keys = {}
        self.level = 1
        self.start_time = time.time()
        
        self.reset_params()
        self.root.bind("<KeyPress>", self.key_down)
        self.root.bind("<KeyRelease>", self.key_up)
        self.game_loop()

    def reset_params(self):
        self.p1 = {'x': 60.0, 'y': 60.0, 'speed': 3.5, 'max_b': 1, 'range': 1, 'dead': False, 'b_count': 0, 'color': '#3ebad2', 'moving': False}
        self.p2 = {'x': 540.0, 'y': 540.0, 'speed': 3.5, 'max_b': 1, 'range': 1, 'dead': False, 'b_count': 0, 'color': '#ff4757', 'moving': False}
        self.bombs = []
        self.explosions = []
        self.enemies = []
        self.items = {}
        self.floating_texts = []
        self.key_pos = None
        self.is_game_over = False

    def reset_map(self):
        self.map_data = []
        for r in range(15):
            row = []
            for c in range(15):
                if r == 0 or r == 14 or c == 0 or c == 14 or (r % 2 == 0 and c % 2 == 0):
                    row.append("W")
                elif (r <= 2 and c <= 2) or (r >= 12 and c >= 12): row.append("E")
                else:
                    prob = 0.75 if self.game_mode == 'solo' else 0.35
                    row.append("B" if random.random() < prob else "E")
            self.map_data.append(row)
        if self.game_mode == 'offline': self.spawn_beetles()

    def spawn_beetles(self):
        self.enemies = []
        if self.level % 10 == 0:
            self.enemies.append({'x': 300, 'y': 300, 'hp': 10 + self.level, 'max_hp': 10 + self.level, 'type': 'boss', 'dx': 2, 'dy': 2, 'size': 28})
        else:
            num = min(2 + self.level // 2, 10)
            for _ in range(num):
                while True:
                    r, c = random.randint(3, 11), random.randint(3, 11)
                    if self.map_data[r][c] == "E":
                        self.enemies.append({'x': c*40+20, 'y': r*40+20, 'hp': 1, 'type': 'bug', 'dx': random.choice([-2, 2]), 'dy': 0, 'size': 12})
                        break

    def key_down(self, e):
        k = e.keysym.lower()
        self.keys[k] = True
        if self.in_menu:
            if k == '1': self.game_mode = 'offline'; self.in_menu = False; self.reset_map()
            if k == '2': self.game_mode = 'solo'; self.in_menu = False; self.reset_map()
        if self.is_game_over and k == 'r': self.in_menu = True; self.level = 1; self.reset_params()

    def key_up(self, e): self.keys[e.keysym.lower()] = False

    def place_bomb(self, p):
        r, c = int(p['y']//40), int(p['x']//40)
        if p['b_count'] < p['max_b'] and not any(b['r']==r and b['c']==c for b in self.bombs):
            self.bombs.append({'r':r, 'c':c, 'timer':100, 'range':p['range'], 'owner':p})
            p['b_count'] += 1

    def explode(self, b):
        if b not in self.bombs: return
        b['owner']['b_count'] -= 1; self.bombs.remove(b)
        r, c, br = b['r'], b['c'], b['range']
        self.explosions.append({'x':c*40+20, 'y':r*40+20, 'life':10})
        delay = int(100 / max(1, br))
        for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
            self.root.after(delay, lambda row=r+dr, col=c+dc, drow=dr, dcol=dc, dist=1: 
                           self.propagate_fire(row, col, drow, dcol, br, dist, delay))

    def propagate_fire(self, r, c, dr, dc, max_r, dist, delay):
        if dist > max_r or r < 0 or r >= 15 or c < 0 or c >= 15 or self.map_data[r][c] == "W": return
        self.explosions.append({'x':c*40+20, 'y':r*40+20, 'life':10})
        for ob in self.bombs[:]:
            if ob['r'] == r and ob['c'] == c: self.explode(ob)
        if self.map_data[r][c] == "B":
            self.map_data[r][c] = "E"
            if random.random() < 0.4:
                self.items[(r, c)] = random.choice(["bomb", "fire", "speed"])
            return
        self.root.after(delay, lambda: self.propagate_fire(r+dr, c+dc, dr, dc, max_r, dist+1, delay))

    def check_collision(self, nx, ny, sz, is_enemy=False):
        for ox, oy in [(-sz,-sz), (sz,-sz), (-sz,sz), (sz,sz)]:
            r, c = int((ny+oy)//40), int((nx+ox)//40)
            if r < 0 or r >= 15 or c < 0 or c >= 15 or self.map_data[r][c] != "E": return False
        for b in self.bombs:
            if math.dist((nx, ny), (b['c']*40+20, b['r']*40+20)) < (sz + 15):
                if is_enemy: return False
                elif math.dist((nx, ny), (b['c']*40+20, b['r']*40+20)) > 25: return False
        return True

    def update(self):
        if self.in_menu or self.is_game_over: return
        p_list = [(self.p1, 'up', 'down', 'left', 'right', 'space')] if self.game_mode == 'offline' else \
                 [(self.p1, 'w', 's', 'a', 'd', 'space'), (self.p2, 'up', 'down', 'left', 'right', 'return')]

        for p, up, down, left, right, space in p_list:
            dx, dy = 0, 0
            if self.keys.get(up): dy = -p['speed']
            elif self.keys.get(down): dy = p['speed']
            elif self.keys.get(left): dx = -p['speed']
            elif self.keys.get(right): dx = p['speed']
            
            p['moving'] = (dx != 0 or dy != 0)
            if p['moving'] and self.check_collision(p['x']+dx, p['y']+dy, 8):
                p['x']+=dx; p['y']+=dy
            if self.keys.get(space): self.place_bomb(p); self.keys[space] = False

            r, c = int(p['y']//40), int(p['x']//40)
            if (r, c) in self.items:
                it = self.items.pop((r, c)); txt = ""
                if it == "bomb" and p['max_b'] < 10: p['max_b'] += 1; txt = "+1 💣"
                elif it == "fire" and p['range'] < 10: p['range'] += 1; txt = "+1 🧪"
                elif it == "speed" and p['speed'] < 7.0: p['speed'] += 0.3; txt = "+1 👟"
                if txt: self.floating_texts.append({'x': p['x'], 'y': p['y'], 't': txt, 'life': 40})

        for b in self.bombs[:]:
            b['timer'] -= 1
            if b['timer'] <= 0: self.explode(b)
        for ex in self.explosions[:]:
            ex['life'] -= 1
            for p in [self.p1, self.p2]:
                if not p['dead'] and math.dist((p['x'], p['y']), (ex['x'], ex['y'])) < 22:
                    p['dead'] = True; self.is_game_over = True
            if ex['life'] <= 0: self.explosions.remove(ex)

        for en in self.enemies[:]:
            nx, ny = en['x'] + en['dx'], en['y'] + en['dy']
            if not self.check_collision(nx, ny, en['size'], True):
                en['dx'] *= -1
                if en['type'] == 'boss': en['dy'] = random.choice([-2, 2])
            else: en['x'], en['y'] = nx, ny
            for ex in self.explosions:
                if math.dist((en['x'], en['y']), (ex['x'], ex['y'])) < en['size']+15:
                    en['hp'] -= 1
                    if en['hp'] <= 0:
                        if len(self.enemies) == 1: self.key_pos = (en['x'], en['y'])
                        self.enemies.remove(en)
                    break
            if not self.p1['dead'] and math.dist((self.p1['x'], self.p1['y']), (en['x'], en['y'])) < en['size']+12:
                self.p1['dead'] = True; self.is_game_over = True

        for ft in self.floating_texts[:]:
            ft['y'] -= 0.8; ft['life'] -= 1
            if ft['life'] <= 0: self.floating_texts.remove(ft)

        if self.key_pos and math.dist((self.p1['x'], self.p1['y']), self.key_pos) < 25:
            self.level += 1; self.reset_params(); self.reset_map()

    def draw_steve(self, p):
        if (p == self.p2 and self.game_mode == 'offline') or p['dead']: return
        t = time.time() * 10
        swing = math.sin(t) * 8 if p['moving'] else 0
        px, py = p['x'], p['y']
        
        self.canvas.create_rectangle(px-10, py+5-swing, px-6, py+12-swing, fill="#576574") # Chân trái
        self.canvas.create_rectangle(px+6, py+5+swing, px+10, py+12+swing, fill="#576574") # Chân phải
        self.canvas.create_rectangle(px-12, py-2+swing, px-8, py+6+swing, fill="#ffdbac")  # Tay trái
        self.canvas.create_rectangle(px+8, py-2-swing, px+12, py+6-swing, fill="#ffdbac")  # Tay phải
        
        self.canvas.create_rectangle(px-8, py-4, px+8, py+6, fill=p['color'])
        self.canvas.create_rectangle(px-7, py-16, px+7, py-4, fill="#ffdbac")
        self.canvas.create_rectangle(px-4, py-12, px-1, py-10, fill="white")
        self.canvas.create_rectangle(px+1, py-12, px+4, py-10, fill="white")

    def draw(self):
        self.canvas.delete("all")
        if self.in_menu:
            self.canvas.create_text(300, 200, text="MINECRAFT BOOMER", fill="white", font=("Impact", 45))
            self.canvas.create_text(300, 320, text="1: OFFLINE | 2: SOLO", fill="yellow", font=("Arial", 16, "bold"))
            return

        for r in range(15):
            for c in range(15):
                x, y = c*40, r*40
                if self.map_data[r][c] == "W": self.canvas.create_rectangle(x, y, x+40, y+40, fill="#1e272e", outline="#34495e")
                elif self.map_data[r][c] == "B": self.canvas.create_rectangle(x+2, y+2, x+38, y+38, fill="#5d4037", outline="#3e2723")
                if (r, c) in self.items:
                    icon = {"bomb":"💣", "fire":"🧪", "speed":"👟"}[self.items[(r, c)]]
                    self.canvas.create_text(x+20, y+20, text=icon, font=("Arial", 18))

        for b in self.bombs:
            bx, by, pulse = b['c']*40+20, b['r']*40+20, math.sin(b['timer']*0.3)*3
            sz, color = 15+pulse, "#2c3e50"
            if b['timer'] < 30: color = "#c0392b" if b['timer'] % 4 < 2 else "#2c3e50"
            self.canvas.create_oval(bx-sz, by-sz, bx+sz, by+sz, fill=color, outline="#000") 
            self.canvas.create_line(bx, by-sz, bx+5, by-sz-7, fill="#d35400", width=2)

        for ex in self.explosions:
            self.canvas.create_rectangle(ex['x']-18, ex['y']-18, ex['x']+18, ex['y']+18, fill="#ff4d4d", outline="#ff9f43")

        self.draw_steve(self.p1)
        self.draw_steve(self.p2)

        for en in self.enemies:
            sz, color = en['size'], "#c0392b" if en['type'] == 'boss' else "#27ae60"
            self.canvas.create_oval(en['x']-sz, en['y']-sz, en['x']+sz, en['y']+sz, fill=color) 
            if en['type'] == 'boss':
                self.canvas.create_rectangle(150, 10, 450, 20, outline="white")
                self.canvas.create_rectangle(150, 10, 150 + (en['hp']/en['max_hp']*300), 20, fill="red")

        self.canvas.create_rectangle(0, 600, 600, 700, fill="#1a1a1a", outline="white")
        ui_text = f"LEVEL: {self.level}   |   💣: {self.p1['max_b']}/10   |   🧪: {self.p1['range']}/10   |   👟: {int(self.p1['speed'])}"
        self.canvas.create_text(300, 650, text=ui_text, fill="white", font=("Arial", 14, "bold"))

        if self.key_pos: self.canvas.create_text(self.key_pos[0], self.key_pos[1], text="🔑", font=("Arial", 25))
        for ft in self.floating_texts: self.canvas.create_text(ft['x'], ft['y'], text=ft['t'], fill="#f1c40f", font=("Arial", 11, "bold"))
        if self.is_game_over: self.canvas.create_text(300, 300, text="GAME OVER\nPRESS 'R'", fill="red", font=("Impact", 45), justify="center")

    def game_loop(self):
        self.update(); self.draw()
        self.root.after(16, self.game_loop)

if __name__ == "__main__":
    root = tk.Tk(); game = MinecraftBoomerFinal(root); root.mainloop()