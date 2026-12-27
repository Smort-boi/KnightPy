from dataclasses import dataclass

"""The Board module handles all the move legality and board state"""


# daman was here
class Piece:
    """Handles all the attributes associated with the Pieces which are stored on the board"""

    COLOR_MASK: int = 0b11_000
    PIECE_MASK: int = 0b00_111

    none: int = 0b00_000  # 0
    king: int = 0b00_001  # 1
    pawn: int = 0b00_010  # 2
    knight: int = 0b00_011  # 3
    bishop: int = 0b00_100  # 4
    rook: int = 0b00_101  # 5
    queen: int = 0b00_110  # 6

    black: int = 0b01_000  # 8
    white: int = 0b10_000  # 16

    SYMBOL_TO_TYPE: dict[str, int] = {
        "k": king,
        "p": pawn,
        "n": knight,
        "b": bishop,
        "r": rook,
        "q": queen,
    }
    TYPE_TO_SYMBOL: dict[int, str] = {v: k for k, v in SYMBOL_TO_TYPE.items()}

    @staticmethod
    def color(piece: int) -> int:
        """returns the color of the current piece (piece = self.squares[index])"""
        return 0 if piece == 0 else (piece & Piece.COLOR_MASK)

    @staticmethod
    def piece_type(piece: int) -> int:
        """returns the type of the current piece (piece = self.squares[index])"""
        return piece & Piece.PIECE_MASK

    @staticmethod
    def iscolor(piece: int, color: int) -> bool:
        """checks if the current piece is the same as the given color (piece = self.squares[index])"""
        return (piece & Piece.COLOR_MASK) == color

    @staticmethod
    def opposite(piece: int) -> int:
        """returns the oppoosite teams color when given the entire  (piece = self.squares[index])"""
        return 0 if piece == 0 else (piece ^ Piece.COLOR_MASK)


class Geometry:
    """precomputed ray tables and jump tables, indexed by square where : (0<=int(square)<64 == True)"""

    ORTHOGONAL: tuple[int, ...] = (-8, 8, -1, 1)
    DIAGONAL: tuple[int, ...] = (-9, 9, -7, 7)

    DIRECTION_DELTAS: dict[int, tuple[int, int]] = {
        -8: (-1, 0),
        8: (1, 0),
        1: (0, 1),
        -1: (0, -1),
        -7: (-1, 1),
        -9: (-1, -1),
        +9: (1, 1),
        +7: (1, -1),
    }

    KING_OFFSETS: tuple[tuple[int, int], ...] = (
        (-1, 0),
        (1, 0),
        (0, 1),
        (0, -1),
        (-1, 1),
        (-1, -1),
        (1, 1),
        (1, -1),
    )
    KNIGHT_OFFSETS: tuple[tuple[int, int], ...] = (
        (-2, 1),
        (-2, -1),
        (1, -2),
        (1, 2),
        (-1, 2),
        (-1, -2),
        (2, -1),
        (2, 1),
    )

    @staticmethod
    def _build_ray_table(
        direction_deltas: dict[int, tuple[int, int]],
    ) -> tuple[dict[int, tuple[int, ...]], ...]:
        rays: list[dict[int, tuple[int, ...]]] = []

        for square in range(64):
            row, col = divmod(square, 8)
            square_rays: dict[int, tuple[int, ...]] = {}

            for offset, (dr, dc) in direction_deltas.items():
                ray: list[int] = []
                r, c = row + dr, col + dc

                while 0 <= r < 8 and 0 <= c < 8:
                    ray.append(r * 8 + c)
                    r += dr
                    c += dc

                square_rays[offset] = tuple(ray)
            rays.append(square_rays)

        return tuple(rays)

    @staticmethod
    def _build_jump_table(
        offsets: tuple[tuple[int, int], ...],
    ) -> tuple[tuple[int, ...], ...]:
        table: list[tuple[int, ...]] = []
        for square in range(64):
            row, col = divmod(square, 8)
            targets: list[int] = []
            for dr, dc in offsets:
                r = dr + row
                c = dc + col
                if 0 <= r < 8 and 0 <= c < 8:
                    targets.append(r * 8 + c)
            table.append(tuple(targets))
        return tuple(table)

    RAYS: tuple[dict[int, tuple[int, ...]], ...] = _build_ray_table(
        direction_deltas=DIRECTION_DELTAS
    )
    KNIGHT_TARGETS: tuple[tuple[int, ...], ...] = _build_jump_table(
        offsets=KNIGHT_OFFSETS
    )
    KING_TARGETS: tuple[tuple[int, ...], ...] = _build_jump_table(offsets=KING_OFFSETS)


