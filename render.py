import sys
from dataclasses import dataclass, field
from pathlib import Path

import pygame

from board import Game, Piece


# Constants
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
    colors: dict[str, tuple[int, int, int] | tuple[int, int, int, int]] = field(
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
    @property
    def sq_size(self)-> int:
        return self.board_size // self.dimensions



class Button:
    font: pygame.Font | None = None 
    def __init__(
        self,
        pos: tuple[int, int],
        size: tuple[int, int],
        color: tuple[int,...],
        enabled: bool = True,
        txt: str | None = None,
    ) -> None:

        self.color = color
        self.text = txt
        self.pos  = pos
        self.size = size
        self.enabled = enabled
    def draw(self,window: pygame.Surface):

        button_rect =  pygame.Rect(
            self.pos[0], self.pos[1],
            self.size[0], self.size[1]
        )
        pygame.draw.rect(window, self.color, button_rect, 0, 5)

        if not self.text or Button.font is None:
            return

        button_text: pygame.Surface = Button.font.render(self.text, True, (255, 255, 255))

        # centers the text before blitting
        centered_rect: pygame.Rect = button_text.get_rect(center=button_rect.center)
        window.blit(source=button_text, dest=(centered_rect[0], centered_rect[1]))

    def is_hovering(self, pos: tuple[int, int], rect: pygame.Rect | None = None) -> bool:
        """Check whether `pos` lies within `rect` (or the padded button rect), e.g., to confirm a button click."""
        if rect is not None:
            return rect.collidepoint(pos)

        button_rect: pygame.Rect = pygame.Rect(
            self.pos[0], self.pos[1],
            self.size[0], self.size[1]
        )

        return button_rect.collidepoint(pos)

class RenderChessAssets:
    def __init__(self, board_context: BoardContext) -> None:
        self.ctx: BoardContext = board_context

    def bg_squares(self, colors: dict[str, tuple]) -> pygame.Surface:
        """Returns a self.board sized surface of the background squares"""
        board_size: int = self.ctx.board_size
        dimensions: int = self.ctx.dimensions
        sq_size: int = self.ctx.sq_size

        board_surface: pygame.Surface = pygame.Surface((board_size, board_size))

        for i in range(dimensions * dimensions):
            row, col = divmod(i, dimensions)
            color: tuple[int, int, int] = (
                colors["light_square"]
                if (row + col) % 2 == 0
                else colors["dark_square"]
            )
            rect: tuple[int, int, int, int] = ( col * sq_size, row * sq_size, sq_size, sq_size,)
            pygame.draw.rect(board_surface, color, rect)
        return board_surface

    def hint_dot(self, scale: float) -> pygame.Surface:
        sq_size = self.ctx.sq_size
        color = self.ctx.colors["pseudo_legal_move_indicator"]

        indicator_surface: pygame.Surface = pygame.Surface(
            (sq_size, sq_size)
        ).convert_alpha()
        indicator_surface.fill((0, 0, 0, 0))
        pygame.draw.circle(
            indicator_surface,
            color=color,
            radius=((sq_size // 2) * scale),
            center=(sq_size // 2, sq_size // 2),
        )
        return indicator_surface

    def warning_square(self) -> pygame.Surface:
        color = self.ctx.colors["warning_square"]
        colored_square: pygame.Surface = pygame.Surface((self.ctx.sq_size, self.ctx.sq_size))
        pygame.draw.rect(colored_square, color, (0, 0, self.ctx.sq_size, self.ctx.sq_size))
        return colored_square

    def highlight_square(self) -> pygame.Surface:
        color = self.ctx.colors["highlight_square"]
        colored_square: pygame.Surface = pygame.Surface((self.ctx.sq_size, self.ctx.sq_size))
        pygame.draw.rect(colored_square, color, (0, 0, self.ctx.sq_size, self.ctx.sq_size))
        return colored_square

    def render_pieces(self, board_array: list[int], piece_surfaces:dict[int, pygame.Surface]) -> pygame.Surface:
        """Returns a `self.board` sized surface"""
        dimensions = self.ctx.dimensions
        sq_size = self.ctx.sq_size
        board_surface: pygame.Surface = pygame.Surface(
            (dimensions * sq_size, dimensions * sq_size)
        ).convert_alpha()
        board_surface.fill((0, 0, 0, 0))

        for index, piece in enumerate(board_array):
            if piece == 0:
                continue

            row: int = (dimensions - 1) - (index // dimensions)  # flips the row in one step
            col: int = index % dimensions

            rect: tuple[int, int] = (col * sq_size, row * sq_size)

            board_surface.blit(piece_surfaces[piece], rect)

        return board_surface


def get_absolute_path() -> Path:
    """Return the base directory, whether running as a script or a frozen PyInstaller bundle. \n -Naman"""
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore
    elif hasattr(sys, "frozen"):
        return Path(sys.executable).resolve().parent
    else:
        return Path(__file__).resolve().parent

class PieceSurfaceCache:
    def __init__(self, raw_surfaces:dict[int,pygame.Surface]) -> None:
        self.raw_surfaces: dict[int, pygame.Surface] = raw_surfaces
        self._cached_size: int | None = None
        self._scaled_surfaces: dict[int,pygame.Surface] = {}

    def get_surfaces(self, sq_size: int) -> dict[int, pygame.Surface]:
        if sq_size <= 0:
            raise ValueError("Square size must be a positive integer")

        if sq_size == self._cached_size: # returns the cached pieces
            return self._scaled_surfaces

        self._scaled_surfaces = {
            piece_id: pygame.transform.smoothscale(surface,(sq_size,sq_size))
            for piece_id,surface in self.raw_surfaces.items()
        }
        self._cached_size = sq_size # updates the cached size 
        return self._scaled_surfaces

# initializes pygame contains side effects
def game_init(window_ctx: WindowContext) -> None:
    pygame.init() # initializes pygame before anything to prevent bugs 
    def load_icon_surface(icon_directory: str | None, icon_file_name: str) -> pygame.Surface | None:
        """Load, resize, and return a Pygame icon surface from the given path."""

        base_path: Path = get_absolute_path()
        icon_path: Path = (
            base_path / icon_directory / icon_file_name
            if icon_directory
            else base_path / icon_file_name
        )
        try:
            image: pygame.Surface = pygame.image.load(icon_path)
            return pygame.transform.smoothscale(image, (32, 32))
        except (FileNotFoundError, pygame.error):
            return

    Button.font = pygame.font.SysFont("comicsans", 26)

    icon: pygame.Surface | None = load_icon_surface(icon_directory="assets", icon_file_name="white-queen.png")
    if icon is not None:
        pygame.display.set_icon(icon)


class AssetLoader:
    PIECE_FILE_TO_ID: dict[str, int] = {
        "black-bishop.png": Piece.black | Piece.bishop,
        "black-king.png": Piece.black | Piece.king,
        "black-knight.png": Piece.black | Piece.knight,
        "black-pawn.png": Piece.black | Piece.pawn,
        "black-queen.png": Piece.black | Piece.queen,
        "black-rook.png": Piece.black | Piece.rook,
        "white-bishop.png": Piece.white | Piece.bishop,
        "white-king.png": Piece.white | Piece.king,
        "white-knight.png": Piece.white | Piece.knight,
        "white-pawn.png": Piece.white | Piece.pawn,
        "white-queen.png": Piece.white | Piece.queen,
        "white-rook.png": Piece.white | Piece.rook,
    }

    def __init__(self, base_path: Path, asset_directory: str = "assets") -> None:
        self.asset_dir: Path = base_path / asset_directory

    def _require_files(self, file_names: list[str] | tuple[str, ...]) -> None:
        if not self.asset_dir.is_dir():
            raise FileNotFoundError(f"Asset directory not found: '{self.asset_dir}'")

        missing: list[str] = [
            name for name in file_names if not (self.asset_dir / name).is_file()
        ]
        if missing:
            missing_list = ", ".join(missing)
            raise FileNotFoundError(
                f"Missing required asset(s) in '{self.asset_dir}': {missing_list}"
            )

    def load_image(self, file_name: str, size: int | None = None) -> pygame.Surface:
        """Specify a single image file path (for example, a window icon)."""
        file_path: Path = self.asset_dir / file_name
        if not file_path.is_file():
            raise FileNotFoundError(
                f"Missing required asset: '{file_name}' in directory '{self.asset_dir}'"
            )

        surface: pygame.Surface = pygame.image.load(str(file_path)).convert_alpha()
        if size is not None:
            if size <= 0:
                raise ValueError("Size must be a positive integer")
            surface = pygame.transform.smoothscale(surface, (size, size))
        return surface

    def load_raw_pieces(self) -> dict[int, pygame.Surface]:
        """Load unscaled piece surfaces for caching or theme switching."""
        return {
            piece_id: self.load_image(file_name)
            for file_name, piece_id in self.PIECE_FILE_TO_ID.items()
        }
    def load_pieces(self, size: int) -> dict[int, pygame.Surface]:
        """Load piece surfaces pre-scaled to a square `size`."""
        if size <= 0:
            raise ValueError("Size must be a positive integer")
        return {
            piece_id: self.load_image(file_name, size=size)
            for file_name, piece_id in self.PIECE_FILE_TO_ID.items()
        }


# the goal is to send the data generated/collected to be sent to
# other functions for processing
def game_loop(main_surface: pygame.Surface, clock: pygame.Clock, game: Game) -> None:
    # pre-rendered-assets-------------------------------------------
    assetloader = AssetLoader(get_absolute_path())
    game_ctx = BoardContext()
    board_assets = RenderChessAssets(game_ctx)
    raw_piece_surfaces = assetloader.load_raw_pieces()
    piece_surface_cache = PieceSurfaceCache(raw_piece_surfaces)
    scaled_piece_surfaces = piece_surface_cache.get_surfaces(game_ctx.sq_size)

    board_surface: pygame.Surface = board_assets.bg_squares(game_ctx.colors)
    highlight_surface: pygame.Surface = board_assets.highlight_square()
    warning_surface: pygame.Surface = board_assets.warning_square()
    hint_square_surface: pygame.Surface = board_assets.hint_dot(scale=0.3)

    piece_surface: pygame.Surface = board_assets.render_pieces(board_array=game.board.squares, piece_surfaces=scaled_piece_surfaces)
    sq_size = game_ctx.sq_size
    dimensions = game_ctx.dimensions
    # game-loop-begins----------------------------------------------
    running: bool = True
    while running:
        mouse_pos_x, mouse_pos_y = pygame.mouse.get_pos()
        # event loop
        for event in pygame.event.get():
            if event.type == pygame.QUIT: 
                running = False

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    game.click((mouse_pos_x, mouse_pos_y), sq_size=sq_size)
                    piece_surface = board_assets.render_pieces(
                        board_array=game.board.squares,
                        piece_surfaces=scaled_piece_surfaces,
                    )

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_u:
                    game.undo()
                    piece_surface = board_assets.render_pieces(
                        board_array=game.board.squares,
                        piece_surfaces=scaled_piece_surfaces,
                    )

        # -other-values-used-during-the-rendering------------------
        current_x: int = mouse_pos_x // sq_size
        current_y: int = mouse_pos_y // sq_size
        selected: int | None = game.selected
        # -start-rendering-the-frame-------------------------------

        # background
        main_surface.blit(board_surface, (0, 0))
        main_surface.blit(
            highlight_surface, (current_x * sq_size, current_y * sq_size)
        )  # follows mouse position

        # warning
        if (checked_square := game.checked_square()) is not None:
            checked_row, checked_col = divmod(checked_square, 8)
            main_surface.blit(
                warning_surface, (checked_col * sq_size, (7 - (checked_row)) * sq_size)
            )

        # highlights
        if selected is not None:
            selected_row, selected_col = divmod(selected, dimensions)
            main_surface.blit(
                highlight_surface,
                (selected_col * sq_size, (7 - (selected_row)) * sq_size),
            )

        # pieces
        main_surface.blit(piece_surface, (0, 0))

        # pseudo_legal_move_hints
        if selected is not None and (hint_squares := game.hint_squares(selected)):
            for hint_square in hint_squares:
                hint_square_row, hint_square_col = divmod(hint_square, dimensions)
                main_surface.blit(
                    hint_square_surface,
                    (hint_square_col * sq_size, (7 - (hint_square_row)) * sq_size),
                )
        # -finish-rendering-the-frame------------------------------
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()
    sys.exit()


def main() -> None:
    window_context: WindowContext = WindowContext() 
    game_init(window_context)
    clock: pygame.Clock = window_context.create_clock()
    screen: pygame.Surface = window_context.create_screen()
    window_context.set_title("KnightPy")
    game: Game = Game()  # starts from the standard position
    game_loop(main_surface=screen, clock=clock, game=game)


if __name__ == "__main__":
    main()
