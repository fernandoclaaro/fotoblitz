import subprocess
import sys


def test_version_flag():
    out = subprocess.run([sys.executable, "-m", "fotoblitz", "--version"], capture_output=True, text=True)
    assert out.returncode == 0
    assert out.stdout.strip() == "FotoBlitz 1.0.0"


def test_diagnostico(tmp_path):
    out = tmp_path / "diag.txt"
    r = subprocess.run([sys.executable, "-m", "fotoblitz", "--diagnostico", str(out)], capture_output=True, text=True)
    text = out.read_text(encoding="utf-8")
    assert r.returncode == 0, text
    assert "FotoBlitz 1.0.0" in text
    assert "HEIC: ok" in text and "análise: ok" in text and "detector de pessoas:" in text
    assert "send2trash.win" in text
    assert "RESULTADO: OK" in text


def test_error_log(monkeypatch):
    from fotoblitz import config
    from fotoblitz.__main__ import install_error_log

    monkeypatch.setattr(sys, "excepthook", sys.__excepthook__)
    install_error_log()
    try:
        raise ValueError("algo deu errado")
    except ValueError as e:
        sys.excepthook(type(e), e, e.__traceback__)
    text = (config.config_dir() / "erros.txt").read_text(encoding="utf-8")
    assert "ValueError: algo deu errado" in text and "FotoBlitz 1.0.0" in text
