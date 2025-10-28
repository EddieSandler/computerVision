from typing import Tuple


def transform_point(anchor_screen_xy: Tuple[int, int], element_offset_xy: Tuple[float, float]) -> Tuple[int, int]:
    ax, ay = anchor_screen_xy
    dx, dy = element_offset_xy
    return int(ax + dx), int(ay + dy)