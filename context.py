from dataclasses import dataclass, field

import pygame


@dataclass(frozen=True, slots=True)
class WindowContext:
    width: int = 640
    height: int = 640
    fps: int = 60
    title: str = "Pygame Window"
    icon: pygame.Surface | None = None
    icon_size: tuple[int, int] = (32, 32)

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Window width and height must be positive.")
        if self.fps <= 0:
            raise ValueError("FPS must be positive.")


@dataclass(slots=True)
class BoardContext:
    dimensions: int = 8
    board_size: int = 640
    font: str = "comicsans"
    # turn the font var into a dict that has sizes and the font names if i use multiple fonts
    board_origin: tuple[int, int] = (0, 0)
    # will be used in a renderer to determine where the whole board goes
    colors: dict[str, tuple[int, int, int, int]] = field(
        default_factory=lambda: {
            "light_square": (238, 238, 210, 255),
            "dark_square": (118, 150, 86, 255),
            "highlight_square": (186, 202, 68, 255),
            "warning_square": (239, 139, 129, 255),
            "pseudo_legal_move_indicator": (202, 203, 179, 180),
        }
    )

    def __post_init__(self) -> None:
        if self.dimensions <= 0:
            raise ValueError("dimensions must be positive")
        if self.board_size <= 0:
            raise ValueError("board_size must be positive")
        self.board_size = (self.board_size // self.dimensions) * self.dimensions

    @property
    def sq_size(self) -> int:
        return self.board_size // self.dimensions

