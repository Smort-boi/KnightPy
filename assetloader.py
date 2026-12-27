import sys
from pathlib import Path

from pygame import Surface, image, transform

from board import Piece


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

    def load_image(self, file_name: str, size: int | None = None) -> Surface:
        """Specify a single image file path (for example, a window icon)."""
        file_path: Path = self.asset_dir / file_name
        if not file_path.is_file():
            raise FileNotFoundError(
                f"Missing required asset: '{file_name}' in directory '{self.asset_dir}'"
            )

        surface: Surface = image.load(str(file_path)).convert_alpha()
        if size is not None:
            if size <= 0:
                raise ValueError("Size must be a positive integer")
            surface = transform.smoothscale(surface, (size, size))
        return surface

    def load_raw_pieces(self) -> dict[int, Surface]:
        """Load unscaled piece surfaces for caching or theme switching."""
        return {
            piece_id: self.load_image(file_name)
            for file_name, piece_id in self.PIECE_FILE_TO_ID.items()
        }

    def load_pieces(self, size: int) -> dict[int, Surface]:
        """Load piece surfaces pre-scaled to a square `size`."""
        if size <= 0:
            raise ValueError("Size must be a positive integer")
        return {
            piece_id: self.load_image(file_name, size=size)
            for file_name, piece_id in self.PIECE_FILE_TO_ID.items()
        }


def get_absolute_path() -> Path:
    """Return the base directory, whether running as a script or a frozen PyInstaller bundle. \n -Naman"""
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore
    elif hasattr(sys, "frozen"):
        return Path(sys.executable).resolve().parent
    else:
        return Path(__file__).resolve().parent
