"""Shared plumbing for the reading tools.

Split out of :mod:`deeptutor.capabilities.reading.tools` so that module (and the
figure tool beside it) stay under the repository's file-size limit. The names
here are re-exported by ``tools`` unchanged, so existing importers keep working.
"""

from __future__ import annotations

import logging
from typing import Any

from deeptutor.core.tool_protocol import BaseTool, ToolResult
from deeptutor.tools.prompting import load_prompt_hints

logger = logging.getLogger(__name__)

# Private, server-injected kwarg carrying the open material.
MATERIAL_KWARG = "_material_id"
WORKSPACE_KWARG = "_reading_workspace_id"
BINDING_KWARG = "_reading_binding"
# True when the material is a PDF the user attached in plain chat (no reader open).
CHAT_ATTACHED_KWARG = "_reading_chat_attached"
# Set by the post-loop follow-through; the result metadata then says so.
ORIGIN_KWARG = "_reading_origin"
# Keys the tools write into the per-turn binding dict, read by the follow-through.
READ_LOCATORS_KEY = "read_locators"
SHOWN_KEY = "shown_verified"
# One compact record per reader action this turn, for the turn's ledger line.
ACTIONS_KEY = "reader_actions"


class _ReadingToolBase(BaseTool):
    """Shared plumbing: resolve the injected material and the store."""

    def get_prompt_hints(self, language: str = "en"):
        return load_prompt_hints(self.name, language=language)

    @staticmethod
    def _material_id(kwargs: dict[str, Any]) -> str:
        binding = kwargs.get(BINDING_KWARG)
        bound_id = binding.get("material_id") if isinstance(binding, dict) else ""
        material_id = str(bound_id or kwargs.get(MATERIAL_KWARG) or "").strip()
        if not material_id:
            raise _NoMaterial()
        from deeptutor.multi_user.learning_access import assert_learning_material

        assert_learning_material(material_id)
        return material_id

    @staticmethod
    def _store():
        # Imported inside the call: ``reading.store`` reaches the path service,
        # which reaches the runtime and the tool registry — importing it at
        # module scope would close that cycle through the builtin registry.
        from deeptutor.reading import ReadingStore

        return ReadingStore()

    @staticmethod
    def _catalog():
        from deeptutor.reading import ReadingCatalogStore

        return ReadingCatalogStore()

    @staticmethod
    def _failure(message: str) -> ToolResult:
        return ToolResult(content=message, success=False)


class _NoMaterial(RuntimeError):
    """Raised when the turn has no open material (should be unreachable)."""


def _note_turn(tool_name: str, kwargs: dict[str, Any], result: ToolResult) -> None:
    """Record, on the turn's binding, what was read and whether a passage was shown."""
    metadata = result.metadata if isinstance(result.metadata, dict) else None
    if metadata is None or not result.success:
        return
    origin = str(kwargs.get(ORIGIN_KWARG) or "")
    if origin and metadata.get("reader_action"):
        metadata["origin"] = origin
    binding = kwargs.get(BINDING_KWARG)
    if not isinstance(binding, dict):
        return
    if tool_name == "read_material":
        seen = binding.setdefault(READ_LOCATORS_KEY, [])
        seen.extend(int(n) for n in metadata.get("locators") or [] if int(n) not in seen)
    elif metadata.get("reader_action") in {"goto", "annotate"} and metadata.get("verified"):
        binding[SHOWN_KEY] = True
    if metadata.get("reader_action") in {"goto", "annotate", "present"}:
        _record_action(binding, tool_name, origin, metadata)


def _record_action(
    binding: dict[str, Any], tool_name: str, origin: str, metadata: dict[str, Any]
) -> None:
    """Append the action to the turn's ledger; no document text goes in it.

    Showing the same evidence the same way twice is flagged ``repeat``, on the
    record and on the result, so the client can fold the second peek into the
    first instead of stacking two identical ones.
    """
    anchor = metadata.get("anchor")
    evidence = str(anchor.get("id") or "") if isinstance(anchor, dict) else ""
    actions = binding.setdefault(ACTIONS_KEY, [])
    repeat = bool(evidence) and any(
        row.get("evidence") == evidence
        and row.get("action") == metadata.get("reader_action")
        and row.get("emphasis") == metadata.get("emphasis")
        for row in actions
    )
    actions.append(
        {
            "tool": tool_name,
            "action": metadata.get("reader_action"),
            "origin": origin or "model",
            "locator": metadata.get("locator"),
            "verified": bool(metadata.get("verified")),
            "emphasis": metadata.get("emphasis"),
            "grounding": metadata.get("grounding"),
            "evidence": evidence or None,
            "repeat": repeat,
        }
    )
    if repeat:
        metadata["repeat"] = True


def _guard(func):
    """Turn engine errors into readable tool failures instead of turn deaths."""

    async def wrapper(self: _ReadingToolBase, **kwargs: Any) -> ToolResult:
        from deeptutor.reading import ReadingError

        try:
            result = await func(self, **kwargs)
            _note_turn(getattr(self, "name", ""), kwargs, result)
            return result
        except _NoMaterial:
            return self._failure(
                "No reading material is open. Ask the user to open a document in the reader."
            )
        except PermissionError as exc:
            return self._failure(str(exc))
        except ReadingError as exc:
            return self._failure(str(exc))
        except Exception:  # pragma: no cover - defensive
            logger.warning("reading tool %s failed", getattr(self, "name", "?"), exc_info=True)
            return self._failure("The reader could not complete that request.")

    return wrapper
