from loguru import logger

try:
    import pyautogui
except Exception:
    pyautogui = None


def type_text(text: str, dry_run: bool = True):
    if dry_run or pyautogui is None:
        logger.info("[dry-run] Type: {}", text)
        return
    pyautogui.typewrite(text, interval=0.02)