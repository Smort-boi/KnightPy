import time
import pygame

from context import BoardContext, WindowContext
from states.state import State
from states.title import TitleScreen
from states.game import GameScreen


class Game:
    def __init__(self, win_ctx: WindowContext, board_ctx: BoardContext) -> None:
        pygame.init()
        self.win_ctx = win_ctx
        self.board_ctx = board_ctx

        self.running: bool = True
        self.playing: bool = True
        self.board_canvas: pygame.Surface = pygame.Surface(
            (board_ctx.board_size, board_ctx.board_size)
        )
        self.screen: pygame.Surface = pygame.display.set_mode(
            (self.win_ctx.width, self.win_ctx.height), pygame.RESIZABLE
        )
        self.clock: pygame.time.Clock = pygame.time.Clock()

        self.actions: dict[str, bool] = {
            "start": False,
            "exit": False,
            "undo": False,
            "m1": False,
        }
        self.mouse_pos: tuple[int, int] = (0, 0)
        self.left_click_pos: tuple[int, int] | None = None

        self.prev_time: float = time.perf_counter()
        self.dt: float = 0.0
        self.state_stack: list[State] = []
        self.load_states()

    def _get_mouse_pos(self) -> None:
        self.mouse_pos = pygame.mouse.get_pos()

    def get_events(self) -> None:
        self.left_click_pos = None
        self.actions["m1"] = False
        self.actions["start"] = False
        self.actions["undo"] = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.playing = False
                self.running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.actions["m1"] = True
                    self.left_click_pos = event.pos

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                    self.playing = False
                elif event.key == pygame.K_RETURN:
                    self.actions["start"] = True
                elif event.key == pygame.K_u:
                    self.actions["undo"] = True
            elif event.type == pygame.RESIZABLE:
                pass

    def game_loop(self, fps: int = 60) -> None:
        self.prev_time = time.perf_counter()
        while self.playing and self.state_stack:
            self.get_dt()
            self._get_mouse_pos()
            self.get_events()
            self.update()
            self.render()
            self.clock.tick(fps)

    def update(self) -> None:
        if not self.state_stack:
            return
        self.state_stack[-1].update(self.dt, self.actions)

    def render(self) -> None:
        """Blits the game canvas scaled to the window size."""
        if not self.state_stack:
            return
        self.state_stack[-1].render(self.board_canvas)
        scaled = pygame.transform.smoothscale(
            self.board_canvas, (self.win_ctx.width, self.win_ctx.height)
        )
        self.screen.blit(scaled, (0, 0))
        pygame.display.flip()

    def get_dt(self, max_dt: float = 0.05) -> None:
        now = time.perf_counter()
        raw_dt = max(0.0, now - self.prev_time)
        self.dt = min(raw_dt, max_dt)
        self.prev_time = now

    def load_states(self) -> None:
        self.title_screen: State = TitleScreen(self)
        self.game_screen: State = GameScreen(self)
        self.state_stack.append(self.title_screen)

    def reset_keys(self) -> None:
        for key in self.actions:
            self.actions[key] = False


def main() -> None:
    g = Game(WindowContext(), BoardContext())
    while g.running:
        g.playing = True
        g.game_loop()
    pygame.quit()


if __name__ == "__main__":
    main()
