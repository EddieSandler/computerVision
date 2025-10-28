from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np
from loguru import logger

# Tunables
TM_THRESHOLD = 0.5                   # multi-scale TM acceptance
TM_SCALES = (0.8, 0.9, 1.0, 1.1, 1.2)
ORB_MIN_MATCHES = 8                  # relaxed from 12
RATIO_TEST = 0.8                     # relaxed from 0.75
RANSAC_REPROJ_THRESH = 5.0

def _grab_screen_rgb() -> Optional[np.ndarray]:
    try:
        import pyautogui
    except Exception:
        logger.warning("pyautogui not available; cannot capture screen.")
        return None
    return np.array(pyautogui.screenshot())

def locate_anchor_on_screen_orb(anchor_template_path: Path, debug: bool = False) -> Optional[Tuple[int, int]]:
    screen_rgb = _grab_screen_rgb()
    if screen_rgb is None:
        return None
    screen_gray = cv2.cvtColor(screen_rgb, cv2.COLOR_RGB2GRAY)

    templ_gray = cv2.imread(str(anchor_template_path), cv2.IMREAD_GRAYSCALE)
    if templ_gray is None:
        logger.error("Failed to read anchor template: {}", anchor_template_path)
        return None

    orb = cv2.ORB_create(nfeatures=3000, scaleFactor=1.2, nlevels=8, edgeThreshold=15, patchSize=31)
    kp1, des1 = orb.detectAndCompute(templ_gray, None)
    kp2, des2 = orb.detectAndCompute(screen_gray, None)
    if des1 is None or des2 is None or len(kp1) == 0 or len(kp2) == 0:
        logger.debug("ORB: insufficient keypoints/descriptors.")
        return None

    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    matches = bf.knnMatch(des1, des2, k=2)
    good = [m for m, n in matches if n is not None and m.distance < RATIO_TEST * n.distance]
    logger.debug("ORB: good matches = {}", len(good))
    if len(good) < ORB_MIN_MATCHES:
        return None

    src_pts = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    dst_pts = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, RANSAC_REPROJ_THRESH)
    if H is None:
        logger.debug("ORB: homography failed.")
        return None

    h, w = templ_gray.shape[:2]
    corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
    proj = cv2.perspectiveTransform(corners, H)
    tl = proj[0, 0]
    tl_int = (int(tl[0]), int(tl[1]))

    if debug:
        vis = screen_rgb.copy()
        proj_i = proj.astype(int)
        cv2.polylines(vis, [proj_i.reshape(-1, 2)], True, (0, 255, 0), 2)
        out = anchor_template_path.with_name("anchor_orb_debug.png")
        cv2.imwrite(str(out), cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
        logger.debug("Wrote {}", out)

    return tl_int

def locate_anchor_on_screen_tm_multiscale(anchor_template_path: Path, debug: bool = False,
                                          threshold: float = TM_THRESHOLD, scales=TM_SCALES) -> Optional[Tuple[int, int]]:
    screen_rgb = _grab_screen_rgb()
    if screen_rgb is None:
        return None
    screen_gray = cv2.cvtColor(screen_rgb, cv2.COLOR_RGB2GRAY)
    template_orig = cv2.imread(str(anchor_template_path), cv2.IMREAD_GRAYSCALE)
    if template_orig is None:
        logger.error("Failed to read anchor template: {}", anchor_template_path)
        return None

    best = (0.0, None, None)  # score, loc, (w,h)
    for s in scales:
        templ = cv2.resize(template_orig, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if min(templ.shape[:2]) < 12:
            continue
        res = cv2.matchTemplate(screen_gray, templ, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val > best[0]:
            best = (max_val, max_loc, templ.shape[::-1])  # (w,h)
    score, loc, wh = best
    logger.debug("TM-multiscale: best score = {:.3f}", score)
    if loc is None or score < threshold:
        return None

    if debug:
        w, h = wh
        vis = screen_rgb.copy()
        tl = loc
        br = (tl[0] + w, tl[1] + h)
        cv2.rectangle(vis, tl, br, (0, 255, 0), 2)
        out = anchor_template_path.with_name("anchor_tm_ms_debug.png")
        cv2.imwrite(str(out), cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
        logger.debug("Wrote {}", out)

    return loc

def locate_anchor_on_screen(anchor_template_path: Path, debug: bool = False) -> Optional[Tuple[int, int]]:
    pos = locate_anchor_on_screen_orb(anchor_template_path, debug=debug)
    if pos is not None:
        return pos
    pos = locate_anchor_on_screen_tm_multiscale(anchor_template_path, debug=debug)
    if pos is not None:
        return pos
    return None