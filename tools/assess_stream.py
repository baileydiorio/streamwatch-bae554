"""Expose the self-contained Hermes skill calculator to project scripts."""
import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / 'skill/stream-watch/scripts/assess_stream.py'
_spec = importlib.util.spec_from_file_location('streamwatch_calculator', _path)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
assess_stream = _module.assess_stream
load_json = _module.load_json
