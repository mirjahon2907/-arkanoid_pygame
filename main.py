import pygame
import settings as cfg
from screens.game_screen import run as game_screen
from game.entities import Paddle, Brick, Ball, Bonus
from game.level import load_level


def _bounce_off_rect(ball: Ball, rect: pygame.Rect):
    """ Checks if the Ball collides with the given rect. """

    # Calculate ball's overlaps and find the smallest one
    overlap_left = ball.rect.right - rect.left
    overlap_right = rect.right - ball.rect.left
    overlap_top = ball.rect.bottom - rect.top
    overlap_bottom = rect.bottom - ball.rect.top

    min_overlap = min(
        overlap_bottom,
        overlap_left,
        overlap_right,
        overlap_top)

    # Calculate the Ball's final velocities
    if min_overlap == overlap_top and ball.vy > 0:
        ball.rect.bottom = rect.top
        ball.vy *= -1
    elif min_overlap == overlap_bottom and ball.vy < 0:
        ball.rect.top = rect.bottom
        ball.vy *= -1
    elif min_overlap == overlap_left and ball.vx > 0:
        ball.rect.right = rect.left
        ball.vx *= -1
    elif min_overlap == overlap_right and ball.vx < 0:
        ball.rect.left = rect.right
        ball.vx *= -1


def _handle_ball_vs_bricks(ball: Ball, bricks: list[Brick], bonuses: list[Bonus]) -> int:
    """ Handles Ball vs Bricks collisions. Returns the score gained this frame. """
    scored = 0
    for brick in bricks[:]:
        if not ball.rect.colliderect(brick.rect):
            continue
        _bounce_off_rect(ball, brick.rect)
        if brick.hp == -1:  # Level boundary, indestructible
            continue

        bonus_type = brick.hit()

        if brick.hp <= 0:
            bricks.remove(brick)
            scored += 10
            if bonus_type is not None:
                bonuses.append(Bonus(brick.rect.centerx, brick.rect.centery, bonus_type))
    return scored


def _handle_ball_vs_paddle(ball: Ball, paddle: Paddle) -> None:
    """ Handles Ball bounce over the Paddle. """
    _bounce_off_rect(ball, paddle.rect)
    offset = (ball.rect.centerx - paddle.rect.centerx) / (paddle.rect.width / 2)
    max_vx = cfg.MAX_BALL_SPEED_X
    ball.vx = max(-max_vx, min(max_vx, offset * max_vx))


def _apply_bonus(bonus_type: str, paddle: Paddle, balls: list[Ball], state: dict) -> None:
    """ Applies the caught Bonus's effect. """
    if bonus_type == "extend":
        paddle.extend()

    elif bonus_type == "shrink":
        paddle.shrink()

    elif bonus_type == "multiball":
        # Spawn 1-2 extra balls from an existing ball's position
        if balls:
            src = balls[0]
            for dvx in (-2, 2):
                clone = Ball(src.rect.centerx, src.rect.centery)
                clone.vx = src.vx + dvx
                clone.vy = -abs(src.vy)
                balls.append(clone)

    elif bonus_type == "laser":
        paddle.enable_laser()

    elif bonus_type == "extra_life":
        state["lives"] += 1

    elif bonus_type == "speed_up":
        for ball in balls:
            ball.speed_up()

    elif bonus_type == "speed_down":
        for ball in balls:
            ball.speed_down()


def _reset_after_life_lost(paddle: Paddle) -> list[Ball]:
    """ Resets the Paddle and gives the player a single fresh Ball. """
    paddle.reset_size()
    paddle.laser = False
    paddle.effect_timer = 0
    paddle.laser_timer = 0
    paddle.rect.midbottom = (cfg.WIDTH // 2, cfg.HEIGHT - 20)
    return [Ball(cfg.WIDTH // 2, cfg.HEIGHT // 2)]


def main():
    pygame.init()
    screen = pygame.display.set_mode((cfg.WIDTH, cfg.HEIGHT))
    pygame.display.set_caption("Arkanoid")
    clock = pygame.time.Clock()
    hud_font = pygame.font.SysFont(None, 26)

    running = True
    paddle = Paddle()

    bricks, rows, cols = load_level(1)
    balls: list[Ball] = [Ball(cfg.WIDTH // 2, cfg.HEIGHT // 2)]
    bonuses: list[Bonus] = []
    lasers: list[pygame.Rect] = []

    state = {"score": 0, "lives": cfg.STARTING_LIVES}

    while running:
        # --- Events ---------------------------------------------------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                if paddle.laser:
                    lasers.append(pygame.Rect(paddle.rect.centerx - 2, paddle.rect.top - 12, 4, 12))

        # --- Update -----------------------------------------------------
        keys = pygame.key.get_pressed()
        paddle.move(keys)
        paddle.update_timers()

        # Ball(s) vs bricks / paddle / walls
        for ball in balls[:]:
            state["score"] += _handle_ball_vs_bricks(ball, bricks, bonuses)

            if ball.rect.colliderect(paddle.rect) and ball.vy > 0:
                _handle_ball_vs_paddle(ball, paddle)

            ball.update()

            # Ball fell below the screen -> lose it
            if ball.rect.top > cfg.HEIGHT:
                balls.remove(ball)

        # Player lost every ball this frame
        if not balls:
            state["lives"] -= 1
            if state["lives"] > 0:
                balls = _reset_after_life_lost(paddle)
            else:
                running = False  # Game Over

        # Falling bonuses: move them, let the Paddle catch them
        for bonus in bonuses[:]:
            bonus.update()
            if bonus.rect.colliderect(paddle.rect):
                _apply_bonus(bonus.type, paddle, balls, state)
                bonuses.remove(bonus)
            elif bonus.rect.top > cfg.HEIGHT:
                bonuses.remove(bonus)

        # Laser bolts: move up, destroy the first brick they touch
        for laser in lasers[:]:
            laser.y -= 10
            hit_brick = None
            for brick in bricks:
                if brick.hp > 0 and laser.colliderect(brick.rect):
                    hit_brick = brick
                    break
            if hit_brick is not None:
                hit_brick.hit()
                if hit_brick.hp <= 0:
                    bricks.remove(hit_brick)
                    state["score"] += 10
                lasers.remove(laser)
            elif laser.bottom < 0:
                lasers.remove(laser)

        # --- Draw ---------------------------------------------------------
        screen.fill(cfg.BLACK)

        for brick in bricks:
            brick.draw(screen)
        for bonus in bonuses:
            bonus.draw(screen)
        for laser in lasers:
            pygame.draw.rect(screen, cfg.RED, laser)

        paddle.draw(screen)
        for ball in balls:
            ball.draw(screen)

        hud = hud_font.render(f"Score: {state['score']}   Lives: {state['lives']}", True, cfg.WHITE)
        screen.blit(hud, (10, 10))

        pygame.display.flip()
        clock.tick(cfg.FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
