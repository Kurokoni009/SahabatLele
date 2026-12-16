from __future__ import annotations

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ui import theme

KATEGORI = ["LeleBongsor", "LeleNormal", "LeleKuntet"]
WARNA_SKENARIO = [theme.SAGE_DARK, theme.WATER_DARK, theme.AMBER]


def _gaya(ax) -> None:
    ax.set_facecolor(theme.PANEL)
    for sisi in ("top", "right"):
        ax.spines[sisi].set_visible(False)
    for sisi in ("left", "bottom"):
        ax.spines[sisi].set_color(theme.LINE)
    ax.tick_params(colors=theme.MUTED, labelsize=9, length=3)
    ax.grid(axis="y", color=theme.LINE, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)


def buat_kanvas(master, lebar: float = 6.4, tinggi: float = 3.2, kolom: int = 1):
    fig = Figure(figsize=(lebar, tinggi), dpi=100, facecolor=theme.PANEL)
    axes = [fig.add_subplot(1, kolom, i + 1) for i in range(kolom)]
    for ax in axes:
        _gaya(ax)
    kanvas = FigureCanvasTkAgg(fig, master=master)
    widget = kanvas.get_tk_widget()
    widget.configure(bg=theme.PANEL, highlightthickness=0)

    def _atur_ulang(_e=None) -> None:
        try:
            fig.tight_layout(pad=1.2)
            kanvas.draw_idle()
        except Exception:
            pass
    widget.bind("<Configure>", _atur_ulang, add="+")
    return fig, axes, kanvas


def _selesai(fig, kanvas) -> None:
    fig.tight_layout(pad=1.2)
    kanvas.draw_idle()


def gambar_populasi_harian(
    fig, ax, kanvas, hari, data, kompak: bool = False, total_hidup=None
) -> None:
    ax.clear()
    _gaya(ax)
    puncak_data = [max(v) for v in data.values() if v]
    if total_hidup:
        puncak_data.append(max(total_hidup))
    puncak = max(puncak_data or [1]) or 1
    terpakai: list[float] = []
    for k in KATEGORI:
        ax.plot(hari, data[k], color=theme.WARNA_KATEGORI[k], linewidth=2.4,
                label=(theme.NAMA_KATEGORI[k].replace("Lele ", "") if kompak else theme.NAMA_KATEGORI[k]), marker="o" if len(hari) <= 16 else None, markersize=4)
        if hari:
            geser = -3
            while any(abs(data[k][-1] - y) < puncak * 0.07 for y in terpakai):
                geser += 11
                terpakai.append(data[k][-1] + geser * puncak / 150)
                break
            terpakai.append(data[k][-1] + (geser + 3) * puncak / 150)
            ax.annotate(str(data[k][-1]), (hari[-1], data[k][-1]), textcoords="offset points",
                        xytext=(6, geser), fontsize=9, color=theme.TEXT)
    if total_hidup:
        ax.plot(hari, total_hidup, color=theme.TEXT, linewidth=1.8, linestyle="--",
                label="Total hidup")
    ax.set_xlabel("Hari simulasi", color=theme.MUTED, fontsize=10)
    ax.set_ylabel("Jumlah ikan (ekor)", color=theme.MUTED, fontsize=10)
    ax.set_ylim(bottom=0)
    if hari:
        ax.set_xlim(hari[0], hari[-1] + max(1, (hari[-1] - hari[0]) * 0.08))
    if kompak:
        ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=3, labelcolor=theme.TEXT,
                  bbox_to_anchor=(0.5, -0.28), handlelength=1.4, columnspacing=1.0)
    else:
        ax.legend(frameon=False, fontsize=9, loc="upper right", ncol=3,
                  labelcolor=theme.TEXT, bbox_to_anchor=(1.0, 1.14))
    _selesai(fig, kanvas)


def gambar_awal_akhir(fig, ax, kanvas, awal, akhir) -> None:
    ax.clear()
    _gaya(ax)
    xs = range(len(KATEGORI))
    lebar = 0.36
    nama = [theme.NAMA_KATEGORI[k].replace("Lele ", "") for k in KATEGORI]
    if awal:
        b1 = ax.bar([x - lebar / 2 for x in xs], [awal.get(k, 0) for k in KATEGORI], lebar,
                    color=theme.PANEL_ALT, edgecolor=theme.BROWN, linewidth=1.2, label="Awal")
        for r in b1:
            ax.annotate(str(int(r.get_height())), (r.get_x() + r.get_width() / 2, r.get_height()),
                        ha="center", xytext=(0, 3), textcoords="offset points", fontsize=9,
                        color=theme.MUTED)
    b2 = ax.bar([x + (lebar / 2 if awal else 0) for x in xs], [akhir.get(k, 0) for k in KATEGORI],
                lebar, color=[theme.WARNA_KATEGORI[k] for k in KATEGORI], label="Akhir")
    for r in b2:
        ax.annotate(str(int(r.get_height())), (r.get_x() + r.get_width() / 2, r.get_height()),
                    ha="center", xytext=(0, 3), textcoords="offset points", fontsize=9,
                    color=theme.TEXT, fontweight="bold")
    ax.set_xticks(list(xs))
    ax.set_xticklabels(nama)
    ax.set_ylabel("Jumlah ikan (ekor)", color=theme.MUTED, fontsize=10)
    ax.legend(frameon=False, fontsize=9, labelcolor=theme.TEXT, loc="upper right")
    _selesai(fig, kanvas)


def gambar_batang(fig, ax, kanvas, nama, nilai, judul, satuan="", warna=None, terbaik=None) -> None:
    ax.clear()
    _gaya(ax)
    warna = warna or WARNA_SKENARIO
    batang = ax.bar(nama, nilai, color=[warna[i % len(warna)] for i in range(len(nama))], width=0.55)
    puncak = max(nilai) if nilai and max(nilai) > 0 else 1
    for i, r in enumerate(batang):
        teks = f"{nilai[i]:.1f}{satuan}".replace(".", ",") if isinstance(nilai[i], float) \
            else f"{nilai[i]}{satuan}"
        ax.annotate(teks, (r.get_x() + r.get_width() / 2, r.get_height()), ha="center",
                    xytext=(0, 3), textcoords="offset points", fontsize=10, color=theme.TEXT,
                    fontweight="bold")
    ax.set_ylim(0, puncak * 1.18)
    ax.set_title(judul, fontsize=11, color=theme.TEXT, fontweight="bold", loc="left")
    _selesai(fig, kanvas)


def gambar_garis_skenario(fig, ax, kanvas, deret: list[tuple[str, list[int], list[int]]]) -> None:
    ax.clear()
    _gaya(ax)
    for i, (nama, hari, total) in enumerate(deret):
        ax.plot(hari, total, color=WARNA_SKENARIO[i % 3], linewidth=2.4, label=nama)
    ax.set_xlabel("Hari simulasi", color=theme.MUTED, fontsize=10)
    ax.set_ylabel("Total populasi (ekor)", color=theme.MUTED, fontsize=10)
    ax.legend(frameon=False, fontsize=9, labelcolor=theme.TEXT, loc="lower left")
    _selesai(fig, kanvas)
