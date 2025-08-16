# stack_builder_sidepanel.py
# Game xếp khối + Hand Tracking, webcam hiển thị ở panel RIÊNG bên phải (không đè UI)

import random
import pygame

# ---- Hand tracking (tùy chọn) ----
USE_HAND = True
HAS_HAND = False
cap = None
detector = None
try:
    if USE_HAND:
        import cv2
        from cvzone.HandTrackingModule import HandDetector
        cap = cv2.VideoCapture(0)
        detector = HandDetector(detectionCon=0.7, maxHands=1)
        HAS_HAND = cap is not None and cap.isOpened()
except Exception:
    HAS_HAND = False
    cap = None
    detector = None

# ---- Layout: game (trái) + webcam panel (phải) ----
GAME_W, HEIGHT = 480, 800
CAM_W = 420                 # TĂNG/GIẢM chiều rộng panel webcam ở đây
PANEL_PAD = 10
SIDE_W = CAM_W + PANEL_PAD * 2
SCREEN_W = GAME_W + SIDE_W
FPS = 60

# ---- Gameplay const ----
GRAVITY = 0.7
BLOCK_H = 26
MARGIN_TOP = 70

pygame.init()
pygame.display.set_caption("Stack Builder - Side Panel Webcam")
screen = pygame.display.set_mode((SCREEN_W, HEIGHT))
game_surface = pygame.Surface((GAME_W, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 28)

class Block:
    def __init__(self, x, y, w, h, color=(220, 68, 65)):
        self.x, self.y, self.w, self.h = float(x), float(y), float(w), float(h)
        self.vy = 0.0
        self.color = color
        self.dropping = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), int(self.w), int(self.h))

    def update(self):
        if self.dropping:
            self.vy += GRAVITY
            self.y += self.vy

    def draw(self, target, cam_y=0):
        r = self.rect.copy()
        r.y += int(cam_y)
        pygame.draw.rect(target, self.color, r, border_radius=6)
        # vẽ 2 cửa sổ cho vui mắt
        w = max(6, int(self.w * 0.12))
        h = max(8, int(self.h * 0.65))
        gap = max(8, int(self.w * 0.15))
        cx = r.x + r.w//2
        y0 = r.y + r.h//2 - h//2
        pygame.draw.rect(target, (245, 245, 255), pygame.Rect(cx-gap-w, y0, w, h), border_radius=3)
        pygame.draw.rect(target, (245, 245, 255), pygame.Rect(cx+gap, y0, w, h), border_radius=3)

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.cam_y = 0
        self.score = 0
        self.game_over = False
        base_w = 220
        base_x = (GAME_W - base_w)//2
        base_y = HEIGHT - 60
        self.stack = [Block(base_x, base_y, base_w, BLOCK_H, color=(230, 74, 83))]
        self.current = self._spawn_block()
        self.drop_cooldown = 0

    def _spawn_block(self):
        w = self.stack[-1].w
        x = (GAME_W - w)//2
        y = MARGIN_TOP - self.cam_y
        return Block(x, y, w, BLOCK_H, color=(226, 68, 76))

    def handle_input(self, keys, hand_info):
        speed = 6
        # keyboard
        if keys[pygame.K_LEFT]:
            self.current.x -= speed
        if keys[pygame.K_RIGHT]:
            self.current.x += speed
        if keys[pygame.K_SPACE] and not self.current.dropping and self.drop_cooldown == 0:
            self.current.dropping = True
            self.current.vy = 0

        # hand tracking
        if hand_info and not self.current.dropping:
            cx_norm, finger_sum, is_fist = hand_info
            self.current.x = max(0, min(GAME_W - self.current.w, cx_norm * (GAME_W - self.current.w)))
            if is_fist and self.drop_cooldown == 0:
                self.current.dropping = True
                self.current.vy = 0

        self.current.x = max(0, min(GAME_W - self.current.w, self.current.x))

    def update(self):
        if self.drop_cooldown > 0:
            self.drop_cooldown -= 1

        if not self.game_over:
            self.current.update()
            if self.current.dropping:
                target_y = self.stack[-1].y - self.current.h
                if self.current.y >= target_y:
                    self.current.y = target_y
                    self._resolve_landing()

        # camera Y để kéo nền khi tháp cao
        top_y = self.stack[-1].y
        target_cam_y = 0
        if top_y < 180:
            target_cam_y = 180 - top_y
        self.cam_y += (target_cam_y - self.cam_y) * 0.1

    def _resolve_landing(self):
        prev = self.stack[-1]
        x1 = max(self.current.x, prev.x)
        x2 = min(self.current.x + self.current.w, prev.x + prev.w)
        overlap = x2 - x1
        if overlap <= 6:
            self.game_over = True
            self.drop_cooldown = FPS//2
            return
        self.current.x = x1
        self.current.w = overlap
        self.current.dropping = False
        self.current.vy = 0
        self.stack.append(self.current)
        self.score += int(10 + overlap * 0.05)
        self.current = self._spawn_block()
        self.drop_cooldown = 10

    def draw(self, surf):
        # vẽ tất cả lên surface game (không dính panel)
        surf.fill((130, 205, 255))
        pygame.draw.circle(surf, (245, 255, 255), (100, int(120 + self.cam_y)), 28)
        pygame.draw.circle(surf, (245, 255, 255), (125, int(120 + self.cam_y)), 22)
        pygame.draw.circle(surf, (245, 255, 255), (370, int(150 + self.cam_y)), 24)
        gy = HEIGHT + int(self.cam_y)
        pygame.draw.rect(surf, (30, 150, 70), pygame.Rect(0, gy-36, GAME_W, 36))

        cx = int(self.current.x + self.current.w/2)
        rope_y_top = int(0 + self.cam_y)
        pygame.draw.line(surf, (80, 80, 80), (cx, rope_y_top), (cx, int(self.current.y + self.cam_y)), width=3)
        pygame.draw.polygon(surf, (255, 240, 90), [(cx-30, rope_y_top+30), (cx+30, rope_y_top+30), (cx, rope_y_top+6)])
        pygame.draw.rect(surf, (50, 50, 50), pygame.Rect(cx-32, rope_y_top+30, 64, 20))

        for b in self.stack:
            b.draw(surf, self.cam_y)
        self.current.draw(surf, self.cam_y)

        score_txt = font.render(f"Score: {self.score}", True, (0,0,0))
        surf.blit(score_txt, (12, 10))
        tip = "SPACE thả | ← → di chuyển"
        if HAS_HAND:
            tip = "Nắm tay để THẢ | Di chuyển theo tay"
        surf.blit(pygame.font.SysFont("arial", 18).render(tip, True, (0,0,0)), (12, 42))

        if self.game_over:
            over = font.render("Game Over - Nhấn R để chơi lại", True, (20,20,20))
            surf.blit(over, (GAME_W//2 - over.get_width()//2, HEIGHT//2 - 20))

def get_hand_info_and_frame():
    """
    Trả về: (hand_info, frame_surface, (w, h))
    - hand_info: (cx_norm, finger_sum, is_fist) hoặc None
    - frame_surface: pygame.Surface đã resize theo panel
    """
    if not HAS_HAND:
        return None, None, (0, 0)

    ok, img = cap.read()
    if not ok:
        return None, None, (0, 0)

    img = cv2.flip(img, 1)  # lật gương
    hands, img = detector.findHands(img, draw=True, flipType=False)

    hand_info = None
    if hands:
        hand = hands[0]
        cx, cy = hand["center"]
        fingers = detector.fingersUp(hand)
        fsum = sum(fingers)
        is_fist = (fsum == 0)
        cx_norm = cx / img.shape[1]
        hand_info = (cx_norm, fsum, is_fist)

    # scale giữ tỉ lệ để fit panel
    h0, w0 = img.shape[:2]
    target_w = CAM_W
    target_h = HEIGHT - PANEL_PAD * 2
    scale = min(target_w / w0, target_h / h0)
    new_w, new_h = int(w0 * scale), int(h0 * scale)

    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (new_w, new_h))
    surface = pygame.image.frombuffer(img.tobytes(), (new_w, new_h), "RGB")
    return hand_info, surface, (new_w, new_h)

def draw_panel(surface_cam, cam_size):
    # nền panel
    x0 = GAME_W
    pygame.draw.rect(screen, (18, 18, 22), pygame.Rect(x0, 0, SIDE_W, HEIGHT))
    # khung
    pygame.draw.rect(screen, (70, 70, 80), pygame.Rect(x0, 0, SIDE_W, HEIGHT), width=2)

    title = pygame.font.SysFont("arial", 20, bold=True).render("Live Cam", True, (240, 240, 240))
    screen.blit(title, (x0 + PANEL_PAD, PANEL_PAD))

    # hộp hiển thị cam (center trong panel)
    box_x = x0 + PANEL_PAD
    box_y = PANEL_PAD * 2 + 18
    box_w = CAM_W
    box_h = HEIGHT - (box_y + PANEL_PAD)
    pygame.draw.rect(screen, (0, 0, 0), pygame.Rect(box_x, box_y, box_w, box_h), border_radius=8)

    if surface_cam:
        nw, nh = cam_size
        bx = box_x + (box_w - nw)//2
        by = box_y + (box_h - nh)//2
        screen.blit(surface_cam, (bx, by))
    else:
        msg = pygame.font.SysFont("arial", 16).render(
            "Webcam OFF hoặc không khả dụng", True, (220, 220, 220)
        )
        screen.blit(msg, (box_x + 12, box_y + 12))

def main():
    game = Game()
    running = True
    show_cam = True  # vẫn chừa panel, nhưng có thể tắt feed bằng phím C

    while running:
        _ = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()
        if keys[pygame.K_r] and game.game_over:
            game.reset()
        if keys[pygame.K_c]:
            show_cam = not show_cam  # toggle feed; panel vẫn tồn tại để không phải resize màn hình

        hand_info = None
        cam_surface = None
        cam_size = (0, 0)
        if HAS_HAND and show_cam:
            hand_info, cam_surface, cam_size = get_hand_info_and_frame()

        game.handle_input(keys, hand_info)
        game.update()
        game.draw(game_surface)

        # ---- Compose UI: game (left) + panel (right) ----
        screen.blit(game_surface, (0, 0))
        draw_panel(cam_surface if show_cam else None, cam_size)

        # đường phân cách giữa game & panel
        pygame.draw.line(screen, (90, 90, 95), (GAME_W, 0), (GAME_W, HEIGHT), width=2)

        # hint
        hint = pygame.font.SysFont("arial", 16).render("Phím C: bật/tắt feed webcam", True, (200, 200, 200))
        screen.blit(hint, (GAME_W + PANEL_PAD, HEIGHT - 26))

        pygame.display.flip()

    if HAS_HAND:
        cap.release()
    pygame.quit()

if __name__ == "__main__":
    try:
        import cv2  # đảm bảo có cv2 nếu hand tracking bật
    except Exception:
        pass
    main()
