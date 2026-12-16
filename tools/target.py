"""Validate local device settings. This module is also copied to the Pi."""
from pathlib import Path
import json
import re

PATTERNS = {
    'ssh': r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',
    'hostname': r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}',
    'usb': r'[1-9][0-9]*-[1-9][0-9]*(?:\.[1-9][0-9]*)*',
    'serial': r'[0-9a-f]{16}',
}


def load_target(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f'No target configured at {path}. See docs/installation.md')
    if path.stat().st_size>2048:
        raise ValueError('Invalid target file size')
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    if type(data) is not dict or set(data)!=set(PATTERNS):
        raise ValueError('Expected exactly ssh, hostname, usb and serial')
    for field,pattern in PATTERNS.items():
        if type(data[field]) is not str or not re.fullmatch(pattern,data[field]):
            raise ValueError('Invalid target field: '+field)
    return data
