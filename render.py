import pathlib
import sys

import pygame

from board import Game, Piece

# Constants
DIMENSIONS: int = 8
SQ_SIZE: int = 80
WIDTH: int = DIMENSIONS * SQ_SIZE
HEIGHT: int = DIMENSIONS * SQ_SIZE
FPS: int = 60
#COLORS: list[tuple] = [
#    (238, 238, 210),  # lighter color
#    (118, 150, 86),  # darker color
#    (186, 202, 68),  # highlight color
#]
COLORS: dict[str,tuple] = {
    "light_square":(238, 238, 210),  # lighter color
    "dark_square":(118, 150, 86),  # darker color
    "highlight_square":(186, 202, 68),  # highlight color
    "warning_square":(239, 139, 129)  # highlight color
}

def get_absolute_path():
    """Return the base directory for assets, whether running as a script or a frozen PyInstaller bundle."""
    if getattr(sys, "frozen", False):
        return pathlib.Path(sys.executable).resolve().parent
    else:
        return pathlib.Path(__file__).resolve().parent
# initializes pygame contains side effects
def game_init(width,height) -> tuple:
    def _load_icon_surface(icon_directory: str, icon_name: str) -> pygame.Surface:
        """Load, resize, and return a Pygame icon surface from the given path."""
        base_path: pathlib.Path = get_absolute_path()

        if icon_directory:
            icon_path = base_path / icon_directory /icon_name
        else:
            icon_path = base_path /icon_name

        return pygame.transform.scale(pygame.image.load(icon_path), (30, 30))

    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("pygame chess")
    pygame.display.set_icon(_load_icon_surface(icon_directory="assets", icon_name="white-queen.png"))

    clock = pygame.time.Clock()
    return (screen, clock)


# return dict containing the file as values of the aliases
def load_pieces_into_memory(asset_directory:str, size) -> dict[int, pygame.Surface]:

    base_path: pathlib.Path = get_absolute_path()
    asset_dir: pathlib.Path = base_path / asset_directory
    piece_aliases = {
        "black-bishop.png": Piece.black | Piece.bishop,
        "black-king.png"  : Piece.black | Piece.king,
        "black-knight.png": Piece.black | Piece.knight,
        "black-pawn.png"  : Piece.black | Piece.pawn,
        "black-queen.png" : Piece.black | Piece.queen,
        "black-rook.png"  : Piece.black | Piece.rook,
        "white-bishop.png": Piece.white | Piece.bishop,
        "white-king.png"  : Piece.white | Piece.king,
        "white-knight.png": Piece.white | Piece.knight,
        "white-pawn.png"  : Piece.white | Piece.pawn,
        "white-queen.png" : Piece.white | Piece.queen,
        "white-rook.png"  : Piece.white | Piece.rook,
    }
    # Some black magic type shit
    return {
        piece_aliases[item.name]: pygame.transform.smoothscale(
            pygame.image.load(str(item)).convert_alpha(),
            (size, size),
        )
        for item in asset_dir.iterdir()
        if item.is_file() and item.name in piece_aliases
    }


def render_pieces(dimensions: int,sq_size: int,board_array: list[int],piece_surfaces: dict[int, pygame.Surface]) -> pygame.Surface:

    """Renders the Pieces onto a given size Surface"""
    board_surface:pygame.Surface = pygame.Surface((dimensions * sq_size, dimensions * sq_size)).convert_alpha()
    board_surface.fill((0,0,0,0))


    for index, piece in enumerate(board_array):
        if piece == 0: continue

        row:int = (dimensions-1)-(index // dimensions) # flips the row in one step
        col:int = index % dimensions

        rect:tuple[int,int] = (col * sq_size, row * sq_size)
        board_surface.blit(piece_surfaces[piece], rect)

    return board_surface

# renders the BG once to
def render_bg_square(dimensions: int, colors: dict[str,tuple], sq_size: int) -> pygame.Surface:
    board_surface = pygame.Surface((dimensions * sq_size, dimensions * sq_size))
    for i in range(dimensions):
        for j in range(dimensions):
            color = colors["light_square"] if (i+j) % 2 == 0 else colors["dark_square"]
            rect = (j * sq_size, i * sq_size, sq_size, sq_size)
            pygame.draw.rect(board_surface, color, rect)
    return board_surface


def render_highlights(color: tuple, sq_size: int) -> pygame.Surface:
    highlight_surface = pygame.Surface((sq_size, sq_size))
    pygame.draw.rect(highlight_surface, color, (0, 0, sq_size, sq_size))
    return highlight_surface


# the goal is to send the data generated/collected to be sent to
# other functions for processing
def game_loop(main_surface: pygame.Surface, clock: pygame.Clock, game: Game) -> None:
    # pre-rendering------------------------------------------------
    loaded_pieces = load_pieces_into_memory(asset_directory="assets", size=SQ_SIZE)
    board_surface = render_bg_square(dimensions=DIMENSIONS, colors=COLORS,sq_size=SQ_SIZE)
    highlight_surface = render_highlights(color=COLORS["highlight_square"], sq_size=SQ_SIZE)
    warning_surface = render_highlights(color=COLORS["warning_square"], sq_size=SQ_SIZE)
    piece_surface = render_pieces(dimensions=DIMENSIONS, sq_size=SQ_SIZE, board_array=game.board.squares, piece_surfaces=loaded_pieces)
    # --------------------------------------------------------------
    running: bool = True
    while running:
        mouse_pos_x, mouse_pos_y = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.click((mouse_pos_x,mouse_pos_y),sq_size=SQ_SIZE)
                piece_surface = render_pieces(dimensions=DIMENSIONS, sq_size=SQ_SIZE, board_array=game.board.squares, piece_surfaces=loaded_pieces)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_u:
                game.undo()
                piece_surface = render_pieces(dimensions=DIMENSIONS, sq_size=SQ_SIZE, board_array=game.board.squares, piece_surfaces=loaded_pieces)
        # -current-square-index------------------------------------
        current_x = mouse_pos_x // SQ_SIZE
        current_y = mouse_pos_y // SQ_SIZE
        # -start-rendering-the-frame-------------------------------
        main_surface.blit(board_surface, (0, 0))
        main_surface.blit(highlight_surface, (current_x * SQ_SIZE, current_y * SQ_SIZE))
        if game.selected is not None:
            selected_row,selected_col = divmod(game.selected,DIMENSIONS)
            main_surface.blit(highlight_surface,(selected_col*SQ_SIZE,(7-(selected_row))*SQ_SIZE))
        main_surface.blit(piece_surface, (0, 0))

        # -finish-rendering-the-frame------------------------------
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()
    sys.exit()


def main()->None:
    screen, clock = game_init(width=WIDTH,height=HEIGHT)
    game: Game = Game()  # starts from the standard position
    game_loop(main_surface=screen, clock=clock, game=game)

if __name__ == "__main__":
    main()
