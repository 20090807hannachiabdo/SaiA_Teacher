"""
core/vision.py - Computer vision (OpenCV) for SaiA.
- Detects the cameras connected to the computer.
- Opens one or several cameras at the same time.
- Saves snapshots (JPEG) that are sent to the AI model as normal image attachments.
- Optional motion detection (frame differencing) drawn on the live preview.
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
from typing import Dict, List, Optional

try:
    import cv2
    CV_AVAILABLE = True
except Exception:  # opencv-python is optional: the app must still start without it
    cv2 = None
    CV_AVAILABLE = False

SNAPSHOT_DIR = os.path.join(tempfile.gettempdir(), "saia_snapshots")
MAX_PROBE = 6  # camera indexes 0..5 are checked


def _backend() -> int:
    return cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY


def list_cameras(max_probe: int = MAX_PROBE) -> List[int]:
    """Returns the indexes of cameras that can deliver a frame."""
    if not CV_AVAILABLE:
        return []
    found = []
    for idx in range(max_probe):
        cap = cv2.VideoCapture(idx, _backend())
        try:
            if cap.isOpened():
                ok, _ = cap.read()
                if ok:
                    found.append(idx)
        finally:
            cap.release()
    return found


class Camera:
    """One camera read by a background thread, so the UI always gets the latest frame."""

    def __init__(self, index: int):
        self.index = index
        self._cap = None
        self._frame = None
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.error = ""

    def start(self) -> bool:
        if self._running:
            return True
        cap = cv2.VideoCapture(self.index, _backend())
        if not cap.isOpened():
            cap.release()
            self.error = f"Camera {self.index} could not be opened."
            return False
        self._cap = cap
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return True

    def _loop(self) -> None:
        while self._running:
            ok, frame = self._cap.read()
            if ok:
                with self._lock:
                    self._frame = frame
            else:
                time.sleep(0.05)

    def frame(self):
        with self._lock:
            return None if self._frame is None else self._frame.copy()

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.5)
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._frame = None


class MotionDetector:
    """Very small frame-differencing detector: returns the frame with boxes around moving areas."""

    def __init__(self):
        self._prev = None

    def process(self, frame):
        gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (21, 21), 0)
        if self._prev is None:
            self._prev = gray
            return frame, False
        diff = cv2.threshold(cv2.absdiff(self._prev, gray), 25, 255, cv2.THRESH_BINARY)[1]
        diff = cv2.dilate(diff, None, iterations=2)
        contours, _ = cv2.findContours(diff, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        moved = False
        for c in contours:
            if cv2.contourArea(c) < 1500:
                continue
            moved = True
            x, y, w, h = cv2.boundingRect(c)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (80, 200, 120), 2)
        self._prev = gray
        return frame, moved


class CameraHub:
    """Keeps the opened cameras and saves snapshots for the AI."""

    def __init__(self):
        self.cameras: Dict[int, Camera] = {}

    def open(self, index: int) -> bool:
        if index in self.cameras:
            return True
        cam = Camera(index)
        if cam.start():
            self.cameras[index] = cam
            return True
        return False

    def close(self, index: int) -> None:
        cam = self.cameras.pop(index, None)
        if cam:
            cam.stop()

    def close_all(self) -> None:
        for idx in list(self.cameras):
            self.close(idx)

    def get_frame(self, index: int):
        cam = self.cameras.get(index)
        return cam.frame() if cam else None

    def snapshot(self, index: int, max_side: int = 1280) -> Optional[str]:
        """Saves the current frame of one camera as JPEG and returns its path (opens the camera if needed)."""
        opened_here = index not in self.cameras
        if opened_here and not self.open(index):
            return None
        frame = None
        for _ in range(25):  # wait up to ~2.5 s for the first frame
            frame = self.get_frame(index)
            if frame is not None:
                break
            time.sleep(0.1)
        if opened_here:
            self.close(index)
        if frame is None:
            return None
        h, w = frame.shape[:2]
        scale = max_side / max(h, w)
        if scale < 1:
            frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
        os.makedirs(SNAPSHOT_DIR, exist_ok=True)
        path = os.path.join(SNAPSHOT_DIR, f"cam{index}_{time.strftime('%Y%m%d_%H%M%S')}.jpg")
        cv2.imwrite(path, frame, [cv2.IMWRITE_JPEG_QUALITY, 88])
        return path

    def snapshot_many(self, indexes: List[int]) -> List[str]:
        return [p for p in (self.snapshot(i) for i in indexes) if p]


HUB = CameraHub()
