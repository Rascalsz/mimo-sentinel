"""MiMo Sentinel — Real-time crypto threat detection powered by Xiaomi MiMo AI."""

__version__ = "0.1.0"

from mimo_sentinel.core.sentinel import Sentinel
from mimo_sentinel.core.config import Config

__all__ = ["Sentinel", "Config"]
