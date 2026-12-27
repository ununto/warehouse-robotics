#!/usr/bin/env python3
"""Unit tests for tools/check_config.py and tools/gen_urdf.py.

Run: python -m unittest discover -s tests -v
Requires PyYAML and jsonschema (same as tools/check_config.py).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Make tools/ importable
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools import check_config  # noqa: E402
from tools import check_interfaces  # noqa: E402
from tools import gen_urdf  # noqa: E402


class CheckConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _write(self, rel: str, text: str) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def test_valid_minimal_config(self) -> None:
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": ["robot", "modules"],
            "properties": {
                "robot": {
                    "type": "object",
                    "required": ["id"],
                    "properties": {"id": {"type": "string"}},
                },
                "modules": {"type": "array"},
            },
        }
        self._write("schemas/robot.schema.json", json.dumps(schema))
        cfg = {
            "robot": {"id": "test-bot"},
            "modules": [],
        }
        self._write("config/robots/test.yaml", json.dumps(cfg).replace('"', "'").replace("True", "true").replace("False", "false") if False else __import__("yaml").dump(cfg))
        # Use yaml
        import yaml

        self._write("config/robots/test.yaml", yaml.dump(cfg))
        rc = check_config.main([str(self.root / "config/robots/test.yaml"), "--schema", str(self.root / "schemas/robot.schema.json")])
        self.assertEqual(rc, 0)

    def test_missing_required_field(self) -> None:
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": ["robot", "modules"],
            "properties": {
                "robot": {
                    "type": "object",
                    "required": ["id"],
                    "properties": {"id": {"type": "string"}},
                },
                "modules": {"type": "array"},
            },
        }
        self._write("schemas/robot.schema.json", json.dumps(schema))
        import yaml

        cfg = {"modules": []}
        self._write("config/robots/bad.yaml", yaml.dump(cfg))
        rc = check_config.main([str(self.root / "config/robots/bad.yaml"), "--schema", str(self.root / "schemas/robot.schema.json")])
        self.assertNotEqual(rc, 0)


class GenUrdfTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _write_cfg(self, **overrides) -> Path:
        import yaml

        cfg = {
            "robot": {"id": "ref-amr"},
            "modules": [
                {
                    "type": "com.valtoryn.chassis.differential",
                    "parameters": {
                        "wheel_radius": 0.075,
                        "wheel_separation": 0.6,
                        "wheel_width": 0.05,
                        "wheelbase": 0.6,
                        "caster_radius": 0.075,
                    },
                }
            ],
            "target": {"profile": "simulation", "backend": "mock"},
        }
        cfg.update(overrides)
        p = self.root / "robot.yaml"
        p.write_text(yaml.dump(cfg), encoding="utf-8")
        return p

    def test_generate_basic(self) -> None:
        cfg_path = self._write_cfg()
        out = self.root / "out.urdf"
        rc = gen_urdf.main([str(cfg_path), "--out", str(out)])
        self.assertEqual(rc, 0)
        text = out.read_text(encoding="utf-8")
        self.assertIn("<robot name=\"ref-amr\">", text)
        self.assertIn("wheel_left_joint", text)
        self.assertIn("wheel_right_joint", text)

    def test_generate_stdout(self) -> None:
        cfg_path = self._write_cfg()
        with mock.patch("sys.stdout", new_callable=lambda: __import__("io").StringIO()) as mock_out:
            rc = gen_urdf.main([str(cfg_path)])
            self.assertEqual(rc, 0)
            text = mock_out.getvalue()
        self.assertIn("<robot name=\"ref-amr\">", text)


class CheckInterfacesTests(unittest.TestCase):
    def test_main_empty_args_ok(self) -> None:
        # check_interfaces.main([]) should return 0 when run against repo defaults
        # (or skip gracefully). We only assert it does not crash and returns int.
        rc = check_interfaces.main([])
        self.assertIsInstance(rc, int)


# ---------------------------------------------------------------------------
# CLI --help coverage for the seven offline tools (issue #401)
# ---------------------------------------------------------------------------

TOOLS = [
    "tools/check_config.py",
    "tools/check_facility.py",
    "tools/check_interfaces.py",
    "tools/gen_launch.py",
    "tools/gen_map.py",
    "tools/gen_urdf.py",
    "tools/simulate_kinematics.py",
]


class ToolCliHelpTests(unittest.TestCase):
    """Each offline CLI tool must accept --help and print a useful message."""

    def run_tool(self, tool: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(ROOT / tool), *args],
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_help_explains_the_tool(self) -> None:
        for tool in TOOLS:
            with self.subTest(tool=tool):
                proc = self.run_tool(tool, "--help")
                self.assertEqual(
                    proc.returncode,
                    0,
                    msg=f"{tool} --help exited {proc.returncode}\nstderr: {proc.stderr}",
                )
                out = (proc.stdout or "") + (proc.stderr or "")
                self.assertTrue(
                    len(out.strip()) > 20,
                    msg=f"{tool} --help produced almost no output",
                )
                # argparse default help contains these markers
                self.assertIn("usage:", out.lower())

    def test_help_short_flag(self) -> None:
        for tool in TOOLS:
            with self.subTest(tool=tool):
                proc = self.run_tool(tool, "-h")
                self.assertEqual(proc.returncode, 0, msg=f"{tool} -h failed")
                out = (proc.stdout or "") + (proc.stderr or "")
                self.assertIn("usage:", out.lower())


if __name__ == "__main__":
    unittest.main()