class Castling:
    """Castling-rights but flags and the mask used to update them"""

    WK: int = 0b0001  # 1
    WQ: int = 0b0010  # 2
    BK: int = 0b0100  # 4
    BQ: int = 0b1000  # 8

    @staticmethod
    def _build_mask(wk: int, wq: int, bk: int, bq: int) -> list[int]:
        # AND-ing rights with this mask for both the from- and to-square of a move removes
        # rights when a king/rook moves or a rook is captured.
        mask = [wk | wq | bk | bq] * 64  # 15 on each square
        mask[0] &= ~wq
        mask[4] &= ~(wk | wq)
        mask[7] &= ~wk
        mask[56] &= ~bq
        mask[60] &= ~(bk | bq)
        mask[63] &= ~bk
        return mask

    MASK: list[int] = _build_mask(wk=WK, wq=WQ, bk=BK, bq=BQ)


@dataclass(frozen=True, slots=True)
class Move:
    start: int
    end: int
    piece: int
    captured: int = Piece.none
    promotion: int = Piece.none  # full piece (color | type) the pawn becomes
    is_en_passant: bool = False
    is_castle: bool = False

    def _sq_to_str(self, sq: int) -> str:
        """Converts an index (0-63) to algebraic notation (e.g., 0 -> 'a1')."""
        row, col = divmod(sq, 8)
        return f"{chr(ord('a') + col)}{row + 1}"

    def to_uci(self) -> str:
        """Returns the move in UCI string format (e.g., 'e2e4')."""
        move_str: str = self._sq_to_str(self.start) + self._sq_to_str(self.end)

        if self.promotion != Piece.none:
            promotion_pieces: dict[int, str] = {
                Piece.queen: "q",
                Piece.knight: "n",
                Piece.rook: "r",
                Piece.bishop: "b",
            }

            move_str += promotion_pieces.get(Piece.piece_type(self.promotion), "")

        return move_str


