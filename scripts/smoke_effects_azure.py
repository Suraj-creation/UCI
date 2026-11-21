"""One optional synthetic Azure diagnostic followed by the real fake-effect flow.

Run --offline first to verify the local path without a model. The live mode
requires an explicit authorized dotenv path, makes exactly one SDK request with
retries disabled, and never exports credentials to the owner or preparer. This
manual development tool is not a registered AVEN model/provider integration.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SYNTHETIC = dict(
    operation="message.send",
    target="test-recipient",
    audience="test-audience",
    subject="Synthetic end-to-end diagnostic",
    body="A synthetic test message for the local fake receiver.",
)


def one_model_draft(path, report):
    from dotenv import dotenv_values
    import httpx
    from openai import OpenAI

    from deeptutor.services.llm.provider_core.azure_openai_provider import normalize_azure_base_url
    from deeptutor.services.responsibility.effects_models import DRAFT_ADAPTER

    # Values remain local variables. No shell sourcing, interpolation, env copy,
    # trace headers, exception body or credential-bearing configuration output.
    config = dotenv_values(path, interpolate=False)
    key = config.get("AZURE_OPENAI_API_KEY")
    endpoint = config.get("AZURE_OPENAI_ENDPOINT")
    deployment = config.get("AZURE_OPENAI_CHAT_DEPLOYMENT") or config.get("AZURE_OPENAI_DEPLOYMENT")
    if not all(isinstance(v, str) and v.strip() for v in (key, endpoint, deployment)):
        raise ValueError("missing_azure_configuration")
    base = normalize_azure_base_url(endpoint)
    parsed = urlsplit(base)
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.port not in (None, 443)
        or not any(
            (parsed.hostname or "").endswith(suffix)
            for suffix in (
                ".openai.azure.com",
                ".cognitiveservices.azure.com",
                ".services.ai.azure.com",
            )
        )
    ):
        raise ValueError("invalid_azure_endpoint")
    report["model"] = dict(
        provider="azure-openai", sdk_requests=0, max_retries=0, max_output_tokens=512
    )
    report["stage"] = "model_request"
    with OpenAI(
        api_key=key,
        base_url=base,
        default_headers={"api-key": key},
        max_retries=0,
        http_client=httpx.Client(timeout=45, trust_env=False),
    ) as client:
        report["model"]["sdk_requests"] = 1
        response = client.responses.create(
            model=deployment,
            store=False,
            max_output_tokens=512,
            text={"format": {"type": "json_object"}},
            instructions="Return one JSON object only. You draft synthetic test content; you have no approval or execution authority.",
            input="Draft this exact typed test message shape, using these fixed operation/target/audience values and short synthetic subject/body: "
            + json.dumps(SYNTHETIC),
        )
    usage = response.usage
    report["model"]["usage"] = {
        name: getattr(usage, name, None)
        for name in ("input_tokens", "output_tokens", "total_tokens")
    }
    report["stage"] = "model_draft_validation"
    raw = response.output_text
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > 16384:
        raise ValueError("invalid_synthetic_draft")
    draft = DRAFT_ADAPTER.validate_json(raw)
    if (draft.operation, draft.target, getattr(draft, "audience", None)) != (
        "message.send",
        "test-recipient",
        "test-audience",
    ):
        raise ValueError("invalid_synthetic_target")
    return draft.model_dump(mode="json")


def fake_flow(draft):
    # Reuse the qualified manual/test assembly: real native authentication,
    # public HTTP, canonical owner/SQLite, private signed listener, a separately
    # launched guarded preparer, exact approval and the atomic fake receiver.
    from deeptutor.services.responsibility.effects_models import DRAFT_ADAPTER
    from tests.responsibility.test_effects_process import (
        EffectsDeployment,
        approval,
        command,
        cut,
        wait_for,
    )

    draft = DRAFT_ADAPTER.validate_python(draft).model_dump(mode="json")
    deployment = EffectsDeployment()
    try:
        record = deployment.admit()
        expiry = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
        requested = deployment.effect(
            record,
            command(
                "request_intent",
                request_id=str(uuid4()),
                permission_name="One explicit synthetic Azure diagnostic action",
                accept_preparation=True,
                forward_expires_at=expiry,
                recovery_expires_at=expiry,
                draft=draft,
                **cut(record),
            ),
        )
        if requested.status_code != 200:
            raise RuntimeError("synthetic_intent_refused")
        intent = requested.json()["intent_id"]
        preparer = deployment.worker(real=True)
        if preparer.wait() != 0:
            raise RuntimeError("synthetic_preparation_failed")
        preparer.close()
        detail = deployment.detail(record, intent)
        if detail["action"] is None or any(
            detail["action"]["payload"].get(k) != v for k, v in draft.items()
        ):
            raise RuntimeError("synthetic_action_mismatch")
        decision = approval(record, detail)
        approved = deployment.effect(record, decision)
        if approved.status_code != 200:
            raise RuntimeError("synthetic_approval_refused")
        final = wait_for(
            lambda: deployment.detail(record, intent),
            lambda d: d["attempt"] and d["attempt"]["outcome"] == "succeeded",
            timeout=15,
        )
        original = deployment.api(
            "GET",
            f"responsibilities/{record['responsibility_id']}/effect-commands/{decision['command_id']}",
        )
        if original.status_code != 200 or original.json()["outcome"] != "applied":
            raise RuntimeError("synthetic_original_unresolved")
        attempt = final["attempt"]
        if (attempt["observed_invocations"], attempt["committed_effects"]) != (1, 1):
            raise RuntimeError("synthetic_effect_count_mismatch")
        return dict(
            status="passed",
            draft=draft,
            digest=detail["action"]["digest"],
            original_approval="applied",
            outcome=attempt["outcome"],
            usage_state=attempt["usage_state"],
            stop_state=attempt["stop_state"],
            observed_invocations=attempt["observed_invocations"],
            committed_effects=attempt["committed_effects"],
            parent_state=final["parent"]["state"],
            accounting=deployment.accounting(record)["units"],
            preparer="separate guarded process",
        )
    finally:
        deployment.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--credentials-file", type=Path)
    parser.add_argument(
        "--output", type=Path, required=True, help="A local ignored development evidence file"
    )
    args = parser.parse_args(argv)
    if not args.offline and args.credentials_file is None:
        parser.error("live mode requires the explicitly authorized --credentials-file")
    if args.offline and args.credentials_file is not None:
        parser.error("offline mode does not read credentials")
    report = dict(
        diagnostic="N4 synthetic draft to fake effect",
        live_model=not args.offline,
        status="failed",
        credentials_recorded=False,
        live_effect_provider=False,
        stage="offline_draft" if args.offline else "model_configuration",
    )
    code = 1
    # Before any application import; the fixture's child environments are
    # independently constructed and contain no Azure/native-user credentials.
    with tempfile.TemporaryDirectory(prefix="aven-azure-diagnostic-") as parent_home:
        previous = os.environ.get("DEEPTUTOR_HOME")
        os.environ["DEEPTUTOR_HOME"] = parent_home
        os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            draft = SYNTHETIC if args.offline else one_model_draft(args.credentials_file, report)
            # Retain only the validated synthetic content if the later local
            # native flow fails; never repeat the paid model request for it.
            report["synthetic_draft"] = draft
            report["stage"] = "native_fake_flow"
            report["fake_flow"] = fake_flow(draft)
            report["status"], code = "passed", 0
            report["stage"] = "complete"
        except BaseException as exc:
            if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                raise
            report["failure"] = {"type": type(exc).__name__}
            status = getattr(exc, "status_code", None)
            if type(status) is int:
                report["failure"]["http_status"] = status
            # No exception string/body/request/headers: those may contain keys.
        finally:
            if previous is None:
                os.environ.pop("DEEPTUTOR_HOME", None)
            else:
                os.environ["DEEPTUTOR_HOME"] = previous
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
