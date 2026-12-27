# -*- mode: python ; coding: utf-8 -*-
# PyInstaller (uma pasta, sem console). Rodar via packaging\build.ps1.
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_dynamic_libs

ROOT = Path(SPECPATH).parent
MODEL = ROOT / "models" / "yolo11n-pose.onnx"
if not MODEL.is_file():
    raise SystemExit("Falta models/yolo11n-pose.onnx: rode  python scripts/export_model.py")

heif_datas, heif_bins, heif_hidden = collect_all("pillow_heif")

a = Analysis(
    [str(ROOT / "packaging" / "launch.py")],
    pathex=[str(ROOT / "src")],
    binaries=heif_bins + collect_dynamic_libs("onnxruntime"),
    datas=heif_datas + [
        (str(MODEL), "models"),
        (str(ROOT / "src" / "fotoblitz" / "assets"), "assets"),
    ],
    hiddenimports=heif_hidden,
    excludes=["torch", "torchvision", "ultralytics", "cv2", "matplotlib", "pandas", "scipy",
              "polars", "tkinter", "onnx", "onnxslim", "IPython", "pytest", "PyQt5", "PyQt6", "imagehash", "pywt"],
    noarchive=False,
)
# Partes do Qt que o FotoBlitz nÃ£o usa (deixa o instalador bem menor)
_DROP = ("opengl32sw", "Qt6Quick", "Qt6Qml", "Qt6Pdf", "qpdf", "Qt6VirtualKeyboard", "qtvirtualkeyboard",
         "Qt6OpenGL", "Qt6Network", "Qt6Svg", "qsvg", "Qt6QmlModels", "Qt6QmlMeta", "Qt6QmlWorkerScript")


def _keep(entry):
    name = entry[0].replace("\\", "/")
    if "/translations/" in name and "qtbase_pt_BR" not in name:
        return False
    return not any(d in name for d in _DROP)


a.binaries = [b for b in a.binaries if _keep(b)]
a.datas = [d for d in a.datas if _keep(d)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="FotoBlitz",
    icon=str(ROOT / "src" / "fotoblitz" / "assets" / "icon.ico"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="FotoBlitz", upx=False)
