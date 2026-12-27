#!/usr/bin/env python3
"""Unit tests for tools/check_config.py and tools/gen_urdf.py.

Run: python -m unittest discover -s tests -v
Requires PyYAML and jsonschema (same as tools/check_config.py).
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from valtoryn_tooling import check_config  # noqa: E402
from valtoryn_tooling import check_interfaces  # noqa: E402
from valtoryn_tooling import gen_launch  # noqa: E402
from valtoryn_tooling import gen_urdf  # noqa: E402
from valtoryn_tooling import simulate_kinematics  # noqa: E402
import yaml  # noqa: E402


def write_yaml(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path
