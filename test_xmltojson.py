"""Automated tests for xmltojson.py using Python's built-in unittest."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import xmltojson


class TestXmlToJson(unittest.TestCase):
    """Cover the core conversion behaviors of convert_xml_to_json()."""

    def test_single_child_is_unwrapped(self):
        # A single child is recursed into and returned directly (not wrapped).
        self.assertEqual(
            xmltojson.convert_xml_to_json("<order><id>42</id></order>"),
            42,
        )

    def test_nested_scalar_passthrough(self):
        # Text at the deepest level is returned as-is.
        self.assertEqual(xmltojson.convert_xml_to_json("<a><b>text</b></a>"), "text")

    def test_text_and_attr_merge_into_object(self):
        # When an element has BOTH text and attributes, they merge into one object.
        result = xmltojson.convert_xml_to_json('<foo bar="x">hello</foo>')
        self.assertEqual(result, {"value": "hello", "bar": "x"})

    def test_boolean_coercion(self):
        # Booleans are coerced only on element text (not attributes). Here the
        # root has both text and an attribute, so it merges into one object.
        result = xmltojson.convert_xml_to_json('<foo active="x">true</foo>')
        self.assertEqual(result["value"], True)
        self.assertEqual(result["active"], "x")

    def test_repeated_same_tag_becomes_array(self):
        # Repeated <item> children collapse into a JSON array.
        self.assertEqual(xmltojson.convert_xml_to_json("<root><item>a</item><item>b</item></root>"), ["a", "b"])

    def test_distinct_tags_become_object(self):
        xml = "<order><id>1</id><name>book</name></order>"
        result = xmltojson.convert_xml_to_json(xml)
        self.assertEqual(result, {"id": 1, "name": "book"})

    def test_attributes_kept_with_multiple_children(self):
        # With multiple distinct children the root does not unwrap, so its
        # attributes are preserved alongside the child keys.
        result = xmltojson.convert_xml_to_json('<root id="7"><a>1</a><b>2</b></root>')
        self.assertEqual(result, {"id": "7", "a": 1, "b": 2})


class TestCli(unittest.TestCase):
    """Cover the CLI entry point by running the script as a subprocess."""

    SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xmltojson.py")

    def _run(self, args, stdin=""):
        return subprocess.run(
            [sys.executable, self.SCRIPT, *args],
            input=stdin,
            capture_output=True,
            text=True,
        )

    def test_pipe_to_stdout(self):
        # Piping a single child yields the unwrapped scalar.
        result = self._run([], stdin="<order><id>42</id></order>")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), 42)

    def test_distinct_tags_object(self):
        # Two distinct children produce an object.
        result = self._run([], stdin="<order><id>1</id><name>book</name></order>")
        self.assertEqual(json.loads(result.stdout), {"id": 1, "name": "book"})

    def test_file_input_and_output(self):
        with tempfile.TemporaryDirectory() as d:
            xml_path = os.path.join(d, "order.xml")
            json_path = os.path.join(d, "order.json")
            # Multiple children so the root does not unwrap to a bare scalar.
            with open(xml_path, "w", encoding="utf-8") as fh:
                fh.write("<root id='7'><a>1</a><b>2</b></root>")
            result = self._run([xml_path, json_path])
            self.assertEqual(result.returncode, 0)
            with open(json_path, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), {"id": "7", "a": 1, "b": 2})

    def test_indent_option(self):
        # With --indent 4 the output should contain a line of four spaces.
        result = self._run(["--indent", "4"], stdin="<order><id>1</id><name>x</name></order>")
        self.assertEqual(result.returncode, 0)
        self.assertIn("\n    ", result.stdout)

    def test_no_input_errors(self):
        # No args and no piped input -> argparse error, non-zero exit code.
        result = self._run([])
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
