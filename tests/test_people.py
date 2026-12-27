import numpy as np
import pytest
from PIL import Image

from fotoblitz.analysis.people import PeopleDetector, classify_detections, model_path


def kp(**vals):
    k = np.zeros((1, 17))
    for i, v in vals.items():
        k[0, int(i[1:])] = v
    return k


def test_no_detection():
    assert classify_detections(np.zeros(0), np.zeros((0, 17))) == "sem_pessoa"


def test_face_is_person():
    assert classify_detections(np.array([0.9]), kp(k0=0.8)) == "pessoa"


def test_only_ankles_doubtful():
    assert classify_detections(np.array([0.9]), kp(k15=0.9, k16=0.9)) == "duvidosa"


def test_low_box_with_face_doubtful():
    assert classify_detections(np.array([0.35]), kp(k0=0.9, k1=0.9)) == "duvidosa"


def test_shoulders_is_person():
    assert classify_detections(np.array([0.9]), kp(k5=0.6, k6=0.6)) == "pessoa"


def test_one_shoulder_not_enough():
    assert classify_detections(np.array([0.9]), kp(k5=0.9, k6=0.2)) == "duvidosa"


@pytest.mark.skipif(model_path() is None, reason="modelo ONNX não exportado")
def test_detector_runs():
    det = PeopleDetector(model_path())
    assert det.classify(Image.new("RGB", (640, 480), (128, 128, 128))) == "sem_pessoa"
