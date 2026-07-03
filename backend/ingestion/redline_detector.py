"""
AXIOM — P&ID Redline Detector
Uses OpenCV to isolate red-pen annotations on P&ID drawings.
Implements the GNN-based P&ID Redline Vectorizer concept using
color-space thresholding and contour analysis.
"""

import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
import logging
import os

logger = logging.getLogger("axiom.redline")


class RedlineDetector:
    """
    Detects red-pen annotations on P&ID drawings using HSV color thresholding.
    Converts detected redline regions into structured graph modification operations.
    """

    # HSV range for red ink (two ranges because red wraps around 0 in HSV)
    RED_LOWER_1 = np.array([0, 70, 50])
    RED_UPPER_1 = np.array([10, 255, 255])
    RED_LOWER_2 = np.array([170, 70, 50])
    RED_UPPER_2 = np.array([180, 255, 255])

    # Minimum contour area to filter noise (in pixels)
    MIN_CONTOUR_AREA = 100

    def detect_redlines(self, image_path: str) -> Dict:
        """
        Detect red-pen annotations on a P&ID image.

        Args:
            image_path: Path to the P&ID image file

        Returns:
            Dict with detected redline regions and generated graph ops
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        return self._process_image(image, os.path.basename(image_path))

    def detect_redlines_from_bytes(self, image_bytes: bytes, filename: str) -> Dict:
        """Detect redlines from image bytes."""
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Could not decode image bytes")
        return self._process_image(image, filename)

    def _process_image(self, image: np.ndarray, filename: str) -> Dict:
        """Core processing pipeline for redline detection."""
        height, width = image.shape[:2]

        # Convert to HSV color space
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # Create red mask (union of two red ranges)
        mask1 = cv2.inRange(hsv, self.RED_LOWER_1, self.RED_UPPER_1)
        mask2 = cv2.inRange(hsv, self.RED_LOWER_2, self.RED_UPPER_2)
        red_mask = cv2.bitwise_or(mask1, mask2)

        # Morphological operations to clean noise
        kernel = np.ones((3, 3), np.uint8)
        red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_OPEN, kernel, iterations=1)

        # Find contours of red regions
        contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Filter by minimum area
        significant_contours = [c for c in contours if cv2.contourArea(c) >= self.MIN_CONTOUR_AREA]

        # Analyze detected regions
        redline_regions = []
        graph_operations = []

        for i, contour in enumerate(significant_contours):
            area = cv2.contourArea(contour)
            x, y, w, h = cv2.boundingRect(contour)
            perimeter = cv2.arcLength(contour, True)

            # Classify the annotation type based on shape analysis
            annotation_type = self._classify_annotation(contour, area, perimeter)

            region = {
                "region_id": f"redline_{i+1}",
                "bounding_box": {"x": int(x), "y": int(y), "width": int(w), "height": int(h)},
                "area_pixels": float(area),
                "perimeter": float(perimeter),
                "annotation_type": annotation_type,
                "relative_position": {
                    "x_pct": round(x / width * 100, 1),
                    "y_pct": round(y / height * 100, 1),
                },
            }
            redline_regions.append(region)

            # Generate graph modification operation
            graph_op = self._generate_graph_op(region, i + 1)
            if graph_op:
                graph_operations.append(graph_op)

        red_pixel_count = int(np.count_nonzero(red_mask))
        total_pixels = height * width

        result = {
            "filename": filename,
            "image_dimensions": {"width": width, "height": height},
            "red_pixel_ratio": round(red_pixel_count / total_pixels, 6),
            "contours_found": len(contours),
            "significant_regions": len(significant_contours),
            "redline_regions": redline_regions,
            "graph_operations": graph_operations,
            "has_redlines": len(significant_contours) > 0,
        }

        logger.info(
            f"Redline detection on {filename}: "
            f"{len(significant_contours)} significant regions found, "
            f"{red_pixel_count}/{total_pixels} red pixels"
        )

        return result

    def _classify_annotation(self, contour: np.ndarray, area: float,
                             perimeter: float) -> str:
        """
        Classify a red annotation based on geometric properties.

        Types:
        - line: elongated stroke (pipe addition/deletion)
        - circle: circled component (attention marker)
        - arrow: directional annotation (flow direction change)
        - text: large irregular region (handwritten note)
        - symbol: small compact region (new valve/instrument symbol)
        """
        if perimeter == 0:
            return "unknown"

        # Circularity = 4π × area / perimeter²
        circularity = 4 * np.pi * area / (perimeter * perimeter)

        # Aspect ratio from bounding rect
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = max(w, h) / (min(w, h) + 1e-6)

        # Solidity = contour area / convex hull area
        hull = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull)
        solidity = area / (hull_area + 1e-6)

        if circularity > 0.7 and aspect_ratio < 1.5:
            return "circle"
        elif aspect_ratio > 4.0 and solidity > 0.6:
            return "line"
        elif area > 5000 and solidity < 0.5:
            return "text"
        elif area < 2000 and circularity < 0.3:
            return "arrow"
        elif area < 3000 and solidity > 0.7:
            return "symbol"
        else:
            return "annotation"

    def _generate_graph_op(self, region: Dict, index: int) -> Optional[Dict]:
        """
        Generate a graph modification operation from a detected redline region.
        Maps annotation types to Knowledge Graph operations.
        """
        annotation_type = region["annotation_type"]

        if annotation_type == "line":
            return {
                "operation": "ADD_CONNECTION",
                "description": f"New pipe/line detected at position ({region['relative_position']['x_pct']}%, {region['relative_position']['y_pct']}%)",
                "suggested_action": "Review and confirm new piping connection",
                "region_id": region["region_id"],
                "confidence": 0.75,
            }
        elif annotation_type == "circle":
            return {
                "operation": "FLAG_COMPONENT",
                "description": f"Component circled for attention at ({region['relative_position']['x_pct']}%, {region['relative_position']['y_pct']}%)",
                "suggested_action": "Review circled component for modification or issue",
                "region_id": region["region_id"],
                "confidence": 0.80,
            }
        elif annotation_type == "symbol":
            return {
                "operation": "ADD_COMPONENT",
                "description": f"New instrument/valve symbol detected at ({region['relative_position']['x_pct']}%, {region['relative_position']['y_pct']}%)",
                "suggested_action": "Identify and add new component to graph",
                "region_id": region["region_id"],
                "confidence": 0.65,
            }
        elif annotation_type == "text":
            return {
                "operation": "ADD_NOTE",
                "description": f"Handwritten note detected at ({region['relative_position']['x_pct']}%, {region['relative_position']['y_pct']}%)",
                "suggested_action": "OCR and review handwritten annotation",
                "region_id": region["region_id"],
                "confidence": 0.60,
            }
        elif annotation_type == "arrow":
            return {
                "operation": "MODIFY_FLOW",
                "description": f"Flow direction annotation at ({region['relative_position']['x_pct']}%, {region['relative_position']['y_pct']}%)",
                "suggested_action": "Review flow direction change",
                "region_id": region["region_id"],
                "confidence": 0.70,
            }
        return None

    @staticmethod
    def create_test_image(output_path: str, width: int = 800, height: int = 600):
        """
        Create a synthetic test P&ID image with red annotations for testing.
        """
        image = np.ones((height, width, 3), dtype=np.uint8) * 255  # White background

        # Draw some black "piping" lines (original drawing)
        cv2.line(image, (100, 300), (700, 300), (0, 0, 0), 2)
        cv2.line(image, (300, 100), (300, 500), (0, 0, 0), 2)
        cv2.line(image, (500, 100), (500, 500), (0, 0, 0), 2)

        # Draw black circles (valves/instruments)
        cv2.circle(image, (300, 300), 20, (0, 0, 0), 2)
        cv2.circle(image, (500, 300), 20, (0, 0, 0), 2)

        # Draw pump symbol
        cv2.rectangle(image, (380, 270), (420, 330), (0, 0, 0), 2)

        # Add equipment labels in black
        cv2.putText(image, "12-P-101A", (350, 260), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
        cv2.putText(image, "12-V-102", (260, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)

        # === RED ANNOTATIONS (redlines) ===
        red_bgr = (0, 0, 255)  # BGR format

        # Red line: new bypass pipe
        cv2.line(image, (300, 200), (500, 200), red_bgr, 3)

        # Red circle: attention on valve
        cv2.circle(image, (300, 300), 35, red_bgr, 2)

        # Red arrow
        cv2.arrowedLine(image, (600, 250), (600, 350), red_bgr, 2, tipLength=0.3)

        # Red text annotation
        cv2.putText(image, "NEW BYPASS", (310, 190), cv2.FONT_HERSHEY_SIMPLEX, 0.5, red_bgr, 2)

        # Small red symbol (new valve)
        pts = np.array([[450, 180], [460, 170], [470, 180], [460, 190]], dtype=np.int32)
        cv2.fillPoly(image, [pts], red_bgr)

        cv2.imwrite(output_path, image)
        return output_path
