import pygame

import assetloader
from board import BoardHandler
from states.state import State
from context import BoardContext


class GameScreen(State):
    def __init__(self, game):
        super().__init__(game)
        self.renderer: RenderChessAssets = RenderChessAssets(self.game.board_ctx)
        self.board_handler = BoardHandler()
        self.unscaled_piece_surfaces = self.asset_loader()
        self.piece_surface_cache = PieceSurfaceCache(self.unscaled_piece_surfaces)

        # set once but is modified on board state change
        self.surfaces: dict[str, pygame.Surface] = {}
        self.surface_loader()

        # constantly changing
        self.hovered_square_pos: tuple[int, int] | None = None

        self._pieces_dirty: bool = True
        self._rebuild_pieces()  # initially sets the pieces

    def _rebuild_pieces(self) -> None:
        if self._pieces_dirty:
            scaled_piece_surfaces = self.piece_surface_cache.get_surfaces(
                self.game.board_ctx.sq_size
            )
            self.surfaces["pieces"] = self.renderer.render_pieces(
                self.board_handler.board.squares, scaled_piece_surfaces
            )
            self._pieces_dirty = False

    def _index_to_screen_pos(self, sq_index: int) -> tuple[int, int]:
        dimensions: int = self.game.board_ctx.dimensions
        sq_size: int = self.game.board_ctx.sq_size
        x_origin, y_origin = self.game.board_ctx.board_origin

        row, col = divmod(sq_index, dimensions)
        row_from_top = (dimensions - 1) - row
        return (x_origin + col * sq_size, y_origin + row_from_top * sq_size)

    def update(self, delta_time: float, actions: dict[str, bool]) -> None:
        sq_index: int | None = self._mouse_to_index(self.game.mouse_pos)
        self.hovered_square_pos = (
            self._index_to_screen_pos(sq_index) if sq_index is not None else None
        )

        clicked_index: int | None = self._mouse_to_index(self.game.left_click_pos)
        if actions["m1"] and clicked_index is not None:
            clicked = self.board_handler.click(index=clicked_index)

            if clicked is not None:
                self._pieces_dirty = True

        if actions["undo"]:
            self.board_handler.undo()
            self._pieces_dirty = True
        self._rebuild_pieces()

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((255, 255, 255))

        # checker pattern background
        if "bg" in self.surfaces:
            surface.blit(self.surfaces["bg"], self.game.board_ctx.board_origin)

        # check warning
        checked_square: int | None = self.board_handler.checked_square()
        if checked_square is not None and "warning" in self.surfaces:
            surface.blit(
                self.surfaces["warning"], self._index_to_screen_pos(checked_square)
            )
        # highlight (mouse follow)
        if self.hovered_square_pos is not None and "highlight" in self.surfaces:
            surface.blit(self.surfaces["highlight"], self.hovered_square_pos)

        # highlight (selected piece)
        selected = self.board_handler.selected
        if selected is not None and "highlight" in self.surfaces:
            surface.blit(
                self.surfaces["highlight"], self._index_to_screen_pos(selected)
            )
        # pieces
        if "pieces" in self.surfaces:
            surface.blit(self.surfaces["pieces"], self.game.board_ctx.board_origin)

        if selected is not None:
            hint_squares = self.board_handler.hint_squares(selected)
            if hint_squares and "hint" in self.surfaces:
                for hint_square in hint_squares:
                    surface.blit(
                        self.surfaces["hint"],
                        self._index_to_screen_pos(hint_square),
                    )

    def asset_loader(self) -> dict[int, pygame.Surface]:
        asset_loader = assetloader.AssetLoader(assetloader.get_absolute_path())
        return asset_loader.load_raw_pieces()

    def surface_loader(self):
        self.surfaces["bg"] = self.renderer.bg_squares()
        self.surfaces["highlight"] = self.renderer.highlight_square()
        self.surfaces["hint"] = self.renderer.hint_dot()
        self.surfaces["warning"] = self.renderer.warning_square()

    def _mouse_to_index(self, pos: tuple[int, int] | None) -> int | None:
        if pos is None:
            return
        x_pos, y_pos = pos
        x_origin, y_origin = self.game.board_ctx.board_origin
        dimensions: int = self.game.board_ctx.dimensions
        sq_size: int = self.game.board_ctx.sq_size
        board_right: int = x_origin + dimensions * sq_size
        board_bottom: int = y_origin + dimensions * sq_size

        if not (x_origin <= x_pos < board_right and y_origin <= y_pos < board_bottom):
            return None

        col: int = (x_pos - x_origin) // sq_size
        row_from_top: int = (y_pos - y_origin) // sq_size
        row: int = (dimensions - 1) - row_from_top
        return row * dimensions + col


