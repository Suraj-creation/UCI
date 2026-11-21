"""Shared plumbing for the reading tools.

Split out of :mod:`deeptutor.capabilities.reading.tools` so that module (and the
figure tool beside it) stay under the repository's file-size limit. The names
here are re-exported by ``tools`` unchanged, so existing importers keep working.
"""

from __future__ import annotations

import asyncio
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


async def _printed_page(store: Any, material_id: str, kwargs: dict[str, Any]) -> Any:
    """Resolve ``printed_page``: a PrintedPage, a failure ToolResult, or None if absent.

    When the number is printed on several pages of a merged file, the one
    nearest to where this turn last looked is meant most often.
    """
    from deeptutor.reading import resolve_printed_page

    raw = kwargs.get("printed_page")
    if raw in (None, ""):
        return None
    try:
        printed = int(raw)
    except (TypeError, ValueError):
        return ToolResult(content="printed_page must be a page number.", success=False)
    binding = kwargs.get(BINDING_KWARG)
    near = None
    if isinstance(binding, dict):
        shown = [row.get("locator") for row in binding.get(ACTIONS_KEY) or [] if row.get("locator")]
        read = binding.get(READ_LOCATORS_KEY) or []
        try:
            near = int((shown or read)[-1]) if shown or read else None
        except (TypeError, ValueError):
            near = None
    resolved = await asyncio.to_thread(resolve_printed_page, store, material_id, printed, near=near)
    if resolved.locator is None:
        return ToolResult(content=resolved.failure(), success=False)
    return resolved


def _printed_note(printed: Any, given: Any, verb: str) -> str:
    """What the result says when a printed page was ambiguous or overrode a locator."""
    note = printed.note(verb)
    if given not in (None, "") and str(given).strip() != str(printed.locator):
        note += (" " if note else "") + (
            f"Printed page {printed.printed} is PDF page {printed.locator}; "
            f"the locator {str(given).strip()} was not used."
        )
    return note


def _printed_metadata(printed: Any) -> dict[str, Any]:
    row: dict[str, Any] = {"page_label": str(printed.printed)}
    if printed.also:
        row["page_label_also"] = list(printed.also)
    return row


def _label_metadata(labels: Any, locator: int) -> dict[str, Any]:
    """``page_label`` (and ``page_label_also``) for a result's final locator; {} if unknown."""
    label = labels.label(locator)
    if not label:
        return {}
    also = [at for at in labels.locators(int(label)) if at != locator]
    return {"page_label": label, **({"page_label_also": also} if also else {})}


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
    elif (
        tool_name == "reader_goto"
        and kwargs.get("printed_page") not in (None, "")
        and metadata.get("page_label")
    ):
        # "Take me to page 548": the user named a page, and the reader landed on
        # the page printed with that number. That is the request fulfilled; a
        # quote is not what was asked for, so the finish guard must not send
        # the loop back to find one.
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
