from loguru import logger

try:
    import pyautogui
except Exception:
    pyautogui = None


def move_to(x: int, y: int, dry_run: bool = True):
    if dry_run or pyautogui is None:
        logger.info("[dry-run] Move to ({}, {})", x, y)
        return
    logger.info("[real] Move to ({}, {})", x, y)
    pyautogui.moveTo(x, y, duration=0.2)


def click(x: int, y: int, dry_run: bool = True):
    if dry_run or pyautogui is None:
        logger.info("[dry-run] Click at ({}, {})", x, y)
        return
    logger.info("[real] Clicking at ({}, {})", x, y)
    pyautogui.click(x, y)