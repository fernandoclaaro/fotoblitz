"""Gera src/fotoblitz/assets/icon.ico (raio sobre moldura de foto). Rodar só se quiser mudar o ícone."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "src" / "fotoblitz" / "assets"


def draw(size: int = 1024) -> Image.Image:
    s = size / 256
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((16 * s, 40 * s, 240 * s, 216 * s), radius=28 * s, fill=(30, 30, 30, 255),
                        outline=(237, 237, 237, 255), width=int(10 * s))
    d.polygon([(40 * s, 190 * s), (95 * s, 120 * s), (130 * s, 160 * s), (165 * s, 115 * s), (216 * s, 190 * s)],
              fill=(90, 90, 90, 255))
    d.ellipse((168 * s, 64 * s, 204 * s, 100 * s), fill=(90, 90, 90, 255))
    bolt = [(150, 8), (78, 140), (124, 140), (100, 248), (184, 104), (136, 104), (166, 8)]
    d.polygon([(x * s, y * s) for x, y in bolt], fill=(255, 179, 0, 255), outline=(18, 18, 18, 255), width=int(6 * s))
    return im


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    big = draw()
    big.resize((256, 256), Image.LANCZOS).save(OUT / "icon.ico", sizes=[(256, 256), (48, 48), (32, 32), (16, 16)])
    big.resize((512, 512), Image.LANCZOS).save(OUT / "icon.png")
    print("ícone salvo em", OUT)
