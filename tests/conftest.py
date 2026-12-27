from pathlib import Path

import pytest
from PIL import Image


@pytest.fixture
def make_image():
    """Cria uma imagem de teste. exif: dict {tag_id: valor}. fmt: formato do Pillow (padrão pela extensão)."""

    def _make(path: Path, size=(800, 600), color=(120, 120, 120), exif: dict | None = None, fmt: str | None = None) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        img = Image.new("RGB", size, color)
        kwargs = {}
        if exif:
            ex = Image.Exif()
            for k, v in exif.items():
                ex[k] = v
            kwargs["exif"] = ex.tobytes()
        img.save(path, format=fmt, **kwargs)
        return path

    return _make


@pytest.fixture(autouse=True)
def _config_isolada(tmp_path_factory, monkeypatch):
    """Nenhum teste escreve no %APPDATA% de verdade."""
    monkeypatch.setenv("FOTOBLITZ_CONFIG_DIR", str(tmp_path_factory.mktemp("config")))
