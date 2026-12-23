"""Export fab files for every board, ready to upload to JLCPCB.

    python hardware/export_fab.py [out_dir] [board ...]

Writes to out_dir (default hardware/fab/), for every board or only the ones named:

- <board>-<tag>-gerbers.zip  Gerbers and drill files
- <board>-<tag>-bom.csv and <board>-<tag>-cpl.csv  for JLCPCB assembly of the assembled boards

<tag> is the board's revision and the export's version from TAGS below (Tiam's rule: every exported file carries a
version number). Bump the version in TAGS on each new export of a board. 4-layer boards (the hub) get their inner
copper layers too.

Each zip holds the copper, mask, paste, silkscreen and outline Gerbers plus
Excellon drill files (plated and non-plated holes separate, mm), set up the
way JLCPCB's KiCad guide asks: Protel extensions, no X2 or netlist
attributes, and no drill maps or job file, which can stop JLC's quote page
from reading the board size and layers. Zones are plotted as saved, so refill them in KiCad (B) and save before
exporting after any board change.

The BOM takes every part with an LCSC or MPN field (the MPN alone means JLC has
to source it globally). Parts with neither aren't assembled: the key switches,
stabilizers and test pads. The hot-swap sockets are on the
switch footprints, which sit on the front with their pads on the back, so the
CPL moves them to the bottom layer at the socket's own centre.

Set KICAD_CLI if kicad-cli isn't at the default Windows install path.
"""

import csv
import math
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
BOARDS = ["Dachshund70", "Dachshund70-USB", "Dachshund70-Dongle", "Dachshund70-Plate", "Dachshund70-Encoder",
          "Dachshund70-Screen", "Dachshund70-Wired", "Dachshund70-Hub", "Dachshund70-Wired-Plate",
          "Dachshund70-Wired-Plate-FR4", "Dachshund70-EPD", "Dachshund100", "Dachshund100-USB"]
ASSEMBLED = ["Dachshund70", "Dachshund70-USB", "Dachshund70-Dongle", "Dachshund70-Screen",
             "Dachshund70-Wired", "Dachshund70-Hub", "Dachshund70-EPD", "Dachshund100", "Dachshund100-USB"]
# Kailh socket centre relative to the switch footprint's origin (midpoint of its two pads), KiCad axes.
SOCKET_FOOTPRINT = "SW_Hotswap_Kailh_MX"
SOCKET_OFFSET = (-0.6215, -3.81)
# Where JLCPCB's part models sit differently from KiCad's footprints: (dx, dy, turn), the offset in the
# footprint's own KiCad axes (mm, unrotated) and the extra turn in degrees. Read off JLCPCB's placement preview
# on 2026-12-22 with top-side parts; the offsets are the centre of the footprint's pads.
JLC_PLACEMENT = {
    "SOT-23-5": (0, 0, 270),
    "SOT-23-6": (0, 0, 270),
    "QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm": (0, 0, 270),
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": (0, -1.46, 0),
    "USB_A_Receptacle_JingExtension_905-761A2022S10206_C2763019": (0, -5.05, 0),
}
# Bottom-side parts: JLCPCB counts the angle the other way round from KiCad, so it wants 180 minus KiCad's angle
# (90 and 270 stay, 0 and 180 swap), plus the turn of its part model here, by LCSC number (one footprint can need
# different turns for different parts). Worked out from the preview of the wired mainboard (rev 3.3 and rev 3.4,
# 2026-12-22). Polarised parts and the hot-swap sockets still need a look in the preview on every board.
JLC_TURN_BOTTOM = {
    "C179171": 270,     # W25Q64JVSSIQ flash
    "C97521": 270,      # W25Q128JVSIQ flash
    "C82942": 270,      # ME6211C33M5G-N regulator
    "C42411119": 180,   # Abracon AOTA-B201610S3R3-101-T inductor, marked end at pad 1
    "C5378731": 180,    # SK6812MINI-EA LED
}


def bottom_angle(rot, lcsc):
    """JLCPCB's angle for a part on the bottom, from KiCad's."""
    return 180 - rot + JLC_TURN_BOTTOM.get(lcsc, 0)


LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
# Revision and export version in the output names. Boards not listed get no tag.
TAGS = {"Dachshund70-Wired": "rev3.4-v02", "Dachshund70-Hub": "rev1.4-v03", "Dachshund70-EPD": "rev1.5-v01",
        "Dachshund70-Encoder": "rev5.5-v01", "Dachshund70-Wired-Plate": "v06",
        "Dachshund70-Wired-Plate-FR4": "v13",
        "Dachshund100": "rev1.0-v01", "Dachshund100-USB": "rev1.0-v01"}


def stem(name):
    return f"{name}-{TAGS[name]}" if name in TAGS else name


