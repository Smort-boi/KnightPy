from board import Piece, Board


PIECE_VALUES: dict[int, int] = {
    Piece.pawn: 100,
    Piece.knight: 320,
    Piece.bishop: 330,
    Piece.rook: 550,
    Piece.queen: 900,
    Piece.king: 0,
}
MATE_SCORE:int = 1_00_000
INFINITY:int = 1_000_000
