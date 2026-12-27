"""Autoteste: confere se as peças funcionam neste PC (sem abrir janelas, sem internet).

Uso:  FotoBlitz.exe --diagnostico [arquivo.txt]
Grava o relatório no arquivo (padrão: %APPDATA%\\FotoBlitz\\diagnostico.txt).
"""
import platform
import tempfile
import traceback
from pathlib import Path

from fotoblitz import __version__, config


def run(out: Path | None = None) -> int:
    out = Path(out) if out else config.config_dir() / "diagnostico.txt"
    lines = [f"FotoBlitz {__version__}", f"Windows: {platform.platform()}", f"Python: {platform.python_version()}"]
    ok = True

    def check(name, fn):
        nonlocal ok
        try:
            lines.append(f"{name}: {fn() or 'ok'}")
        except Exception as e:  # noqa: BLE001 - o relatório precisa mostrar qualquer falha
            ok = False
            lines.append(f"{name}: FALHOU - {e!r}")
            lines.append(traceback.format_exc())

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def heic():
            import pillow_heif
            from PIL import Image

            from fotoblitz.core.imageio import load_image

            p = tmp / "t.heic"
            pillow_heif.from_pillow(Image.new("RGB", (64, 48), (200, 50, 50))).save(p)
            assert load_image(p).size == (64, 48)

        def analysis():
            from PIL import Image

            from fotoblitz.analysis.runner import analyze_photo
            from fotoblitz.core.scan import scan_folder

            Image.new("RGB", (320, 240), (90, 120, 150)).save(tmp / "a.jpg")
            d = analyze_photo(scan_folder(tmp, False)[0], None)
            assert d["phash"] and d["brilho"] > 0

        def detector():
            from PIL import Image

            from fotoblitz.analysis.people import PeopleDetector, model_path

            p = model_path()
            if p is None:
                return "modelo não encontrado (a análise roda sem separar pessoas)"
            return f"ok ({PeopleDetector(p).classify(Image.new('RGB', (640, 480), (128, 128, 128)))} numa imagem cinza)"

        def trash():
            import send2trash

            from fotoblitz.core.trash import has_recycle_bin

            return (f"ok ({send2trash.send2trash.__module__}; Lixeira na pasta temporária: "
                    f"{'sim' if has_recycle_bin(tmp) else 'não'})")

        def qt():
            import PySide6

            return f"ok (PySide6 {PySide6.__version__})"

        check("HEIC", heic)
        check("análise", analysis)
        check("detector de pessoas", detector)
        check("Lixeira", trash)
        check("interface", qt)

    lines.append("RESULTADO: OK" if ok else "RESULTADO: COM PROBLEMAS")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if ok else 1
