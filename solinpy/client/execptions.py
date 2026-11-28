"""Alias obsoleto de ``solinpy.client.exceptions`` (nome antigo com erro de digitação).

Mantido para não quebrar ``from solinpy.client.execptions import RPCError``.
Use ``solinpy.client.exceptions``.
"""

import warnings

from solinpy.client.exceptions import RPCError

warnings.warn(
    "solinpy.client.execptions está obsoleto; importe de solinpy.client.exceptions.",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = ["RPCError"]