class Board:
    """
    Holds position state and can apply/undo moves.
    It does not decide whether a move is legal; see legal_moves().
    """

    @dataclass(frozen=True, slots=True)
    class _Undo:
        move: Move
        castling: int
        ep_square: int
        halfmove: int
        fullmove: int

    STARTING_FEN: str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

    def __init__(self, fen: str | None = None) -> None:
        self.squares: list[int] = [Piece.none] * 64
        self.turn: int = Piece.white
        self.castling: int = 0
        self.ep_square: int = -1  # square a pawn can capture onto en passant, or -1
        self.halfmove: int = 0
        self.fullmove: int = 1
        self.king_squares: dict[int, int] = {Piece.white: -1, Piece.black: -1}
        self.history: list[Board._Undo] = []
        self.set_fen(fen if fen is not None else Board.STARTING_FEN)

    # ---- FEN ------------------------------------------------------------- #
    def set_fen(self, fen: str) -> None:
        """Load a FEN string, fully resetting the board. Raises ValueError if invalid."""
        parts = fen.split()
        if not parts:
            raise ValueError("Empty FEN string")

        placement: str = parts[0]
        turn: str = parts[1].lower() if len(parts) > 1 else "w"
        castling: str = parts[2] if len(parts) > 2 else "-"
        ep: str = parts[3] if len(parts) > 3 else "-"

        if turn not in ("w", "b"):
            raise ValueError(f"Invalid side to move in FEN: {turn!r}")

        squares: list[int] = [Piece.none] * 64
        king_squares: dict[int, int] = {Piece.white: -1, Piece.black: -1}

        rank, file = 7, 0

        for char in placement:
            if char == "/":
                rank -= 1
                file = 0
            elif char.isdigit():
                file += int(char)
            else:
                symbol: str = char.lower()
                if symbol not in Piece.SYMBOL_TO_TYPE:
                    raise ValueError(f"Invalid piece {char!r} in FEN")

                if not (0 <= rank < 8 and 0 <= file < 8):
                    raise ValueError("FEN piece placement runs off the board")

                color: int = Piece.white if char.isupper() else Piece.black
                piece_type: int = Piece.SYMBOL_TO_TYPE[symbol]
                index: int = rank * 8 + file
                squares[index] = color | piece_type

                if piece_type == Piece.king:
                    if king_squares[color] != -1:
                        raise ValueError("FEN has more than one king for a side")
                    king_squares[color] = index
                file += 1

        if -1 in king_squares.values():
            raise ValueError("FEN must contain exactly one king per side")

        rights: int = 0
        for char in castling:
            rights = rights | {
                "K": Castling.WK,
                "Q": Castling.WQ,
                "k": Castling.BK,
                "q": Castling.BQ,
            }.get(char, 0)

        ep_square = -1
        if ep != "-":
            if len(ep) != 2 or ep[0] not in "abcdefgh" or ep[1] not in "12345678":
                raise ValueError(f"Invalid en passant square in FEN: {ep!r}")
            ep_square: int = (int(ep[1]) - 1) * 8 + (ord(ep[0]) - ord("a"))

        self.squares: list[int] = squares
        self.king_squares: dict[int, int] = king_squares
        self.turn = Piece.white if turn == "w" else Piece.black
        self.castling: int = rights
        self.ep_square: int = ep_square
        self.halfmove: int = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove: int = int(parts[5]) if len(parts) > 5 else 1
        self.history: list[Board._Undo] = []

    # ---- Display --------------------------------------------------------- #
    def __str__(self) -> str:
        lines: list[str] = []

        for rank in range(7, -1, -1):
            row: list[str] = []

            for file in range(8):
                piece = self.squares[rank * 8 + file]
                if piece == Piece.none:
                    row.append(".")
                else:
                    symbol = Piece.TYPE_TO_SYMBOL[Piece.piece_type(piece)]
                    row.append(
                        symbol.upper() if Piece.iscolor(piece, Piece.white) else symbol
                    )

            lines.append(f"{rank + 1}| " + " ".join(row))
        lines.append("   _______________")
        lines.append("   a b c d e f g h")
        lines.append(f"{'White' if self.turn == Piece.white else 'Black'} to move")
        return "\n".join(lines)

    # ---- Turn ------------------------------------------------------------ #
    def toggle_turn(self) -> None:
        self.turn = Piece.opposite(self.turn)

    # ---- Make / undo ----------------------------------------------------- #
    def make_move(self, move: Move) -> None:
        """Apply a move. Assumes it came from the move generator; does no checking."""
        # appends to history
        self.history.append(
            Board._Undo(
                move, self.castling, self.ep_square, self.halfmove, self.fullmove
            )
        )

        squares: list[int] = self.squares
        piece: int = move.piece
        color: int = Piece.color(piece)
        piece_type: int = Piece.piece_type(piece)

        squares[move.start] = Piece.none
        if move.is_en_passant:
            squares[move.end + (-8 if color == Piece.white else 8)] = Piece.none
        squares[move.end] = move.promotion or piece

        if move.is_castle:
            if move.end > move.start:  # kingside
                rook_from, rook_to = move.start + 3, move.start + 1
            else:  # queenside
                rook_from, rook_to = move.start - 4, move.start - 1
            squares[rook_to] = squares[rook_from]
            squares[rook_from] = Piece.none

        # updates the king position
        if piece_type == Piece.king:
            self.king_squares[color] = move.end

        self.castling &= Castling.MASK[move.start] & Castling.MASK[move.end]

        self.ep_square = -1
        if piece_type == Piece.pawn and abs(move.end - move.start) == 16:
            self.ep_square = (move.start + move.end) // 2

        if piece_type == Piece.pawn or move.captured != Piece.none:
            self.halfmove = 0
        else:
            self.halfmove += 1
        if color == Piece.black:
            self.fullmove += 1

        self.toggle_turn()

    def undo_move(self) -> None:
        """Undo the most recent move. Does nothing if there is no history."""
        if not self.history:
            return

        undo: Board._Undo = self.history.pop()
        move = undo.move
        squares = self.squares
        color = Piece.color(move.piece)

        self.toggle_turn()

        squares[move.start] = move.piece
        if move.is_en_passant:
            squares[move.end] = Piece.none
            squares[move.end + (-8 if color == Piece.white else 8)] = move.captured
        else:
            squares[move.end] = move.captured

        if move.is_castle:
            if move.end > move.start:
                rook_from, rook_to = move.start + 3, move.start + 1
            else:
                rook_from, rook_to = move.start - 4, move.start - 1
            squares[rook_from] = squares[rook_to]
            squares[rook_to] = Piece.none

        if Piece.piece_type(move.piece) == Piece.king:
            self.king_squares[color] = move.start

        self.castling: int = undo.castling
        self.ep_square: int = undo.ep_square
        self.halfmove: int = undo.halfmove
        self.fullmove: int = undo.fullmove


