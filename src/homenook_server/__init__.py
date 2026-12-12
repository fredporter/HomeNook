"""Canonical import name for the HomeNook server package (Round 2).

``uhome_server`` remains the implementation package and stays importable
for at least one minor release; this shim aliases it under the product
name so new code can ``import homenook_server``. The distribution still
ships as ``uhome-server`` until the D2-Q2 decision lands, so the version
lookup in the implementation package keeps that name.

The alias is installed with a meta-path finder rather than by rebinding
``sys.modules`` alone: rebinding only the top-level package makes the
importer load submodules a second time under the new name (two live
module objects, split state). The finder below loads each
``uhome_server`` submodule once and registers it under both names.

Ordering contract: import ``homenook_server`` (or a submodule) before
``uhome_server`` and both names resolve to the same module objects. If
``uhome_server`` is imported first, the shim package is still importable
and reports the same ``__version__``, but submodules imported through
the alias are separate module objects until the implementation moves
under the canonical name.
"""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import sys as _sys

import uhome_server as _impl

__version__ = _impl.__version__
__path__ = _impl.__path__
__all__ = ["__version__"]

_ALIAS_PREFIX = "homenook_server."
_IMPL_PREFIX = "uhome_server."


class _CanonicalNameLoader(importlib.abc.Loader):
    """Load the ``uhome_server`` module and alias it under the new name."""

    def __init__(self, impl_name: str) -> None:
        self._impl_name = impl_name

    def create_module(self, spec):
        del spec
        return None

    def exec_module(self, module):
        impl_module = _sys.modules.get(self._impl_name)
        if impl_module is None:
            importlib.import_module(self._impl_name)
            impl_module = _sys.modules[self._impl_name]
        module.__dict__.update(impl_module.__dict__)
        _sys.modules[module.__name__] = impl_module


class _CanonicalNameFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith(_ALIAS_PREFIX):
            return None
        impl_name = _IMPL_PREFIX + fullname[len(_ALIAS_PREFIX) :]
        impl_spec = importlib.machinery.PathFinder.find_spec(impl_name, path)
        if impl_spec is None:
            return None
        return importlib.machinery.ModuleSpec(fullname, _CanonicalNameLoader(impl_name))


if not any(isinstance(finder, _CanonicalNameFinder) for finder in _sys.meta_path):
    _sys.meta_path.insert(0, _CanonicalNameFinder())

# Alias the implementation package itself under the canonical name.
_sys.modules[__name__] = _impl
