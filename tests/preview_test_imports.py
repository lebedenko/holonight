"""Isolate historical preview tools that use unqualified sibling imports."""

from contextlib import contextmanager
import sys
from unittest.mock import patch


@contextmanager
def preview_imports(directory):
    names = {path.stem for path in directory.rglob('*.py')}
    with patch.dict(sys.modules), patch.object(sys, 'path', [str(directory), *sys.path]):
        for name in names:
            sys.modules.pop(name, None)
        yield
