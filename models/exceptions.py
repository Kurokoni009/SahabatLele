class ValueError(Exception):

    def __init__(self, pesan: str, field: str = "") -> None:
        super().__init__(pesan)
        self.pesan = pesan
        self.field = field


class InputTidakValidError(ValueError):
    pass