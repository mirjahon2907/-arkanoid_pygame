import random

import pygame

import settings as cfg

class Paddle:
    """ Our main player, Paddle, moves only horizontally. """

    def __init__(self) -> None:
        self.rect = pygame.Rect(0, 0, cfg.PADDLE_WIDTH, cfg.PADDLE_HEIGHT)
        self.rect.midbottom = (cfg.WIDTH // 2, cfg.HEIGHT - 20)
        self.speed = cfg.PADDLE_SPEED
        self.vx = 0

        # Bonus-related state
        self.extended = False
        self.shrunk = False
        self.laser = False
        self.effect_timer = 0   # frames left for extend/shrink
        self.laser_timer = 0    # frames left for laser

    def move(self, keys: pygame.key.ScancodeWrapper):
        """ Moves the Paddle if the key is pressed. """
        self.vx = 0
        if keys[pygame.K_LEFT]:
            self.vx = -self.speed
        elif keys[pygame.K_RIGHT]:
            self.vx = self.speed

        center = self.rect.centerx
        self.rect.x += self.vx
        self.rect.centerx = center + self.vx  # keep width change centred

        # Restrict the Paddle's movement
        if self.rect.left < cfg.FIELD_LEFT:
            self.rect.left = cfg.FIELD_LEFT
        if self.rect.right > cfg.FIELD_RIGHT:
            self.rect.right = cfg.FIELD_RIGHT

    def update_timers(self) -> None:
        """ Ticks down temporary bonus effects and reverts them when they expire. """
        if self.effect_timer > 0:
            self.effect_timer -= 1
            if self.effect_timer == 0:
                self.reset_size()

        if self.laser_timer > 0:
            self.laser_timer -= 1
            if self.laser_timer == 0:
                self.laser = False

    def extend(self) -> None:
        """ Widens the Paddle for a limited time. """
        center = self.rect.centerx
        self.rect.width = cfg.PADDLE_WIDTH_EXTENDED
        self.rect.centerx = center
        self.extended = True
        self.shrunk = False
        self.effect_timer = cfg.BONUS_DURATION
        self._clamp_to_field()

    def shrink(self) -> None:
        """ Narrows the Paddle for a limited time. """
        center = self.rect.centerx
        self.rect.width = cfg.PADDLE_WIDTH_SHRUNK
        self.rect.centerx = center
        self.shrunk = True
        self.extended = False
        self.effect_timer = cfg.BONUS_DURATION
        self._clamp_to_field()

    def reset_size(self) -> None:
        """ Restores the Paddle to its default width. """
        center = self.rect.centerx
        self.rect.width = cfg.PADDLE_WIDTH
        self.rect.centerx = center
        self.extended = False
        self.shrunk = False
        self._clamp_to_field()

    def enable_laser(self) -> None:
        self.laser = True
        self.laser_timer = cfg.BONUS_DURATION

    def _clamp_to_field(self) -> None:
        if self.rect.left < cfg.FIELD_LEFT:
            self.rect.left = cfg.FIELD_LEFT
        if self.rect.right > cfg.FIELD_RIGHT:
            self.rect.right = cfg.FIELD_RIGHT

    def draw(self, screen: pygame.Surface) -> None:
        """ Renders the Paddle on the screen. """
        color = cfg.PADDLE_COLOR
        if self.laser:
            color = cfg.RED
        pygame.draw.rect(screen, color, self.rect, border_radius=5)


class Brick:
    """
        Class for Game's brick.

        HP = -1: Level Boundary
        HP = 0: Indestructable
        HP = 1, 2: One / Two hit
    """
    
    def __init__(self, col: int, row: int, hp: int) -> None:
        self.hp = hp
        self.color = cfg.BRICK_COLORS[hp]
        self.rect = pygame.Rect(
            cfg.FIELD_LEFT + col * cfg.BRICK_WIDTH,
            cfg.TOP_OFFSET + row * cfg.BRICK_HEIGHT,
            cfg.BRICK_WIDTH,
            cfg.BRICK_HEIGHT,
        )

    def draw(self, screen: pygame.Surface) -> None:
        """ Renders a Brick in a certain row and col. """
        pygame.draw.rect(screen, self.color, self.rect)
        pygame.draw.rect(screen, cfg.DARK_GRAY, self.rect, 2)
    
    def hit(self) -> str | None:
        """ Handles the Brick Hit. Returns a bonus type name if the brick
        got destroyed and got lucky with the bonus roll, otherwise None. """
        if self.hp > 0:
            self.hp -= 1
            if self.hp > 0:
                self.color = cfg.BRICK_COLORS[self.hp]
                return None

            # Brick just got destroyed (hp reached 0) -> maybe drop a bonus
            if random.random() < cfg.BONUS_PROBABILITY:
                return random.choice(cfg.BONUS_TYPES)
        return None

class Ball:
    """ Ball Actor class. """

    def __init__(self, x: int, y: int) -> None:
        self.radius = cfg.BALL_RADIUS
        self.rect = pygame.Rect(
            x - self.radius,
            y - self.radius,
            2 * self.radius,
            2 * self.radius,
        )
        self.vx = cfg.BALL_SPEED_X
        self.vy = cfg.BALL_SPEED_Y

    def update(self) -> None:
        """ Updates the Ball's position for the each frame. """
        self.rect.x += self.vx
        self.rect.y += self.vy

    def draw(self, screen: pygame.surface) -> None:
        """ Renders the Ball. """
        colour = cfg.BALL_COLOR
        pygame.draw.circle(screen, colour, self.rect.center, self.radius)

    def speed_up(self, factor: float = cfg.BALL_SPEED_FACTOR) -> None:
        """ Speeds the Ball up, without letting it get out of control. """
        self.vx = self._clamp_speed(self.vx * factor)
        self.vy = self._clamp_speed(self.vy * factor)

    def speed_down(self, factor: float = cfg.BALL_SPEED_FACTOR) -> None:
        """ Slows the Ball down, without letting it stall completely. """
        self.vx = self._clamp_speed(self.vx / factor)
        self.vy = self._clamp_speed(self.vy / factor)

    @staticmethod
    def _clamp_speed(value: float) -> float:
        sign = 1 if value >= 0 else -1
        magnitude = max(cfg.MIN_BALL_SPEED, min(cfg.MAX_BALL_SPEED, abs(value)))
        return sign * magnitude


class Bonus:
    """ A falling bonus dropped by a destroyed Brick. Catch it with the Paddle! """

    _font: pygame.font.Font | None = None  # lazily created after pygame.init()

    def __init__(self, x: int, y: int, bonus_type: str) -> None:
        self.type = bonus_type
        style = cfg.BONUS_STYLE[bonus_type]
        self.color = style["color"]
        self.letter = style["letter"]
        size = cfg.BONUS_SIZE
        self.rect = pygame.Rect(0, 0, size, size)
        self.rect.center = (x, y)
        self.vy = cfg.BONUS_FALL_SPEED

    def update(self) -> None:
        """ Makes the Bonus fall down towards the Paddle. """
        self.rect.y += self.vy

    def draw(self, screen: pygame.Surface) -> None:
        """ Renders the Bonus as a colored square with its letter on top. """
        if Bonus._font is None:
            Bonus._font = pygame.font.SysFont(None, 22)

        pygame.draw.rect(screen, self.color, self.rect, border_radius=4)
        text = Bonus._font.render(self.letter, True, cfg.BLACK)
        screen.blit(text, text.get_rect(center=self.rect.center))