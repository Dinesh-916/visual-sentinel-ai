import base64
from typing import Dict, Any, List
import cv2
import numpy as np


def analyze_visual_frame(screenshot_bytes: bytes, broken_images: List[Dict[str, Any]]) -> Dict[str, Any]:
    np_arr = np.frombuffer(screenshot_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    if img is None:
        return {"defects": [], "annotated_image_b64": ""}

    annotated = img.copy()
    height, width, _ = img.shape
    defects: List[Dict[str, Any]] = []

    # 1. Highlight DOM-detected broken images with red bounding boxes
    for item in broken_images:
        rect = item.get("rect", {})
        x = int(rect.get("x", 0))
        y = int(rect.get("y", 0))
        w = max(int(rect.get("width", 60)), 24)
        h = max(int(rect.get("height", 60)), 24)
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 0, 255), 3)
        cv2.putText(
            annotated,
            "BROKEN_IMG",
            (x, max(y - 8, 16)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 0, 255),
            2,
        )
        defects.append({
            "type": "broken_image",
            "severity": "high",
            "bbox": [x, y, w, h],
            "detail": f"Broken image asset: {item.get('src', 'unknown')}",
        })

    # 2. Computer Vision edge & whitespace anomaly check (blank screen / collapsed layout)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = float(np.count_nonzero(edges)) / float(width * height)

    if edge_density < 0.004:
        cv2.rectangle(annotated, (12, 12), (width - 12, height - 12), (0, 140, 255), 4)
        cv2.putText(
            annotated,
            "BLANK_OR_STALLED_RENDER",
            (24, 42),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 140, 255),
            2,
        )
        defects.append({
            "type": "blank_render",
            "severity": "critical",
            "bbox": [12, 12, width - 24, height - 24],
            "detail": f"Extremely low visual edge density ({edge_density:.5f}); page may be blank or frozen.",
        })

    # 3. Detect severe horizontal clipping near right viewport edge
    right_strip = edges[:, max(width - 6, 0):width]
    if np.count_nonzero(right_strip) > height * 0.35:
        cv2.line(annotated, (width - 6, 0), (width - 6, height), (0, 0, 255), 4)
        defects.append({
            "type": "horizontal_overflow",
            "severity": "medium",
            "bbox": [width - 20, 0, 20, height],
            "detail": "Visual elements appear clipped against the right viewport boundary.",
        })

    _, buffer = cv2.imencode(".png", annotated)
    annotated_b64 = base64.b64encode(buffer).decode("utf-8")

    return {
        "defects": defects,
        "edge_density": round(edge_density, 5),
        "annotated_image_b64": annotated_b64,
    }
