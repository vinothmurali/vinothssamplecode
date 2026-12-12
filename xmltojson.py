"""Convert an XML payload to JSON.

Usage:
    python xmltojson.py [input.xml] [output.json]

If no input is given, the XML payload is read from standard input.
If no input or output is given, the JSON is written to standard output. When an input
file is given without an output path, the JSON is written to a folder named with today's
date (e.g. 2026-12-11), using a filename derived from the input name.

Examples:
    # Convert a file and print JSON to stdout
    python xmltojson.py order.xml

    # Pipe an XML document in via stdin
    echo '<order><id>42</id></order>' | python xmltojson.py

    # Read from a file and write JSON to another file
    python xmltojson.py order.xml order.json

    # Save into today's date folder (output derived from the input name)
    python xmltojson.py camt029

    # Save into a custom base directory with today's date folder nested inside it
    python xmltojson.py camt029 --output-dir C:\\xmltojsonoutput
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import xml.etree.ElementTree as ET


def _clean_name(name):
    """Turn an XML element/attribute name into a valid JSON key."""
    if name.startswith("{") and "}" in name:
        name = name.split("}", 1)[1]
    return "".join(c.lower() for c in name if c.isalnum() or c == "_")


def _coerce_scalar(text):
    lowered = text.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text


def _to_json(element):
    children = list(element)

    if not children:
        text = (element.text or "").strip()
        attrs = dict(element.attrib)
        if text and attrs:
            return {"value": _coerce_scalar(text), **attrs}
        if text:
            return _coerce_scalar(text)
        return attrs

    unique_tags = {c.tag for c in children}
    same_tag = len(unique_tags) == 1 and all(c.tag == children[0].tag for c in children)

    if same_tag:
        return [_to_json(child) for child in children] if len(children) > 1 else _to_json(children[0])

    result = dict(element.attrib)
    for child in children:
        key = _clean_name(child.tag)
        value = _to_json(child)
        if isinstance(value, dict):
            merged = {**child.attrib, **value}
            result[key] = merged
        else:
            result[key] = value
    return result


def convert_xml_to_json(xml_text):
    root = ET.fromstring(xml_text)
    return _to_json(root)


def _derive_output_name(input_path):
    """Derive an output filename from the input path, dropping any .xml extension.

    Returns a bare filename (e.g. 'camt029.json'). Falls back to 'output' when no
    usable name is available.
    """
    base = os.path.basename(input_path)
    if base.lower().endswith(".xml"):
        base = base[: -len(".xml")]
    return f"{base}.json"


def _resolve_output_dir(input_path=None, output_dir=None):
    """Return the full path where output should be written.

    Prefers a folder named with today's date (e.g. '2026-12-11'). When an explicit
    base directory is provided (via --output-dir), the dated folder is nested inside
    it, e.g. C:\\xmltojsonoutput\\2026-12-11. When no input path is available, uses a
    timestamped name so runs stay unique. If the dated folder cannot be created for any
    reason, returns None to trigger stdout fallback.
    """
    try:
        date_folder = datetime.datetime.now().strftime("%Y-%m-%d")
        if output_dir:
            base = os.path.abspath(output_dir)
            output_path = os.path.join(base, date_folder, _derive_output_name(input_path))
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            return output_path
        if input_path:
            output_path = os.path.join(date_folder, _derive_output_name(input_path))
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            return output_path
        timestamped = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        output_path = os.path.join(date_folder, f"{timestamped}.json")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        return output_path
    except Exception:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert an XML payload to JSON.")
    parser.add_argument("input", nargs="?", help="Path to the input XML file (reads stdin if omitted).")
    parser.add_argument("output", nargs="?", help="Path to write JSON output (prints stdout if omitted).")
    parser.add_argument("--indent", type=int, default=2, help="Indentation width for pretty-printed JSON.")
    parser.add_argument(
        "--output-dir",
        dest="output_dir",
        metavar="DIR",
        help="Base directory for the dated output folder (e.g. C:\\xmltojsonoutput). "
        "Output is written to DIR\\<today>\\<derived filename>.json.",
    )
    args = parser.parse_args(argv)

    xml_text = None
    if args.input:
        with open(args.input, "r", encoding="utf-8") as fh:
            xml_text = fh.read()
    elif not sys.stdin.isatty():
        xml_text = sys.stdin.read()
        if not xml_text:
            parser.error("No input provided; pass a file path or pipe XML via stdin.")
    else:
        parser.error("No input provided; pass a file path or pipe XML via stdin.")

    data = convert_xml_to_json(xml_text)
    json_text = json.dumps(data, indent=args.indent, ensure_ascii=False)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(json_text + "\n")
    elif args.output_dir:
        output_path = _resolve_output_dir(args.input, args.output_dir)
        if output_path:
            with open(output_path, "w", encoding="utf-8") as fh:
                fh.write(json_text + "\n")
        else:
            print(json_text)
    elif args.input:
        output_path = _resolve_output_dir(args.input)
        if output_path:
            with open(output_path, "w", encoding="utf-8") as fh:
                fh.write(json_text + "\n")
        else:
            print(json_text)
    else:
        print(json_text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())