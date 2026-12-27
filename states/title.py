import pygame
from states.state import State
from states.game import GameScreen
from ui import Button


class TitleScreen(State):
    def __init__(self, game):
        super().__init__(game)

        screen_w, screen_h = self.game.win_ctx.width, self.game.win_ctx.height
        self.title_font = pygame.font.Font(None, 64)
        button_font = pygame.font.Font(None, 32)

        button_w, button_h = 220, 54
        center_x: int = (screen_w - button_w) // 2
        start_y: int = screen_h // 2 - 20
        gap: int = 72

        self.start_button = Button(
            pos=(center_x, start_y),
            size=(button_w, button_h),
            color=(45, 110, 210, 255),
            enabled=True,
            txt="Start Game",
            font=button_font,
        )
        self.options_button = Button(
            pos=(center_x, start_y + gap),
            size=(button_w, button_h),
            color=(70, 75, 95, 255),
            enabled=False,
            txt="Options",
            font=button_font,
        )
        self.quit_button = Button(
            pos=(center_x, start_y + gap * 2),
            size=(button_w, button_h),
            color=(175, 55, 65, 255),
            enabled=True,
            txt="Quit",
            font=button_font,
        )

        self.buttons = [
            self.start_button,
            self.options_button,
            self.quit_button,
        ]

    def _start_game(self) -> None:
        new_state = GameScreen(self.game)
        self.game.reset_keys()
        new_state.enter_state()

    def update(self, delta_time: float, actions: dict[str, bool]) -> None:
        if actions["start"]:
            self._start_game()
            return

        if actions["m1"]:
            mouse_pos = pygame.mouse.get_pos()
            if self.start_button.enabled and self.start_button.is_hovering(mouse_pos):
                self._start_game()
            elif self.quit_button.enabled and self.quit_button.is_hovering(mouse_pos):
                self.game.running = False
                self.game.playing = False

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((22, 24, 38))

        title_surf = self.title_font.render("MY GAME", True, (245, 247, 255))
        title_rect = title_surf.get_rect(
            center=(surface.get_width() // 2, surface.get_height() // 4)
        )
        surface.blit(title_surf, title_rect)

        for button in self.buttons:
            button.draw(surface)
