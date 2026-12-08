"""Titik masuk aplikasi SahabatLele.

Jalankan dari folder proyek:
    python main.py
"""
import sys
from pathlib import Path

# Pastikan impor `models`, `engine`, `storage`, `ui` bekerja dari folder mana pun.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ui.app_gui import AplikasiGUI  # noqa: E402


def main() -> None:
    folder_data = Path(__file__).resolve().parent / "data_simulasi"
    app = AplikasiGUI(str(folder_data))
    app.mainloop()


if __name__ == "__main__":
    main()
