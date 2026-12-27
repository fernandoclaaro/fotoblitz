"""Visual escuro e limpo, foco na foto."""
ACCENT = "#FFB300"
RED = "#E53935"
GREEN = "#43A047"

STYLESHEET = f"""
QWidget {{ background: #121212; color: #EDEDED; font-family: 'Segoe UI'; font-size: 11pt; }}
QLabel#title {{ font-size: 20pt; font-weight: 600; }}
QLabel#subtitle {{ color: #9E9E9E; font-size: 10pt; }}
QLabel#notice {{ color: {ACCENT}; }}
QPushButton {{ background: #1F1F1F; border: 1px solid #333; border-radius: 8px; padding: 10px 18px; }}
QPushButton:hover {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: #666; }}
QPushButton#primary {{ background: {ACCENT}; color: #121212; border: none; font-weight: 600; }}
QPushButton#card {{ text-align: left; padding: 16px; min-height: 64px; font-size: 12pt; }}
QListWidget {{ background: #1A1A1A; border: 1px solid #333; border-radius: 8px; padding: 4px; }}
QListWidget::item {{ padding: 8px; }}
QListWidget::item:hover {{ background: #262626; }}
QProgressBar {{ background: #1F1F1F; border: none; border-radius: 4px; height: 8px; text-align: center; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 4px; }}
"""


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def fotos(n: int) -> str:
    return f"{fmt_int(n)} foto" + ("" if n == 1 else "s")


def fmt_mb(nbytes: int) -> str:
    mb = nbytes / (1024 * 1024)
    if nbytes and mb < 1:
        return "menos de 1 MB"
    if mb >= 1024:
        return f"{mb / 1024:.1f} GB".replace(".", ",")
    return f"{fmt_int(round(mb))} MB"
