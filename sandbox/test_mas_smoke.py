
from pathlib import Path
from detect import detect

IMAGE_PATH = str(
    Path(__file__).resolve().parent / 'images/test1.jpeg'
)


def test_detect_returns_valid_results():

    results = detect(IMAGE_PATH)

    assert isinstance(results, list)
    assert results, "Expected detections in the sample street image"

    for item in results:

        assert isinstance(item, dict)

        assert all(
            key in item
            for key in ("label", "confidence", "box")
        )

        assert isinstance(item["label"], str)
        assert item["label"].strip()

        confidence = item["confidence"]

        assert isinstance(confidence, float)
        assert not isinstance(confidence, bool)
        assert 0 <= confidence <= 1

        box = item["box"]

        assert isinstance(box, list)
        assert len(box) == 4

        assert all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            for value in box
        )

        x1, y1, x2, y2 = box

        assert x1 <= x2
        assert y1 <= y2
