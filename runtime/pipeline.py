from dataclasses import dataclass
from typing import Callable, List, Any
from loguru import logger


@dataclass
class PipelineContext:
    dry_run: bool = True
    debug: bool = False
    anchor_pos: tuple[int, int] | None = None


class Pipeline:
    def __init__(self, context: PipelineContext):
        self.ctx = context

    def run(self, steps: List[Callable[..., Any]]):
        for i, step in enumerate(steps, 1):
            logger.info("Step {}/{}: {}", i, len(steps), getattr(step, "__name__", str(step)))
            step(self.ctx)