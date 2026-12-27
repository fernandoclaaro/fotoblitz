"""Exporta o YOLO11n-pose para ONNX (só para quem desenvolve; o instalador já leva o .onnx).

Uso:  pip install -e ".[dev]"  e depois  python scripts/export_model.py
"""
import shutil
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "models" / "yolo11n-pose.onnx"


def main() -> None:
    work = ROOT / "build" / "modelo"
    work.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(work / "yolo11n-pose.pt"))
    out = Path(model.export(format="onnx", imgsz=640, opset=12, simplify=False))
    DEST.parent.mkdir(exist_ok=True)
    shutil.move(str(out), DEST)
    print(f"modelo salvo em {DEST}")


if __name__ == "__main__":
    main()
