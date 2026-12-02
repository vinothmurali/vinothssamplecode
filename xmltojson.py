"""Convert an XML payload to JSON.

Usage:
    python xmltojson.py [input.xml] [output.json]

If no input is given, the XML payload is read from standard input.
If no output is given, the JSON is written to standard output.

Examples:
    # Convert a file and print JSON to stdout
    python xmltojson.py order.xml

    # Pipe an XML document in via stdin
    echo '<order><id>42</id></order>' | python xmltojson.py

    # Read from a file and write JSON to another file
    python xmltojson.py order.xml order.json
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET


def _clean_name(name):
    """Turn an XML element/attribute name into a valid JSON key."""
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


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert an XML payload to JSON.")
    parser.add_argument("input", nargs="?", help="Path to the input XML file (reads stdin if omitted).")
    parser.add_argument("output", nargs="?", help="Path to write JSON output (prints stdout if omitted).")
    parser.add_argument("--indent", type=int, default=2, help="Indentation width for pretty-printed JSON.")
    args = parser.parse_args(argv)

    xml_text = None
    if args.input:
        with open(args.input, "r", encoding="utf-8") as fh:
            xml_text = fh.read()
    elif not sys.stdin.isatty():
        xml_text = sys.stdin.read()
    else:
        parser.error("No input provided; pass a file path or pipe XML via stdin.")

    data = convert_xml_to_json(xml_text)
    json_text = json.dumps(data, indent=args.indent, ensure_ascii=False)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(json_text + "\n")
    else:
        print(json_text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())