"""Backward-compatible alias for :mod:`miniscan.resolve.discovery.hosts`."""

import sys

from miniscan.resolve.discovery import hosts as _hosts

sys.modules[__name__] = _hosts