def layers(board):
    # Inner copper layers the board actually uses (the hub is 4-layer).
    text = open(board, encoding="utf-8").read(200000)
    inner = [f"In{i}.Cu" for i in range(1, 31) if f'"In{i}.Cu" signal' in text or f'"In{i}.Cu" power' in text
             or f'"In{i}.Cu" mixed' in text]
    return ",".join(["F.Cu", *inner, "B.Cu"]) + LAYERS[len("F.Cu,B.Cu"):]


def run(*args):
    r = subprocess.run([KICAD_CLI, *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"kicad-cli {' '.join(args)} failed:\n{r.stdout}{r.stderr}")


def has_holes(drl):
    # The plate has no drilled holes; leave out its empty drill files.
    with open(drl, encoding="utf-8") as f:
        return any(line[0] == "T" and line[1:2].isdigit() for line in f if line)


def export(name, out_dir):
    board = os.path.join(HERE, name, f"{name}.kicad_pcb")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = tmp + os.sep
        run("pcb", "export", "gerbers", "--layers", layers(board), "--subtract-soldermask", "--no-x2",
            "--no-netlist", "-o", tmp, board)
        run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm",
            "--excellon-zeros-format", "decimal", "--excellon-oval-format", "alternate",
            "--excellon-separate-th", "-o", tmp, board)
        out = os.path.join(out_dir, f"{stem(name)}-gerbers.zip")
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(os.listdir(tmp)):
                if f.endswith(".gbrjob") or (f.endswith(".drl") and not has_holes(os.path.join(tmp, f))):
                    continue
                z.write(os.path.join(tmp, f), f)
        print(f"{os.path.relpath(out)}: {len(z.namelist())} files")


def assembly(name, out_dir):
    sch = os.path.join(HERE, name, f"{name}.kicad_sch")
    board = os.path.join(HERE, name, f"{name}.kicad_pcb")
    with tempfile.TemporaryDirectory() as tmp:
        bom_raw = os.path.join(tmp, "bom.csv")
        pos_raw = os.path.join(tmp, "pos.csv")
        run("sch", "export", "bom", "--fields", "Reference,Value,Footprint,LCSC,MPN",
            "--labels", "Reference,Value,Footprint,LCSC,MPN", "--group-by", "LCSC,MPN,Footprint",
            "--ref-range-delimiter", "", "-o", bom_raw, sch)
        run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", pos_raw, board)
        bom = list(csv.DictReader(open(bom_raw, encoding="utf-8")))
        pos = {r["Ref"]: r for r in csv.DictReader(open(pos_raw, encoding="utf-8"))}

    placed, skipped, lcsc_of = [], [], {}
    with open(os.path.join(out_dir, f"{stem(name)}-bom.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        # One row per part number: the hot-swap sockets sit on switch footprints of several sizes, and JLC's
        # BOM check wants each LCSC number once.
        rows = {}
        for r in bom:
            refs = r["Reference"].split(",")
            if not (r["LCSC"] or r["MPN"]):
                skipped += refs
                continue
            key = r["LCSC"] or r["MPN"]
            if key in rows:
                rows[key][1] += refs
            else:
                rows[key] = [r["MPN"] or r["Value"], refs, r["Footprint"].split(":")[-1], r["LCSC"]]
            placed += refs
            lcsc_of.update(dict.fromkeys(refs, r["LCSC"]))
        for comment, refs, fp, lcsc in rows.values():
            w.writerow([comment, ",".join(refs), fp, lcsc])

    with open(os.path.join(out_dir, f"{stem(name)}-cpl.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref in placed:
            p = pos[ref]
            x, y, rot, side = float(p["PosX"]), float(p["PosY"]), float(p["Rot"]), p["Side"]
            if SOCKET_FOOTPRINT in p["Package"]:
                if rot % 360:
                    raise SystemExit(f"{ref}: rotated socket ({rot}); add the rotated offset")
                # The pos file's Y axis points up, KiCad's down.
                x, y, side = x + SOCKET_OFFSET[0], y - SOCKET_OFFSET[1], "bottom"
                rot = bottom_angle(rot, lcsc_of[ref])
            elif side == "bottom":
                rot = bottom_angle(rot, lcsc_of[ref])
            elif p["Package"] in JLC_PLACEMENT:
                dx, dy, turn = JLC_PLACEMENT[p["Package"]]
                a = math.radians(rot)
                x += dx * math.cos(a) + dy * math.sin(a)
                y -= dy * math.cos(a) - dx * math.sin(a)
                rot += turn
            w.writerow([ref, f"{x:.4f}", f"{y:.4f}", "Bottom" if side == "bottom" else "Top", f"{rot % 360:g}"])
    print(f"{name}: BOM and CPL for {len(placed)} parts; not assembled: {', '.join(skipped) or 'none'}")


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fab")
    os.makedirs(out_dir, exist_ok=True)
    only = sys.argv[2:]
    for name in BOARDS:
        if not only or name in only:
            export(name, out_dir)
    for name in ASSEMBLED:
        if not only or name in only:
            assembly(name, out_dir)


if __name__ == "__main__":
    main()