class RenderChessAssets:
    def __init__(self, board_context: BoardContext) -> None:
        """Initializes the asset renderer using a BoarContext"""
        self.ctx: BoardContext = board_context

    def bg_squares(self) -> pygame.Surface:
        """Returns a self.board sized surface of the background squares"""
        board_size: int = self.ctx.board_size
        dimensions: int = self.ctx.dimensions
        sq_size: int = self.ctx.sq_size
        colors = self.ctx.colors

        board_surface: pygame.Surface = pygame.Surface((board_size, board_size))

        for i in range(dimensions * dimensions):
            row, col = divmod(i, dimensions)

            color: tuple[int, int, int, int] = (
                colors["light_square"]
                if (row + col) % 2 == 0
                else colors["dark_square"]
            )  # sets the color based on the row and column indices
            rect: tuple[int, int, int, int] = (
                col * sq_size,
                row * sq_size,
                sq_size,
                sq_size,
            )
            pygame.draw.rect(board_surface, color, rect)
        return board_surface

    def hint_dot(self, scale: float = 0.3) -> pygame.Surface:
        """Returns the a transparent dot with adjustable scale"""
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

    def _build_square(self, color_key: str) -> pygame.Surface:
        color = self.ctx.colors[color_key]
        colored_square: pygame.Surface = pygame.Surface(
            (self.ctx.sq_size, self.ctx.sq_size)
        ).convert_alpha()
        colored_square.fill((0, 0, 0, 0))

        pygame.draw.rect(
            colored_square, color, (0, 0, self.ctx.sq_size, self.ctx.sq_size)
        )
        return colored_square

    def warning_square(self) -> pygame.Surface:
        return self._build_square("warning_square")

    def highlight_square(self) -> pygame.Surface:
        return self._build_square("highlight_square")

    def render_pieces(
        self, board_array: list[int], piece_surfaces: dict[int, pygame.Surface]
    ) -> pygame.Surface:
        """Returns a `self.ctx.board_size` sized surface"""

        dimensions = self.ctx.dimensions
        sq_size = self.ctx.sq_size

        board_surface: pygame.Surface = pygame.Surface(
            (dimensions * sq_size, dimensions * sq_size)
        ).convert_alpha()
        board_surface.fill((0, 0, 0, 0))

        for index, piece in enumerate(board_array):
            if piece == 0:
                continue

            row: int = (dimensions - 1) - (
                index // dimensions
            )  # flips the row in one step
            col: int = index % dimensions

            rect: tuple[int, int] = (col * sq_size, row * sq_size)

            board_surface.blit(source=piece_surfaces[piece], dest=rect)

        return board_surface


class PieceSurfaceCache:
    def __init__(self, raw_surfaces: dict[int, pygame.Surface]) -> None:
        self.raw_surfaces: dict[int, pygame.Surface] = raw_surfaces
        self._cached_size: int | None = None
        self._scaled_surfaces: dict[int, pygame.Surface] = {}

    def get_surfaces(self, sq_size: int) -> dict[int, pygame.Surface]:
        if sq_size <= 0:
            raise ValueError("Square size must be a positive integer")

        if sq_size == self._cached_size:
            return self._scaled_surfaces

        self._scaled_surfaces = {
            piece_id: pygame.transform.smoothscale(surface, (sq_size, sq_size))
            for piece_id, surface in self.raw_surfaces.items()
        }
        self._cached_size = sq_size
        return self._scaled_surfaces
