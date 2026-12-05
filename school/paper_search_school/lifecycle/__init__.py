"""中国大陆高校学生全学术生命周期内核：PDF 收录重命名、智谱 GLM-OCR 优先解析、综述/开题证据链与 GB/T 7714-2025 引文排版。"""
from __future__ import annotations

import sys
from pathlib import Path

_DIR = str(Path(__file__).resolve().parent)
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)
