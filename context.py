 
from dataclasses import dataclass, field

import pygame

@dataclass(frozen=True,slots=True)
class WindowContext:
    width: int = 640
    height: int = 640
    fps: int = 60
    icon: pygame.Surface | None = None
    title: str = "Pygame Window"

    def create_screen(self)-> pygame.Surface:
        return pygame.display.set_mode((self.width, self.height))

    def create_clock(self)->pygame.Clock:
        return pygame.time.Clock()

    def set_icon(self,icon: pygame.Surface)->None:
        if self.icon is None:
            return
        scaled: pygame.Surface = pygame.transform.scale(icon,(32,32))
        pygame.display.set_icon(scaled)

    def set_title(self, title: str)-> None:
        pygame.display.set_caption(title)


@dataclass(frozen=True,slots=True)
class BoardContext:
    dimensions: int = 8
    board_size: int = 640
    font: str = "comicsans"
    # turn the font var into a dict that has sizes and the font names if i use multiple fonts
    colors: dict[str, tuple[int, int, int, int]] = field(
            default_factory=lambda: {
        "light_square": (238, 238, 210, 255),
        "dark_square": (118, 150, 86, 255),
        "highlight_square": (186, 202, 68, 255),
        "warning_square": (239, 139, 129, 255),
        "pseudo_legal_move_indicator": (202, 203, 179, 180)
        }
    )
    def __post_init__(self) -> None:
        if self.dimensions <= 0:
            raise ValueError("dimensions must be positive")
        if self.board_size <= 0:
            raise ValueError("board_size must be positive")

    @property
    def sq_size(self)-> int:
        return self.board_size // self.dimensions