# --------------------------------------------------------------------------- #
# Attack detection
# --------------------------------------------------------------------------- #
def is_square_attacked(board: Board, square: int, by_color: int) -> bool:
    """True if any piece of `by_color` attacks `square`. Works for empty squares too."""
    squares: list[int] = board.squares

    # Pawns: a white pawn attacks diagonally upward, so it sits one rank below the target.
    row, col = divmod(square, 8)
    pawn_row = row - 1 if by_color == Piece.white else row + 1
    if 0 <= pawn_row < 8:
        pawn = by_color | Piece.pawn
        for c in (col - 1, col + 1):
            if 0 <= c < 8 and squares[pawn_row * 8 + c] == pawn:
                return True

    knight = by_color | Piece.knight
    for target in Geometry.KNIGHT_TARGETS[square]:
        if squares[target] == knight:
            return True

    king = by_color | Piece.king
    for target in Geometry.KING_TARGETS[square]:
        if squares[target] == king:
            return True

    queen: int = by_color | Piece.queen
    rook: int = by_color | Piece.rook
    bishop: int = by_color | Piece.bishop
    rays: dict[int, tuple[int, ...]] = Geometry.RAYS[square]

    for direction in Geometry.ORTHOGONAL:
        for target in rays[direction]:
            piece = squares[target]
            if piece != Piece.none:
                if piece == rook or piece == queen:
                    return True
                break

    for direction in Geometry.DIAGONAL:
        for target in rays[direction]:
            piece: int = squares[target]
            if piece != Piece.none:
                if piece == bishop or piece == queen:
                    return True
                break
    return False


def in_check(board: Board) -> bool:
    """True if the side to move is in check."""
    return is_square_attacked(
        board=board,
        square=board.king_squares[board.turn],
        by_color=Piece.opposite(board.turn),
    )


# --------------------------------------------------------------------------- #
# Move generation
# --------------------------------------------------------------------------- #
def _jump_moves(
    board: Board, index: int, piece: int, targets: tuple[tuple[int, ...], ...]
) -> list[Move]:
    moves: list[Move] = []
    color = Piece.color(piece)
    squares = board.squares
    for target in targets[index]:
        occupant = squares[target]
        if occupant == Piece.none:
            moves.append(Move(index, target, piece))
        elif Piece.color(occupant) != color:
            moves.append(Move(index, target, piece, captured=occupant))
    return moves


