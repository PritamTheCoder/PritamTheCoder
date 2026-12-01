"""Re-compose the generated 3D contribution SVGs.

Crops the canvas, moves the radar chart bottom-left, drops the donut and the
stats footer (keeping only the date range), and injects the tech dock built
by scripts/build_assets.py into the open top-right corner. Idempotent.
"""

import os
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE_DIR = os.path.join(ROOT, "profile-3d-contrib")
ASSETS = os.path.join(ROOT, "assets")

TARGETS = {
    "pritam-dark.svg": os.path.join(ASSETS, "dock-dark.xml"),
    "pritam-light.svg": os.path.join(ASSETS, "dock-light.xml"),
}


def tag(el):
    return el.tag.replace(f"{{{SVG_NS}}}", "")


def patch(svg_path, dock_path):
    if not os.path.exists(svg_path):
        print(f"skip: {svg_path} not found")
        return
    tree = ET.parse(svg_path)
    root = tree.getroot()

    root.attrib.update(width="1280", height="735", viewBox="0 115 1280 735")
    for child in root:
        if tag(child) == "rect" and "fill-bg" in child.attrib.get("class", ""):
            child.attrib.update(x="0", y="115", width="1280", height="735", fill="none")

    radar = donut = footer = date_text = old_dock = None
    for child in list(root):
        trans = child.attrib.get("transform", "")
        if child.attrib.get("id") == "tech-stack-dock":
            old_dock = child
            continue
        if tag(child) != "g":
            continue
        if "980" in trans or "210, 640" in trans:
            radar = child
        elif "520" in trans:
            donut = child
        else:
            for sub in child.iter():
                if tag(sub) == "text" and sub.text and (" / " in sub.text or sub.text.startswith("20")):
                    date_text, footer = sub, child
                    break

    if radar is not None:
        radar.attrib["transform"] = "translate(210, 640)"
    if donut is not None:
        root.remove(donut)
    if footer is not None and date_text is not None:
        root.remove(footer)
        date_text.attrib.update({
            "x": "1260", "y": "830", "dominant-baseline": "auto",
            "text-anchor": "end", "class": "fill-weak",
        })
        g = ET.Element(f"{{{SVG_NS}}}g")
        g.append(date_text)
        root.append(g)

    if old_dock is not None:
        root.remove(old_dock)
    with open(dock_path, encoding="utf-8") as f:
        root.append(ET.fromstring(f.read().strip()))

    tree.write(svg_path, encoding="utf-8", xml_declaration=False)
    print(f"patched {os.path.basename(svg_path)}")


if __name__ == "__main__":
    for name, dock in TARGETS.items():
        patch(os.path.join(PROFILE_DIR, name), dock)
