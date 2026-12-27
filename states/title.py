from states.state import State
from states.game import GameScreen


class TitleScreen(State):
    def __init__(self, game):
        State.__init__(self, game)

    def update(self, delta_time: float, actions: dict[str, bool]) -> None:
        if actions["start"]:
            new_state = GameScreen(self.game)
            new_state.enter_state()
        self.game.reset_keys()

    def render(self, surface) -> None:
        surface.fill((255, 0, 255))
