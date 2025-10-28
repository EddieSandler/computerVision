#!/usr/bin/env python3
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import click
from lxml import etree
from loguru import logger


@dataclass
class PathPoint:
    name: str
    x: float
    y: float


def parse_svg_paths(svg_path: Path) -> List[PathPoint]:
    tree = etree.parse(str(svg_path))
    ns = {"svg": "http://www.w3.org/2000/svg"}
    points: List[PathPoint] = []
    for node in tree.xpath("//svg:path", namespaces=ns):
        name = (
            node.attrib.get("id")
            or node.attrib.get("{http://www.inkscape.org/namespaces/inkscape}label")
            or node.attrib.get("inkscape:label")
            or "unnamed"
        )
        d = node.attrib.get("d", "")
        m = re.search(r"[Mm]\s*([-\d.]+)[ ,]([-\d.]+)", d)
        if not m:
            logger.warning("No MoveTo (M) command found for path {}", name)
            continue
        x, y = float(m.group(1)), float(m.group(2))
        points.append(PathPoint(name=name, x=x, y=y))
    return points


def compute_offsets(points: List[PathPoint], anchor_name: str) -> Tuple[Dict[str, Tuple[float, float]], Tuple[float, float]]:
    anchor = next((p for p in points if p.name == anchor_name), None)
    if anchor is None:
        raise click.ClickException(f"Anchor path '{anchor_name}' not found in SVG.")
    offsets: Dict[str, Tuple[float, float]] = {}
    for p in points:
        if p.name == anchor_name:
            continue
        offsets[p.name] = (p.x - anchor.x, p.y - anchor.y)
    return offsets, (anchor.x, anchor.y)


def write_elements_py(out_path: Path, offsets: Dict[str, Tuple[float, float]]):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        f.write("from dataclasses import dataclass\n")
        f.write("from typing import Tuple, Dict\n\n\n")
        f.write("@dataclass\n")
        f.write("class Element:\n")
        f.write("    name: str\n")
        f.write("    offset: Tuple[float, float]\n\n\n")
        f.write("ELEMENTS: Dict[str, Element] = {\n")
        for name, (dx, dy) in offsets.items():
            safe = name.replace('\"', '\\\"')
            f.write(f"    \"{safe}\": Element(name=\"{safe}\", offset=({dx:.3f}, {dy:.3f})),\n")
        f.write("}\n")


@click.command()
@click.option("--paths", "svg_paths", type=click.Path(exists=True, path_type=Path), required=True, help="SVG with GIMP-exported paths.")
@click.option("--anchor", "anchor_name", type=str, required=True, help="Name of the grid_anchor path in SVG.")
@click.option("--out", "out_path", type=click.Path(path_type=Path), required=True, help="Output Python file for generated classes.")
def cli(svg_paths: Path, anchor_name: str, out_path: Path):
    logger.info("Parsing SVG: {}", svg_paths)
    points = parse_svg_paths(svg_paths)
    if not points:
        raise click.ClickException("No paths found in SVG.")
    logger.info("Found {} paths", len(points))
    offsets, anchor_xy = compute_offsets(points, anchor_name)
    logger.info("Computed offsets relative to '{}' at {}", anchor_name, anchor_xy)
    write_elements_py(out_path, offsets)
    logger.info("Wrote elements to {}", out_path)


if __name__ == "__main__":
    cli()