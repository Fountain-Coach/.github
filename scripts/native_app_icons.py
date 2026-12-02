#!/usr/bin/env python3
"""Generate and validate the FCIS flat Apple app-icon asset-catalog profile."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "branding/apple"
CATALOGS = ("MacIcons.xcassets", "PadIcons.xcassets")
INFO = {"author": "xcode", "version": 1}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def png(path, opaque=False):
    """Check PNG framing, CRCs, dimensions and the flat opaque RGB profile."""
    raw = path.read_bytes()
    require(raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) <= 64 * 1024 * 1024, "invalid PNG: " + path.name)
    i = 8
    types = []
    header = None
    while i + 12 <= len(raw):
        size = struct.unpack_from(">I", raw, i)[0]
        end = i + 12 + size
        require(end <= len(raw), "truncated PNG: " + path.name)
        kind = raw[i+4:i+8]
        data = raw[i+8:i+8+size]
        require(zlib.crc32(kind + data) == struct.unpack_from(">I", raw, end-4)[0], "PNG CRC mismatch: " + path.name)
        types.append(kind)
        if kind == b"IHDR":
            require(len(data) == 13 and header is None, "invalid PNG header")
            header = struct.unpack(">IIBBBBB", data)
        i = end
        if kind == b"IEND":
            break
    require(header is not None and types[0] == b"IHDR" and types[-1] == b"IEND" and b"IDAT" in types and i == len(raw), "incomplete PNG: " + path.name)
    w, h, depth, color, compression, filtering, interlace = header
    require(0 < w <= 8192 and 0 < h <= 8192 and compression == 0 and filtering == 0 and interlace in (0,1), "invalid PNG dimensions/format")
    require(b"acTL" not in types, "animated PNG not supported")
    if opaque:
        require(depth == 8 and color == 2 and b"tRNS" not in types, "expected opaque 8-bit RGB PNG: " + path.name)
    return w, h


def layouts():
    return {
        CATALOGS[0]: [{"filename": f"AppIcon-{n}@{scale}x.png", "idiom": "mac", "scale": f"{scale}x", "size": f"{n}x{n}"} for n in (16,32,128,256,512) for scale in (1,2)],
        CATALOGS[1]: [{"filename":"AppIcon-1024.png","idiom":"universal","platform":"ios","size":"1024x1024"}],
    }


def expected_files():
    names = {"logo.png"}
    for cat, entries in layouts().items():
        names.update({cat + "/Contents.json", cat + "/AppIcon.appiconset/Contents.json"})
        names.update(cat + "/AppIcon.appiconset/" + e["filename"] for e in entries)
    return sorted(names)


def manifest(pack, background):
    require(re.fullmatch(r"#[0-9A-Fa-f]{6}", background) is not None, "background must be #RRGGBB")
    return {"schemaVersion":1, "profile":"apple-flat-app-icon-v1", "background":background.lower(),
            "files": {name:sha(pack/name) for name in expected_files()}}


def verify(pack):
    pack = Path(pack)
    names = set(expected_files())
    actual = set()
    for path in pack.rglob("*"):
        require(not path.is_symlink(), "symlink in icon pack")
        if path.is_file():
            actual.add(path.relative_to(pack).as_posix())
    require(actual == names | {"brand.json"}, "unexpected or missing files in icon pack")
    v = json.loads((pack/"brand.json").read_text())
    require(v == manifest(pack, v["background"]), "brand manifest or file digest mismatch")
    w,h = png(pack/"logo.png")
    require(w == h, "source logo must be square")
    count = 0
    for cat, entries in layouts().items():
        require(json.loads((pack/cat/"Contents.json").read_text()) == {"info":INFO}, "catalog metadata mismatch")
        folder = pack/cat/"AppIcon.appiconset"
        require(json.loads((folder/"Contents.json").read_text()) == {"images":entries, "info":INFO}, "AppIcon slots mismatch")
        for entry in entries:
            size = int(entry["size"].split("x")[0]) * int(entry.get("scale","1x")[0])
            require(png(folder/entry["filename"], opaque=True) == (size,size), "incorrect icon size: " + entry["filename"])
            count += 1
    return count


def generate(logo, output, background):
    logo, output = Path(logo), Path(output)
    require(not output.exists() and not output.is_symlink(), "choose a new output directory")
    w,h = png(logo)
    require(w == h, "source logo must be square")
    require(re.fullmatch(r"#[0-9A-Fa-f]{6}",background) is not None,"background must be #RRGGBB")
    tool = shutil.which("magick") or shutil.which("convert")
    require(tool is not None,"install ImageMagick")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".fcis-brand-",dir=output.parent) as temp:
        pack = Path(temp)/"pack"
        pack.mkdir()
        shutil.copyfile(logo, pack/"logo.png")
        for cat, entries in layouts().items():
            folder = pack/cat/"AppIcon.appiconset"
            folder.mkdir(parents=True)
            write_json(pack/cat/"Contents.json", {"info":INFO})
            write_json(folder/"Contents.json", {"images":entries,"info":INFO})
        master = pack/CATALOGS[1]/"AppIcon.appiconset/AppIcon-1024.png"
        subprocess.run([tool,str(pack/"logo.png"),"-background",background,"-alpha","remove","-alpha","off",
                        "-filter","Lanczos","-resize","1024x1024","-colorspace","sRGB","-type","TrueColor","-strip","PNG24:"+str(master)],check=True)
        for e in layouts()[CATALOGS[0]]:
            n = int(e["size"].split("x")[0])*int(e["scale"][0])
            dest = pack/CATALOGS[0]/"AppIcon.appiconset"/e["filename"]
            subprocess.run([tool,str(master),"-filter","Lanczos","-resize",f"{n}x{n}","-strip","PNG24:"+str(dest)],check=True)
        write_json(pack/"brand.json",manifest(pack,background))
        count = verify(pack)
        require(not output.exists() and not output.is_symlink(),"output appeared during generation")
        pack.rename(output)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    v = sub.add_parser("verify")
    v.add_argument("pack",type=Path,nargs="?",default=REFERENCE)
    g = sub.add_parser("generate")
    g.add_argument("--logo",type=Path,required=True)
    g.add_argument("--output",type=Path,required=True)
    g.add_argument("--background",default="#ffffff")
    args = parser.parse_args()
    try:
        count = verify(args.pack) if args.action == "verify" else generate(args.logo,args.output,args.background)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as e:
        sys.exit("FCIS ICON REFUSED: " + str(e))
    print(f"FCIS ICON ASSET PASS: {count} slots; not native build, visual or App Store acceptance")


if __name__ == "__main__":
    main()
