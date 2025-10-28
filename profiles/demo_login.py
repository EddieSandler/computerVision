from pathlib import Path
import os
from loguru import logger

from actions.mouse import click, move_to
from cv.anchor import locate_anchor_on_screen
from cv.match import transform_point
from generated_classes.elements import ELEMENTS


def wait_for_anchor(ctx) -> None:
    anchor_path = Path(getattr(ctx, "anchor_path", "templates/anchor.png"))
    pos = locate_anchor_on_screen(anchor_path, debug=ctx.debug)
    if pos is None:
        raise RuntimeError("grid_anchor not found on screen")
    ctx.anchor_pos = pos
    logger.info("Anchor located at: {}", pos)


def maybe_click_element(ctx) -> None:
    # Pick element name from CLI-provided ctx.element_name or env var ELEMENT_NAME
    element_name = getattr(ctx, "element_name", None) or os.getenv("ELEMENT_NAME")
    logger.info("Available elements: {}", list(ELEMENTS.keys()))
    if not element_name:
        logger.info("No element specified. Skipping click.")
        return
    if element_name not in ELEMENTS:
        raise KeyError(f"Element '{element_name}' not found in ELEMENTS.")
    el = ELEMENTS[element_name]
    x, y = transform_point(ctx.anchor_pos, el.offset)
    logger.info("Clicking '{}' at {}", element_name, (x, y))
    move_to(x, y, dry_run=ctx.dry_run)
    click(x, y, dry_run=ctx.dry_run)


def get_steps():
    return [wait_for_anchor, maybe_click_element]