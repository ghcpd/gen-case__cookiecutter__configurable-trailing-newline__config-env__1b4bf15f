"""Jinja2 environment and extensions loading."""

from __future__ import annotations

import logging
import time
from typing import Any

from jinja2 import Environment, StrictUndefined

from cookiecutter.exceptions import UnknownExtension

logger = logging.getLogger(__name__)


class ExtensionLoaderMixin:
    """Mixin providing sane loading of extensions specified in a given context.

    The context is being extracted from the keyword arguments before calling
    the next parent class in line of the child.

    Subclasses can override ``default_extensions`` to customize which
    extensions are loaded by default.
    """

    default_extensions: list[str] = [
        'cookiecutter.extensions.JsonifyExtension',
        'cookiecutter.extensions.RandomStringExtension',
        'cookiecutter.extensions.SlugifyExtension',
        'cookiecutter.extensions.TimeExtension',
        'cookiecutter.extensions.UUIDExtension',
    ]

    def __init__(self, *, context: dict[str, Any] | None = None, **kwargs: Any) -> None:
        """Initialize the Jinja2 Environment object while loading extensions.

        Does the following:

        1. Establishes default_extensions from the class attribute registry.
        2. Reads extensions set in the cookiecutter.json _extensions key.
        3. Reads disabled extensions from _disabled_extensions key.
        4. Builds a deduplicated extension list, filtering out disabled ones.
        5. Attempts to load the extensions. Provides useful error if fails.
        6. Records creation metadata for diagnostics.
        """
        context = context or {}

        extensions = self._build_extensions(context)

        try:
            super().__init__(extensions=extensions, **kwargs)  # type: ignore[call-arg]
        except ImportError as err:
            msg = f'Unable to load extension: {err}'
            raise UnknownExtension(msg) from err

        # Record metadata about how this environment was created
        self._creation_metadata = self._collect_metadata(context, extensions)

    @property
    def creation_metadata(self) -> dict[str, Any]:
        """Return metadata about how this environment was created."""
        return getattr(self, '_creation_metadata', {})

    def _collect_metadata(
        self, context: dict[str, Any], extensions: list[str]
    ) -> dict[str, Any]:
        """Collect metadata about the environment creation."""
        cc_context = context.get('cookiecutter', {})
        user_extensions = self._read_extensions(context)
        disabled = self._read_disabled_extensions(context)

        return {
            'created_at': time.time(),
            'extensions_loaded': list(extensions),
            'default_extensions': list(self.default_extensions),
            'user_extensions': user_extensions,
            'disabled_extensions': disabled,
            'has_custom_extensions': bool(user_extensions),
            'has_disabled_extensions': bool(disabled),
            'context_keys': list(cc_context.keys()) if cc_context else [],
        }

    def _build_extensions(self, context: dict[str, Any]) -> list[str]:
        """Build the full, deduplicated extension list.

        Combines default extensions with user-specified ones, removes
        duplicates while preserving order, and filters out any extensions
        listed in ``_disabled_extensions``.
        """
        user_extensions = self._read_extensions(context)
        disabled = self._read_disabled_extensions(context)

        # Combine defaults + user, deduplicate preserving order
        seen: set[str] = set()
        combined: list[str] = []
        for ext in list(self.default_extensions) + user_extensions:
            if ext not in seen:
                seen.add(ext)
                combined.append(ext)

        # Filter out disabled extensions
        if disabled:
            disabled_set = set(disabled)
            combined = [ext for ext in combined if ext not in disabled_set]
            logger.debug('Disabled extensions filtered out: %s', disabled)

        logger.debug('Final extension list: %s', combined)
        return combined

    def _read_extensions(self, context: dict[str, Any]) -> list[str]:
        """Return list of extensions as str to be passed on to the Jinja2 env.

        If context does not contain the relevant info, return an empty
        list instead.
        """
        try:
            extensions = context['cookiecutter']['_extensions']
        except KeyError:
            return []
        else:
            return [str(ext) for ext in extensions]

    def _read_disabled_extensions(self, context: dict[str, Any]) -> list[str]:
        """Return list of extensions to disable.

        Reads from the ``_disabled_extensions`` key in the cookiecutter context.
        Returns an empty list if the key is not present.
        """
        try:
            disabled = context['cookiecutter']['_disabled_extensions']
        except KeyError:
            return []
        else:
            return [str(ext) for ext in disabled]


class StrictEnvironment(ExtensionLoaderMixin, Environment):
    """Create strict Jinja2 environment.

    Jinja2 environment will raise error on undefined variable in template-
    rendering context.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Set the standard Cookiecutter StrictEnvironment.

        Also loading extensions defined in cookiecutter.json's _extensions key.

        Supports ``_keep_trailing_newline`` in the cookiecutter context to
        control whether trailing newlines in templates are preserved. This
        consolidates environment configuration within the environment itself
        rather than requiring callers to set it externally.
        """
        context = kwargs.get('context') or {}
        cc_context = context.get('cookiecutter', {})

        # Allow context to configure keep_trailing_newline; otherwise use
        # cookiecutter's standard default (True) to preserve template newlines.
        if 'keep_trailing_newline' not in kwargs:
            kwargs['keep_trailing_newline'] = cc_context.get(
                '_keep_trailing_newline', True
            )

        super().__init__(undefined=StrictUndefined, **kwargs)
