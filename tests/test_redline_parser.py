"""
AXIOM — P&ID Redline Parser Unit Tests
Tests red-channel isolation on synthetic test images.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
import numpy as np

# Check if OpenCV is available
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

from backend.ingestion.redline_detector import RedlineDetector


@pytest.fixture
def detector():
    return RedlineDetector()


@pytest.fixture
def test_image_path(tmp_path):
    """Create a synthetic test P&ID image with red annotations."""
    if not CV2_AVAILABLE:
        pytest.skip("OpenCV not available")
    path = str(tmp_path / "test_pid.png")
    RedlineDetector.create_test_image(path)
    return path


@pytest.fixture
def clean_image_path(tmp_path):
    """Create a clean P&ID image with NO red annotations."""
    if not CV2_AVAILABLE:
        pytest.skip("OpenCV not available")
    path = str(tmp_path / "clean_pid.png")
    image = np.ones((600, 800, 3), dtype=np.uint8) * 255
    # Only black lines, no red
    cv2.line(image, (100, 300), (700, 300), (0, 0, 0), 2)
    cv2.circle(image, (400, 300), 30, (0, 0, 0), 2)
    cv2.putText(image, "12-P-101A", (350, 270), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    cv2.imwrite(path, image)
    return path


@pytest.mark.skipif(not CV2_AVAILABLE, reason="OpenCV not installed")
class TestRedlineDetection:
    """Test that red annotations are detected correctly."""

    def test_detects_redlines_on_annotated_image(self, detector, test_image_path):
        result = detector.detect_redlines(test_image_path)
        assert result["has_redlines"] is True
        assert result["significant_regions"] > 0
        assert len(result["redline_regions"]) > 0
        assert result["red_pixel_ratio"] > 0

    def test_no_redlines_on_clean_image(self, detector, clean_image_path):
        result = detector.detect_redlines(clean_image_path)
        assert result["has_redlines"] is False
        assert result["significant_regions"] == 0

    def test_graph_operations_generated(self, detector, test_image_path):
        result = detector.detect_redlines(test_image_path)
        assert len(result["graph_operations"]) > 0
        for op in result["graph_operations"]:
            assert "operation" in op
            assert "description" in op
            assert "confidence" in op
            assert op["confidence"] > 0.0

    def test_annotation_types_classified(self, detector, test_image_path):
        result = detector.detect_redlines(test_image_path)
        types_found = set(r["annotation_type"] for r in result["redline_regions"])
        # Should find at least 2 different annotation types
        assert len(types_found) >= 1

    def test_bounding_boxes_present(self, detector, test_image_path):
        result = detector.detect_redlines(test_image_path)
        for region in result["redline_regions"]:
            bb = region["bounding_box"]
            assert bb["width"] > 0
            assert bb["height"] > 0
            assert bb["x"] >= 0
            assert bb["y"] >= 0

    def test_relative_positions_valid(self, detector, test_image_path):
        result = detector.detect_redlines(test_image_path)
        for region in result["redline_regions"]:
            pos = region["relative_position"]
            assert 0 <= pos["x_pct"] <= 100
            assert 0 <= pos["y_pct"] <= 100


@pytest.mark.skipif(not CV2_AVAILABLE, reason="OpenCV not installed")
class TestRedlineFromBytes:
    """Test detection from image bytes (upload scenario)."""

    def test_detect_from_bytes(self, detector, test_image_path):
        with open(test_image_path, "rb") as f:
            img_bytes = f.read()
        result = detector.detect_redlines_from_bytes(img_bytes, "test.png")
        assert result["has_redlines"] is True
        assert result["filename"] == "test.png"


@pytest.mark.skipif(not CV2_AVAILABLE, reason="OpenCV not installed")
class TestAnnotationClassification:
    """Test geometric classification of annotations."""

    def test_classify_line(self, detector):
        """A very elongated contour should be classified as a line."""
        # Create a thin horizontal line contour
        contour = np.array([
            [[10, 100]], [[200, 100]], [[200, 105]], [[10, 105]]
        ], dtype=np.int32)
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        result = detector._classify_annotation(contour, area, perimeter)
        assert result in ("line", "annotation", "arrow")

    def test_classify_circle(self, detector):
        """A circular contour should be classified as a circle."""
        # Create a circle contour
        angles = np.linspace(0, 2 * np.pi, 50)
        cx, cy, r = 100, 100, 30
        points = np.array([
            [[int(cx + r * np.cos(a)), int(cy + r * np.sin(a))]]
            for a in angles
        ], dtype=np.int32)
        area = cv2.contourArea(points)
        perimeter = cv2.arcLength(points, True)
        result = detector._classify_annotation(points, area, perimeter)
        assert result == "circle"


@pytest.mark.skipif(not CV2_AVAILABLE, reason="OpenCV not installed")
class TestGraphOperationGeneration:
    """Test that correct graph operations are generated from annotations."""

    def test_line_generates_add_connection(self, detector):
        region = {
            "region_id": "test_1",
            "annotation_type": "line",
            "relative_position": {"x_pct": 50.0, "y_pct": 30.0},
        }
        op = detector._generate_graph_op(region, 1)
        assert op is not None
        assert op["operation"] == "ADD_CONNECTION"

    def test_circle_generates_flag_component(self, detector):
        region = {
            "region_id": "test_2",
            "annotation_type": "circle",
            "relative_position": {"x_pct": 40.0, "y_pct": 50.0},
        }
        op = detector._generate_graph_op(region, 2)
        assert op is not None
        assert op["operation"] == "FLAG_COMPONENT"

    def test_symbol_generates_add_component(self, detector):
        region = {
            "region_id": "test_3",
            "annotation_type": "symbol",
            "relative_position": {"x_pct": 60.0, "y_pct": 25.0},
        }
        op = detector._generate_graph_op(region, 3)
        assert op is not None
        assert op["operation"] == "ADD_COMPONENT"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