def _sliding_moves(
    board: Board, index: int, piece: int, directions: tuple[int, ...]
) -> list[Move]:
    moves: list[Move] = []
    color = Piece.color(piece)
    squares = board.squares
    rays = Geometry.RAYS[index]
    for direction in directions:
        for target in rays[direction]:
            occupant = squares[target]
            if occupant == Piece.none:
                moves.append(Move(index, target, piece))
                continue
            if Piece.color(occupant) != color:
                moves.append(Move(index, target, piece, captured=occupant))
            break
    return moves


def _pawn_moves(board: Board, index: int, piece: int) -> list[Move]:
    moves: list[Move] = []
    squares = board.squares
    color = Piece.color(piece)
    white = color == Piece.white
    forward = 8 if white else -8
    start_row = 1 if white else 6
    promo_row = 7 if white else 0
    row, col = divmod(index, 8)

    def add(target: int, captured: int = Piece.none, en_passant: bool = False) -> None:
        if target // 8 == promo_row:
            for piece_type in (Piece.queen, Piece.rook, Piece.bishop, Piece.knight):
                moves.append(
                    Move(index, target, piece, captured, promotion=color | piece_type)
                )
        else:
            moves.append(Move(index, target, piece, captured, is_en_passant=en_passant))

    # Pushes
    one = index + forward
    if squares[one] == Piece.none:
        add(one)
        two = index + 2 * forward
        if row == start_row and squares[two] == Piece.none:
            moves.append(Move(index, two, piece))

    # Captures (including en passant)
    for dc in (-1, 1):
        c = col + dc
        if not 0 <= c < 8:
            continue
        target = one - col + c
        occupant = squares[target]
        if occupant != Piece.none:
            if Piece.color(occupant) != color:
                add(target, captured=occupant)
        elif target == board.ep_square:
            add(target, captured=squares[target - forward], en_passant=True)
    return moves


def _castling_moves(board: Board, index: int, piece: int) -> list[Move]:
    """Castling needs 'is the square attacked', so this part of pseudo-legal generation does that check."""
    color: int = Piece.color(piece)
    white: bool = color == Piece.white
    base: int = 0 if white else 56
    if index != base + 4:
        return []

    squares: list[int] = board.squares
    enemy: int = Piece.opposite(color)
    rook: int = color | Piece.rook
    kingside: int = Castling.WK if white else Castling.BK
    queenside: int = Castling.WQ if white else Castling.BQ
    moves: list[Move] = []

    if is_square_attacked(board, index, enemy):
        return moves

    if (
        board.castling & kingside
        and squares[base + 5] == Piece.none
        and squares[base + 6] == Piece.none
        and squares[base + 7] == rook
        and not is_square_attacked(board, base + 5, by_color=enemy)
        and not is_square_attacked(board, base + 6, by_color=enemy)
    ):
        moves.append(Move(start=index, end=(base + 6), piece=piece, is_castle=True))

    if (
        board.castling & queenside
        and squares[base + 1] == Piece.none
        and squares[base + 2] == Piece.none
        and squares[base + 3] == Piece.none
        and squares[base + 0] == rook
        and not is_square_attacked(board, base + 3, by_color=enemy)
        and not is_square_attacked(board, base + 2, by_color=enemy)
    ):
        moves.append(Move(index, base + 2, piece, is_castle=True))
    return moves


def pseudo_legal_moves(board: Board, index: int) -> list[Move]:
    """Moves following piece movement rules, ignoring whether they leave the own king in check."""
    piece: int = board.squares[index]
    if piece == Piece.none or Piece.color(piece) != board.turn:
        return []

    piece_type: int = Piece.piece_type(piece)

    if piece_type == Piece.pawn:
        return _pawn_moves(board, index, piece)
    elif piece_type == Piece.knight:
        return _jump_moves(board, index, piece, Geometry.KNIGHT_TARGETS)
    elif piece_type == Piece.bishop:
        return _sliding_moves(board, index, piece, Geometry.DIAGONAL)
    elif piece_type == Piece.rook:
        return _sliding_moves(board, index, piece, Geometry.ORTHOGONAL)
    elif piece_type == Piece.queen:
        return _sliding_moves(
            board, index, piece, Geometry.ORTHOGONAL + Geometry.DIAGONAL
        )
    elif piece_type == Piece.king:
        return _jump_moves(
            board, index, piece, Geometry.KING_TARGETS
        ) + _castling_moves(board, index, piece)
    return []


