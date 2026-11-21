"""One bounded teaching completion, outside the tool/memory orchestrator."""

from importlib import resources
import json


async def generate_narration(request, context, *, config, completion=None, before_completion=None):
    from deeptutor.services.config.provider_runtime import resolve_tts_runtime_config
    from deeptutor.services.llm.factory import complete_with_config_receipt
    from deeptutor.services.voice.preparation import (
        NarrationPreparationError,
        narration_budget,
        prepare_narration,
    )

    complete = completion or complete_with_config_receipt
    budget = narration_budget(resolve_tts_runtime_config().max_input_chars)
    language = "zh" if request.language.startswith("zh") else "en"
    system = (
        resources.files(__package__)
        .joinpath("prompts", language, "narration.md")
        .read_text(encoding="utf-8")
    )
    data = {
        "language": request.language,
        "delivery_role": request.delivery_role,
        "maximum_characters": budget,
        "question": context["question"],
        "target": context["target"],
    }
    reported_usage: dict[str, int] = {}
    for attempt in range(2):
        if before_completion is not None:
            await before_completion()
        receipt = await complete(
            config=config,
            prompt=json.dumps(data, ensure_ascii=False),
            system_prompt=system,
            max_tokens=1800,
        )
        for key, value in receipt.usage.items():
            reported_usage[key] = reported_usage.get(key, 0) + value
        if receipt.finish_reason != "stop" or not receipt.content.strip():
            raise ValueError("Narration completion is incomplete or empty.")
        if len(receipt.content) > 12000:
            raise ValueError("Narration output exceeds the bounded rewrite context.")
        try:
            prepare_narration(receipt.content, configured_max_input_chars=budget)
            return receipt.model_copy(update={"usage": reported_usage})
        except NarrationPreparationError as exc:
            if attempt or exc.code not in {"unsupported_format", "over_budget"}:
                raise
            data["rewrite_reason"] = exc.code
            data["previous_whole_script"] = receipt.content
    raise ValueError("Narration could not be prepared completely.")
