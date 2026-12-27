"""Tem gente na foto? YOLO11n-pose em ONNX, roda 100% no computador (sem internet).

pessoa     = alguém com rosto (nariz/olhos/orelhas) ou os dois ombros visíveis
duvidosa   = o modelo viu parte de alguém (pé, mão, perna) mas sem rosto/ombros
sem_pessoa = ninguém
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

MODEL_NAME = "yolo11n-pose.onnx"
DET_CONF = 0.3
PERSON_BOX = 0.4
KPT_MIN = 0.5
NMS_IOU = 0.45
SIZE = 640


def classify_detections(box_conf: np.ndarray, kpt_conf: np.ndarray) -> str:
    if len(box_conf) == 0:
        return "sem_pessoa"
    for b, k in zip(box_conf, kpt_conf):
        face = k[:5].max() >= KPT_MIN
        shoulders = k[5] >= KPT_MIN and k[6] >= KPT_MIN
        if b >= PERSON_BOX and (face or shoulders):
            return "pessoa"
    return "duvidosa"


def model_path() -> Path | None:
    here = Path(__file__).resolve()
    cands = []
    if hasattr(sys, "_MEIPASS"):
        cands.append(Path(sys._MEIPASS) / "models" / MODEL_NAME)
    cands += [here.parents[1] / "models" / MODEL_NAME, here.parents[3] / "models" / MODEL_NAME]
    return next((p for p in cands if p.is_file()), None)


def _letterbox(img: Image.Image) -> np.ndarray:
    w, h = img.size
    r = SIZE / max(w, h)
    nw, nh = max(1, round(w * r)), max(1, round(h * r))
    canvas = Image.new("RGB", (SIZE, SIZE), (114, 114, 114))
    canvas.paste(img.convert("RGB").resize((nw, nh), Image.BILINEAR), ((SIZE - nw) // 2, (SIZE - nh) // 2))
    a = np.asarray(canvas, dtype=np.float32) / 255.0
    return a.transpose(2, 0, 1)[None]


def _nms(boxes: np.ndarray, scores: np.ndarray, iou: float) -> list[int]:
    x1, y1 = boxes[:, 0] - boxes[:, 2] / 2, boxes[:, 1] - boxes[:, 3] / 2
    x2, y2 = boxes[:, 0] + boxes[:, 2] / 2, boxes[:, 1] + boxes[:, 3] / 2
    area = (x2 - x1) * (y2 - y1)
    order = scores.argsort()[::-1]
    keep = []
    while order.size:
        i = order[0]
        keep.append(int(i))
        xx1, yy1 = np.maximum(x1[i], x1[order[1:]]), np.maximum(y1[i], y1[order[1:]])
        xx2, yy2 = np.minimum(x2[i], x2[order[1:]]), np.minimum(y2[i], y2[order[1:]])
        inter = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
        ov = inter / (area[i] + area[order[1:]] - inter + 1e-9)
        order = order[1:][ov <= iou]
    return keep


class PeopleDetector:
    def __init__(self, model_path: Path):
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        self.session = ort.InferenceSession(str(model_path), opts, providers=["CPUExecutionProvider"])
        self.input = self.session.get_inputs()[0].name

    def classify(self, img: Image.Image) -> str:
        out = self.session.run(None, {self.input: _letterbox(img)})[0][0]  # (56, 8400)
        pred = out.T
        conf = pred[:, 4]
        pred = pred[conf >= DET_CONF]
        if not len(pred):
            return "sem_pessoa"
        keep = _nms(pred[:, :4], pred[:, 4], NMS_IOU)
        pred = pred[keep]
        kpt = pred[:, 5:].reshape(-1, 17, 3)[:, :, 2]
        return classify_detections(pred[:, 4], kpt)
