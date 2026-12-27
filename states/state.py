from pygame import Surface


# abstract class
class State:
    def __init__(self, game: Game) -> None:  # type: ignore
        self.game = game
        self.prev_state = None

    def update(self, delta_time: float, actions: dict[str, bool]) -> None:
        pass

    def render(self, surface: Surface):
        pass

    def enter_state(self) -> None:
        if len(self.game.state_stack) > 1:
            self.prev_state = self.game.state_stack[-1]
        self.game.state_stack.append(self)

    def exit_state(self) -> None:
        self.game.state_stack.pop()
