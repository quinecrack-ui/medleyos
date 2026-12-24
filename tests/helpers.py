"""Loads the medleyos-* commands, which have no .py extension, as modules."""

import importlib.machinery
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "files/system/usr/bin"

sys.dont_write_bytecode = True  # no __pycache__ among the files of the image


def load(path):
    name = path.stem.replace("-", "_")
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module
