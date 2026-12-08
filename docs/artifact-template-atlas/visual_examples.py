"""Render the atlas's original diagrams and panel layouts with an offline ink palette."""
from xml.etree import ElementTree as ET

SVG = "{http://www.w3.org/2000/svg}"
ET.register_namespace("", SVG[1:-1])

PALETTES = {
    "sequence": ("#102d3b", "#234951", "#b8efd7", "#a7d3eb"),
    "comparison": ("#30243d", "#503b58", "#f6cea9", "#ead0fa"),
    "structure": ("#152f2b", "#24473d", "#d7ef98", "#a8dfd5"),
    "metrics": ("#172945", "#253d5d", "#fcc479", "#b8d5fa"),
    "comic": ("#2d2437", "#6f5371", "#ffe1a8", "#f2cde4"),
}

def render_visual(sample):
    route = sample["route"]
    if not sample["html"].startswith("<svg"):
        return sample["html"]
    name = route.split("/")[-1]
    if route.startswith("comic/") or name == "comic-strip":
        family = "comic"
    elif name in {"binary-comparison","comparison-matrix","venn-diagram"}:
        family = "comparison"
    elif name in {"dashboard","periodic-table","dense-modules","bento-grid","funnel"}:
        family = "metrics"
    elif name in {"linear-progression","winding-roadmap","circular-flow","bridge","story-mountain"}:
        family = "sequence"
    else:
        family = "structure"
    bg, surface, accent, line = PALETTES[family]
    svg = ET.fromstring(sample["html"])
    _, _, width, height = svg.get("viewBox").split()
    svg.set("viewBox", f"-8 -8 {float(width)+16:g} {float(height)+16:g}")
    svg.set("style", "display:block;width:100%;height:auto;margin:auto")
    svg.insert(0, ET.Element(SVG+"rect", x="-8",y="-8",width=str(float(width)+16),
                            height=str(float(height)+16),rx="11", fill=bg))
    if family == "comic":
        fill_comic_panels(svg, bg, line)
    for item in list(svg)[1:]:
        fill = item.get("fill")
        if item.tag == SVG+"text":
            item.set("fill", "#fff7eb" if family == "comic" else "#f4fbff")
            item.set("font-family", "Pretendard,system-ui,sans-serif")
        elif fill == "currentColor" or (fill and fill.startswith("var(")):
            item.set("fill", accent if fill.startswith("var(") else surface)
            item.set("fill-opacity", ".33" if fill.startswith("var(") else ".9")
        if item.get("stroke") == "currentColor" or item.get("stroke", "").startswith("var("):
            item.set("stroke", line)
            item.set("stroke-opacity", ".7")
    if family == "comic":
        add_caption_backing(svg, bg)
    return ET.tostring(svg, encoding="unicode")

def fill_comic_panels(svg, ink, line):
    """Draw a setting and actor behind each original beat marker."""
    palette = ("#795c78", "#4b6679", "#426663", "#76556d")
    index = 0
    for panel in list(svg)[1:]:
        if panel.tag != SVG+"rect" or float(panel.get("height", "0")) < 30:
            continue
        x, y, w, h = (float(panel.get(key)) for key in ("x","y","width","height"))
        panel.set("fill", palette[index % len(palette)])
        panel.set("fill-opacity", "1")
        panel.set("rx", "4")
        beat = ET.Element(SVG+"svg", x=str(x+2),y=str(y+2),width=str(w-4),height=str(h-4),
                          viewBox="0 0 100 60",preserveAspectRatio="none")
        ET.SubElement(beat, SVG+"path", d="M0 51L100 34v26H0z",fill=ink,opacity=".54")
        if index % 3 == 0:
            ET.SubElement(beat, SVG+"path", d="M7 41V9h26v32m-26-20h26M7 31h26m-18-10V12m8 9V12m4 19v-8m-13 8v-8",
                          stroke=line,fill="none",opacity=".55")
        elif index % 3 == 1:
            ET.SubElement(beat, SVG+"path", d="M62 19h29v22H62z M66 25h18m-18 5h12m-24 11h43",
                          stroke=line,fill="none",opacity=".65")
        else:
            ET.SubElement(beat, SVG+"path", d="M73 15l7-6m0 13h12m-22 3-6 8",stroke=line,fill="none",opacity=".65")
        px = (24, 71, 26, 75)[index % 4]
        ET.SubElement(beat, SVG+"circle", cx=str(px),cy="32",r="6",fill="#ffd6a0")
        ET.SubElement(beat, SVG+"path", d=f"M{px-10} 51q0-14 10-14t10 14",fill="#9bd5c7")
        svg.insert(list(svg).index(panel)+1,beat)
        index += 1


def add_caption_backing(svg, ink):
    for label in list(svg.findall(SVG+"text")):
        if label.get("text-anchor") != "middle":
            continue
        x,y = (float(label.get(key)) for key in ("x","y"))
        text = label.text or ""
        font = min(11, float(label.get("font-size", "11")))
        label.set("font-size", str(font))
        label.set("font-weight", "650")
        width = font*(len(text)+1)
        box = ET.Element(SVG+"rect", x=str(x-width/2), y=str(y-7),width=str(width),
                         height="14",rx="4",fill=ink)
        svg.insert(list(svg).index(label),box)
