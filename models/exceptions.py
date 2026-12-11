"""Custom exception untuk validasi teknis minimal pada SahabatLele."""


class InputTidakValidError(ValueError):
    """Dilempar ketika input melanggar batas logis dasar simulasi (bukan batas SNI kaku)."""

    def __init__(self, pesan: str, field: str = "") -> None:
        super().__init__(pesan)
        self.pesan = pesan
        self.field = field