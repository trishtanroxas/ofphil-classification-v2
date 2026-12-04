from app.services.ocr_reading_order import sort_ocr_detections_reading_order


def _quad(x1: float, y1: float, x2: float, y2: float):
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def test_fixes_reversed_punong_barangay():
    # EasyOCR returns right word first, left word second
    raw = [
        (_quad(140, 10, 290, 46), "Barangay", 0.99),
        (_quad(10, 12, 130, 48), "Punong", 0.98),
    ]
    text, conf, line_count, lines = sort_ocr_detections_reading_order(raw)
    assert text == "Punong Barangay"
    assert line_count == 1
    assert lines == ["Punong Barangay"]
    assert conf > 0.98


def test_preserves_superscript_ordinal_suffix_and_word_order():
    # Scrambled EasyOCR output for "19th day of May 2025" with elevated "th"
    raw = [
        (_quad(130, 15, 290, 45), "of May 2025", 0.95),
        (_quad(42, 8, 60, 24), "th", 0.88),  # superscript elevated
        (_quad(70, 15, 122, 45), "day", 0.96),
        (_quad(10, 14, 40, 45), "19", 0.97),
    ]
    text, _, line_count, lines = sort_ocr_detections_reading_order(raw)
    assert text == "19th day of May 2025"
    assert line_count == 1
    assert lines == ["19th day of May 2025"]


def test_multiline_top_to_bottom_and_left_to_right():
    raw = [
        (_quad(120, 70, 240, 100), "Manila", 0.95),
        (_quad(10, 72, 110, 100), "Sampaloc,", 0.94),
        (_quad(150, 10, 260, 40), "Zone 47,", 0.97),
        (_quad(10, 12, 140, 40), "Barangay 475,", 0.96),
    ]
    text, _, line_count, lines = sort_ocr_detections_reading_order(raw)
    assert line_count == 2
    assert lines == ["Barangay 475, Zone 47,", "Sampaloc, Manila"]
    assert text == "Barangay 475, Zone 47, Sampaloc, Manila"
