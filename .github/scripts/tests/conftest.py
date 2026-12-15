"""Test setup: make .github/scripts importable and share SVG assertions."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_X_ATTR = re.compile(r'\b(?:x|cx|x1|x2)="(-?[\d.]+)"')
_POINTS = re.compile(r'points="([^"]*)"')
_PATH_D = re.compile(r'\bd="([^"]*)"')
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def assert_inside(svg: str, width: float) -> None:
    """Fail if any x-coordinate in the SVG exceeds width - 4."""
    limit = width - 4
    xs = [float(v) for v in _X_ATTR.findall(svg)]
    for pts in _POINTS.findall(svg):
        nums = [float(n) for n in _NUM.findall(pts)]
        xs += nums[0::2]
    for d in _PATH_D.findall(svg):
        # absolute path commands only: numbers alternate x, y
        nums = [float(n) for n in _NUM.findall(d)]
        xs += nums[0::2]
    too_far = [x for x in xs if x > limit]
    assert not too_far, f"x beyond {limit}: {too_far[:5]}"