def legal_moves(board: Board, index: int) -> list[Move]:
    """Fully legal moves for the piece on `index`: pseudo-legal moves that don't leave the mover's king attacked."""
    mover: int = board.turn
    result: list[Move] = []
    for move in pseudo_legal_moves(board, index):
        board.make_move(move)
        # make_move flipped the turn, so board.turn is now the opponent: the attacker we care about.
        if not is_square_attacked(board, board.king_squares[mover], board.turn):
            result.append(move)
        board.undo_move()
    return result


def all_legal_moves(board: Board) -> list[Move]:
    moves: list[Move] = []
    for index in range(64):
        piece = board.squares[index]
        if piece != Piece.none and Piece.color(piece) == board.turn:
            moves.extend(legal_moves(board, index))
    return moves


def game_status(board: Board) -> str:
    """'ongoing', 'checkmate', or 'stalemate' (draw-by-rule detection not included yet)."""
    for index in range(64):
        piece: int = board.squares[index]
        if (
            (piece != Piece.none)
            and (Piece.color(piece) == board.turn)
            and legal_moves(board, index)
        ):
            return "ongoing"
    return "checkmate" if in_check(board) else "stalemate"


# UI controller: the only place that knows about pixels and selection
# soon to be removed
def pixels_to_square(coordinates: tuple[int, int], sq_size: int) -> int:
    """Convert pixel (x, y) to a square index, with White at the bottom of the screen."""
    x = coordinates[0] // sq_size
    y = 7 - (coordinates[1] // sq_size)
    return y * 8 + x


class BoardHandler:
    """Wraps a Board with click-to-move selection state."""

    def __init__(self, fen: str | None = None) -> None:
        self.board: Board = Board()
        self.board.set_fen(fen if fen is not None else Board.STARTING_FEN)
        self.selected: int | None = None
        self.targets: list[int] = []  # squares to highlight for the selected piece
        self.in_check: bool = in_check(self.board)

    def click(
        self, coordinates: tuple[int, int], sq_size: int, promotion: int = Piece.queen
    ) -> Move | None:
        """Handle a click. Returns the Move if one was played, otherwise None."""
        index: int = pixels_to_square(coordinates=coordinates, sq_size=sq_size)

        if not (0 <= index < 64):
            return None

        if self.selected is not None:
            move: Move | None = self._find_move(self.selected, index, promotion)
            if move is not None:
                self.board.make_move(move)
                self.in_check: bool = in_check(self.board)
                self._deselect()
                return move

        piece: int = self.board.squares[index]
        if piece != Piece.none and Piece.color(piece) == self.board.turn:
            self.selected = index
            self.targets = sorted({move.end for move in legal_moves(self.board, index)})
        else:
            self._deselect()
        return None

    def undo(self) -> None:
        """Undo the last move and clear any selection."""
        self.board.undo_move()
        self.in_check = in_check(self.board)
        self._deselect()

    def hint_squares(self, start: int) -> list[int]:
        # returns cached result with re-computation as a fallback
        if self.selected == start and self.targets:
            return self.targets

        return [move.end for move in legal_moves(self.board, start)]

    def checked_square(self) -> int | None:
        if self.in_check:
            return self.board.king_squares[self.board.turn]
        return None

    def _find_move(self, start: int, end: int, promotion: int) -> Move | None:
        for move in legal_moves(self.board, start):
            if move.end != end:
                continue
            if move.promotion and Piece.piece_type(move.promotion) != promotion:
                continue
            return move
        return None

    def _deselect(self) -> None:
        self.selected = None
        self.targets = []


def main() -> None:
    board: Board = Board()
    print(board)


if __name__ == "__main__":
    main()
