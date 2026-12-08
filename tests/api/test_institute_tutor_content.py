import json

import pytest

from deeptutor.services import institute_teaching as tutor
from deeptutor.services.institute_sources import InstituteError


async def _draft_only(action, topic, passages, packet):
    raw, excerpts, spans = await tutor._draft(action, topic, passages, packet)
    return tutor._validate(action, packet, excerpts, spans, raw)


@pytest.mark.asyncio
async def test_tutor_checks_its_evidence_and_never_teaches_the_pdf_dump(monkeypatch):
    source = "The derivative measures the rate of change of a function. " * 6
    packet = {"mode": "chat", "topic": "Derivatives"}
    passage = [{"quote": source}]
    responses = [
        {
            "explanation": source,
            "example": "For example, watch a moving cart.",
            "note": "An exact copy.",
            "quote": "rate of change",
        },
        {"text": "A new explanation", "note": "A takeaway", "quote": "fabricated support"},
    ]

    async def complete(**kwargs):
        return json.dumps(responses.pop(0))

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    for _ in range(2):
        with pytest.raises(InstituteError):
            await _draft_only("teach", {"title": "Derivatives"}, passage, packet)


@pytest.mark.asyncio
async def test_practice_model_sees_only_the_lesson(monkeypatch):
    taught = "A derivative describes how quickly an output changes when its input moves."
    observed = {}

    async def complete(**kwargs):
        observed.update(kwargs)
        return json.dumps(
            {
                "prompt": "Two sensors show the same temperature. Which extra reading compares their rates?",
                "choices": ["The change per second", "Their colour", "Their positions", "The day"],
                "correct": 0,
                "quote": "how quickly an output changes",
                "solution": "Compare change per second to determine which output is changing faster.",
            }
        )

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    result = await _draft_only(
        "practice",
        {"title": "Rates"},
        [{"quote": "UNTAUGHT PASSAGE"}],
        {"mode": "chat", "lesson": taught, "focus": "diagnose"},
    )
    assert result["kind"] == "application"
    assert result["solution"].startswith("Compare")
    assert "UNTAUGHT" not in observed["prompt"]
    assert taught in observed["prompt"]
    assert "which step introduced the error" in observed["system_prompt"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "fields", "expected"),
    [
        (
            "chat",
            {
                "explanation": "Watch a tank as it fills over time.",
                "example": "Compare its level after two seconds.",
            },
            "Watch a tank",
        ),
        (
            "steps",
            {
                "steps": [
                    "Pick one tank.",
                    "Read the level twice.",
                    "Divide its change by elapsed time.",
                ]
            },
            "3. Divide",
        ),
        (
            "quiet",
            {
                "narration": [
                    "Picture the rising surface.",
                    "Listen for the next reading and compare.",
                ]
            },
            "surface.\n\nListen",
        ),
        (
            "interactive",
            {
                "setup": "A tank is filling.",
                "example": "The first reading is at noon.",
                "question": "Which reading would you take next?",
            },
            "take next?",
        ),
    ],
)
async def test_modes_render_verified_content(monkeypatch, mode, fields, expected):
    async def complete(**kwargs):
        return json.dumps({**fields, "note": "Compare like intervals.", "quote": "rate of change"})

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    result = await _draft_only(
        "teach",
        {"title": "Change"},
        [{"quote": "The derivative measures the rate of\nchange at a point."}],
        {"mode": mode},
    )
    assert expected in result["text"]
    assert result["note"] == "Compare like intervals."
    assert result["support"]["quote"] == "rate of\nchange"


@pytest.mark.asyncio
async def test_model_selects_original_pdf_span_with_damaged_equation(monkeypatch):
    excerpt = (
        "Differentiating the function repeatedly gives the higher order derivative.\n"
        + "y\n2\n2\ndx\n"
    )

    async def complete(**kwargs):
        payload = json.loads(kwargs["prompt"])
        support_id = next(k for k, v in payload["support_spans"].items() if "repeatedly" in v)
        return json.dumps(
            {
                "explanation": "At each stage differentiate the previous result.",
                "example": "Begin with x cubed. Its successive derivatives are three x squared, six x, and six.",
                "note": "Use the last derivative as the next input.",
                "support_id": support_id,
            }
        )

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    answer = await _draft_only(
        "teach", {"title": "Derivatives"}, [{"quote": excerpt}], {"mode": "chat"}
    )
    support = answer["support"]
    assert support["index"] == 0
    assert excerpt[support["start"] : support["start"] + len(support["quote"])] == support["quote"]
    assert "repeatedly" in support["quote"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (TimeoutError("a private transport message"), "timed out"),
        ("invalid private response", "invalid JSON"),
        (json.dumps({"text": "private", "quote": "absent"}), "verifiable supporting passage"),
        (json.dumps({"text": "private", "quote": "rate of change"}), "presentation fields"),
    ],
)
async def test_generation_errors_show_reason_and_withhold_provider_content(
    monkeypatch, reply, expected
):
    async def complete(**kwargs):
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    with pytest.raises(InstituteError) as failed:
        await _draft_only(
            "teach", {}, [{"quote": "The derivative measures rate of change."}], {"mode": "chat"}
        )
    assert expected in str(failed.value)
    assert "private" not in str(failed.value)


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [403, None])
async def test_provider_http_error_hides_details(monkeypatch, status):
    from deeptutor.services.llm.exceptions import LLMAPIError

    async def complete(**kwargs):
        raise LLMAPIError("Error code: 403 - private details", status_code=status)

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    with pytest.raises(InstituteError, match="HTTP 403") as failed:
        await _draft_only(
            "teach", {}, [{"quote": "The derivative measures rate of change."}], {"mode": "chat"}
        )
    assert "private" not in str(failed.value)


def test_citations_and_step_numbers_stay_out_of_learner_prose():
    result = {
        "steps": [
            "Step 1: Set the variables. (support_id: S2, S3)",
            "2. Step 2: Substitute.",
            "Step 3: Compare [S4].",
        ]
    }
    assert (
        tutor._lesson_text("steps", result)
        == "1. Set the variables.\n\n2. Substitute.\n\n3. Compare."
    )


@pytest.mark.asyncio
async def test_ambiguous_check_is_repaired_and_blind_solved_again(monkeypatch):
    lesson = "The fourth derivative uses the descending powers and the inner slope once at each differentiation."
    raw = {
        "prompt": "What is the fourth derivative of (3x-2)^5?",
        "choices": ["120x", "360x", "5x", "0"],
        "correct": 1,
        "solution": "Private draft key guessed from a broken choice set.",
        "support_id": "S1",
    }
    corrected = {**raw, "choices": ["9720(3x-2)", "3240(3x-2)", "120(3x-2)", "0"]}
    calls = []

    async def complete(**kwargs):
        payload = json.loads(kwargs["prompt"])
        if "taught_block" in payload and "prompt" in payload and "draft" not in payload:
            return json.dumps(
                {
                    "result": "9720(3x-2)",
                    "solution": "Five times four times three times two times 81 is 9720.",
                }
            )
        calls.append(payload)
        if len(calls) == 1:
            return json.dumps(raw)
        assert "correct" not in payload["draft"] and "solution" not in payload["draft"]
        assert "UNTAUGHT" not in kwargs["prompt"]
        if len(calls) == 2:
            return json.dumps({"verdict": "revise", "draft": corrected})
        return json.dumps(
            {
                "verdict": "accept",
                "solution": "The coefficient is 5 times 4 times 3 times 2 times 3 to the fourth power, or 9720.",
                "choice_checks": [
                    {"index": i, "matches": i == 0, "reason": str(n)}
                    for i, n in enumerate([9720, 3240, 120, 0])
                ],
            }
        )

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    result = await tutor.generate(
        "practice",
        {"title": "Higher derivatives"},
        [{"quote": "UNTAUGHT"}],
        {"mode": "chat", "lesson": lesson},
    )
    assert result["key"] == "9720(3x-2)" and result["accuracy_review"] == "model_checked_v1"
    assert len(calls) == 3 and "Private" not in result["solution"]


@pytest.mark.asyncio
async def test_reviewer_cannot_approve_two_matches_or_ungrounded_repairs(monkeypatch):
    draft = {
        "prompt": "Which figures have reflection symmetry?",
        "choices": ["square", "circle", "curve", "line"],
        "correct": 0,
        "solution": "A reflection preserves this figure.",
        "support_id": "S1",
    }
    checks = [
        {"index": i, "matches": i < 2, "reason": "Checking the stated symmetry."} for i in range(4)
    ]
    for review in [
        {"verdict": "accept", "choice_checks": checks, "solution": "Both first choices work."},
        {"verdict": "revise", "draft": {**draft, "support_id": "invented"}},
    ]:
        replies = [draft, review]

        async def complete(**kwargs):
            if "draft" not in json.loads(kwargs["prompt"]) and "prompt" in json.loads(
                kwargs["prompt"]
            ):
                return json.dumps(
                    {"result": "square and circle", "solution": "Both reflect to themselves."}
                )
            return json.dumps(replies.pop(0))

        monkeypatch.setattr("deeptutor.services.llm.complete", complete)
        with pytest.raises(InstituteError):
            await tutor.generate(
                "practice",
                {"title": "Reflection"},
                [],
                {"mode": "chat", "lesson": "Reflection maps points across a line."},
            )


@pytest.mark.parametrize(
    ("draft", "expected"),
    [
        (
            {
                "setup": "The unit circle is centred at the origin.",
                "question": "Is it symmetric about the x-axis, y-axis or neither?",
            },
            "both axis",
        ),
        ({"steps": ["Use x² F(y/x) for all x including x=0."]}, "denominator x"),
        ({"steps": ["Use x² F(y/x) for x ≠ 0. Evaluate the polynomial directly at zero."]}, ""),
    ],
)
def test_mathematical_counterexamples(draft, expected):
    if expected:
        assert expected in tutor._math_issue(draft)
    else:
        assert tutor._math_issue(draft) == ""


def test_polynomial_choice_matching_uses_exact_arithmetic():
    from deeptutor.services.institute_math import polynomial_matches

    assert polynomial_matches("9720*(3*x-2)", ["3240(3x−2)", "9720", "29160x-19440", "0"]) == [2]
    assert polynomial_matches("3x²", ["x²+x²+x²", "3*x^2", "3x", "9"]) == [0, 1]
    assert polynomial_matches("1/3", ["0.333", "1/3", "0.3", "3"]) == [1]
    assert polynomial_matches("none", ["sin(x)", "log(x)", "tan(x)", "x"]) is None
    assert polynomial_matches("x", ["__import__('os')", "x", "y", "z"]) is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("claim", "hint"),
    [
        (
            "Asymptotes (lines the curve approaches but never touches) help sketch the curve.",
            "cross",
        ),
        ("Tangents (lines that just touch the curve) help sketch the curve.", "slope"),
    ],
)
async def test_misleading_curve_definitions_cannot_pass_review(monkeypatch, claim, hint):
    corrections = []
    draft = {
        "explanation": claim,
        "example": "Compare the line and the curve near a point.",
        "note": "Trace the curve carefully.",
        "support_id": "S1",
    }

    async def complete(**kwargs):
        payload = json.loads(kwargs["prompt"])
        if "draft" not in payload:
            return json.dumps(draft)
        corrections.append(payload.get("required_correction", ""))
        return json.dumps({"verdict": "accept"})

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    with pytest.raises(InstituteError, match="accuracy review"):
        await tutor.generate(
            "teach",
            {"title": "Curve sketching"},
            [{"quote": "Asymptotes and tangents help trace curves."}],
            {"mode": "chat"},
        )
    assert hint in corrections[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("approve_bad_choices", [False, True])
async def test_calculation_choices_with_a_chain_require_revision(monkeypatch, approve_bad_choices):
    draft = {
        "prompt": "What is the second derivative of $x^3$ at $x=2$?",
        "choices": [r"$6 \cdot 2 = 8 = 12$", r"$3 \cdot 2^2 = 12 = 4$", "$6$", "$0$"],
        "correct": 0,
        "solution": "The second derivative is 6x, which gives 12.",
        "support_id": "S1",
    }
    corrections = []

    async def complete(**kwargs):
        payload = json.loads(kwargs["prompt"])
        if "prompt" in payload:
            return json.dumps({"result": "$12$", "expression": "12", "solution": draft["solution"]})
        if "draft" not in payload:
            return json.dumps(draft)
        corrections.append(payload.get("required_correction", ""))
        if len(corrections) == 1 and not approve_bad_choices:
            return json.dumps({"verdict": "revise", "draft": {**draft, "choices": [12, 4, 6, 0]}})
        return json.dumps(
            {
                "verdict": "accept",
                "solution": draft["solution"],
                "choice_checks": [
                    {"index": i, "matches": i == 0, "reason": "Compare with 12."} for i in range(4)
                ],
            }
        )

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    args = (
        "practice",
        {"title": "Second derivatives"},
        [],
        {"mode": "chat", "lesson": "A second derivative differentiates the first derivative."},
    )
    if approve_bad_choices:
        with pytest.raises(InstituteError, match="accuracy review"):
            await tutor.generate(*args)
    else:
        checked = await tutor.generate(*args)
        assert checked["key"] == "12"
        assert checked["choices"] == ["12", "4", "6", "0"]
    assert "chain" in corrections[0]


@pytest.mark.asyncio
async def test_replaced_calculation_choice_uses_inline_math(monkeypatch):
    draft = {
        "prompt": "What is the second derivative of $x^3$?",
        "choices": ["$12x$", "$4x$", "$6x^2$", "$0$"],
        "correct": 0,
        "solution": "Distinguish the first and second derivatives.",
        "support_id": "S1",
    }

    async def complete(**kwargs):
        payload = json.loads(kwargs["prompt"])
        if "prompt" in payload:
            return json.dumps(
                {
                    "result": "6x",
                    "expression": "6x",
                    "solution": "Calculate $3x^2$ first, then differentiate again to get $6x$.",
                }
            )
        if "draft" not in payload:
            return json.dumps(draft)
        return json.dumps(
            {
                "verdict": "accept",
                "solution": "Differentiate twice to get $6x$.",
                "choice_checks": [
                    {"index": i, "matches": i == 0, "reason": "Compare with $6x$."}
                    for i in range(4)
                ],
            }
        )

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    checked = await tutor.generate(
        "practice",
        {"title": "Second derivatives"},
        [],
        {"mode": "chat", "lesson": "A second derivative differentiates the first derivative."},
    )
    assert checked["key"] == "$6x$"
    assert checked["choices"] == ["$6x$", "$4x$", "$6x^2$", "$0$"]


def test_separate_equalities_in_conceptual_choice_are_allowed():
    other_choices = ["The graph rises.", "The graph falls.", "The graph is flat."]
    assert tutor._choice_issue(["At $x=1$, $f(x)=2$.", *other_choices]) == ""
    assert "chain" in tutor._choice_issue(["1.5 = 3/2 = 3", *other_choices])


@pytest.mark.parametrize(
    "claim",
    [
        "The asymptote is a line the curve approaches and can cross.",
        "Tangents are lines whose slopes match the curve's derivative at the specified point.",
    ],
)
def test_precise_curve_definitions_pass_the_math_guard(claim):
    assert tutor._math_issue({"explanation": claim}) == ""


@pytest.mark.parametrize("bad_choice", [True, float("inf"), float("nan")])
def test_nonfinite_or_boolean_json_choices_are_rejected(bad_choice):
    lesson = "A second derivative differentiates the first derivative."
    excerpts = [lesson]
    with pytest.raises(InstituteError, match="incomplete question"):
        tutor._validate(
            "practice",
            {"lesson": lesson},
            excerpts,
            tutor._evidence_spans(excerpts),
            {
                "prompt": "What is the second derivative of x cubed at two?",
                "choices": [bad_choice, "4", "6", "0"],
                "correct": 0,
                "solution": "The second derivative is six x.",
                "support_id": "S1",
            },
        )


def test_exact_matching_recognizes_typeset_fractions_and_known_duplicates():
    from deeptutor.services.institute_math import polynomial_matches

    assert polynomial_matches("1/6", [r"$\frac{1}{6}$", "$6$", "$0$", "$1/3$"]) == [0]
    assert polynomial_matches("3x²", ["$x²+x²+x²$", "$3*x^2$", r"$\sin x$", "$9$"]) == [0, 1]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "reply", "fragment"),
    [
        ("chat", {"text": "The secant slope describes an average change."}, "average change"),
        (
            "steps",
            {
                "steps": [
                    "Choose two points.",
                    "Find the change in the output.",
                    "Divide by the input change.",
                ]
            },
            "3. Divide",
        ),
        (
            "quiet",
            {
                "narration": [
                    "Picture two points on a rising curve.",
                    "Divide the vertical change by the horizontal change.",
                ]
            },
            "curve.\n\nDivide",
        ),
        (
            "interactive",
            {
                "setup": "Compare the two points first.",
                "example": "A rise of six over a run of two gives three.",
                "question": "What if the run doubles?",
            },
            "### Your turn",
        ),
    ],
)
async def test_followups_use_the_learning_mode(monkeypatch, mode, reply, fragment):
    async def complete(**kwargs):
        return json.dumps({**reply, "support_id": "S1"})

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    result = await _draft_only(
        "question",
        {"title": "Slope"},
        [
            {
                "quote": "The secant line connects two points on the curve whose coordinates are known."
            }
        ],
        {"mode": mode, "question": "How do I find the slope?"},
    )
    assert fragment in result["text"]


@pytest.mark.asyncio
async def test_followup_verifier_can_resolve_references_from_the_dialogue(monkeypatch):
    lesson = "For the chain rule, differentiate the outer function and multiply by the derivative of the inner function."
    dialogue = [
        {"question": "Which function is inside?", "answer": "The inner function is two x plus one."}
    ]
    draft = {
        "steps": [
            "Start with the composite expression.",
            "Differentiate its power and multiply by two.",
            "Differentiate once more using the same chain rule.",
        ],
        "support_id": "S1",
    }

    async def complete(**kwargs):
        payload = json.loads(kwargs["prompt"])
        if "draft" not in payload:
            return json.dumps(draft)
        assert payload["lesson"] == lesson
        assert payload["dialogue"] == dialogue
        return json.dumps({"verdict": "accept"})

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    result = await tutor.generate(
        "question",
        {"title": "Derivatives"},
        [{"quote": "The chain rule applies to the derivative of a composite function."}],
        {
            "mode": "steps",
            "question": "How do I do that again?",
            "lesson": lesson,
            "dialogue": dialogue,
        },
    )
    assert result["accuracy_review"] == "model_checked_v1"
    assert "3. Differentiate once more" in result["text"]


@pytest.mark.asyncio
async def test_guided_chat_accepts_one_explanation_and_rejects_oversized_parts(monkeypatch):
    explanation = (
        "Imagine watching a runner on a track. The farther the runner goes in each second, "
        "the greater their speed."
    )
    responses = [explanation, (explanation + " ") * 25]
    packet = {
        "mode": "chat",
        "topic": "Speed",
        "part": {"number": 1, "total": 3, "title": "First principles", "phase": "foundation"},
    }
    passages = [{"quote": "Speed compares the distance traveled with the time taken."}]

    async def complete(**kwargs):
        assert (
            "Save general formulas, worked procedures, comparisons and exceptions for later parts."
            in kwargs["system_prompt"]
        )
        return json.dumps(
            {
                "text": responses.pop(0),
                "note": "Compare how far an object travels in equal times.",
                "support_id": "S1",
            }
        )

    monkeypatch.setattr("deeptutor.services.llm.complete", complete)
    result = await _draft_only("continue", {"title": "Speed"}, passages, packet)
    assert result["text"] == explanation
    with pytest.raises(InstituteError, match="response lacked readable prose"):
        await _draft_only("continue", {"title": "Speed"}, passages, packet)


@pytest.mark.asyncio
async def test_little_aven_accuracy_review_audits_the_requested_action(monkeypatch):
    draft = {
        "steps": [
            "Start from the original function.",
            "Differentiate the function to find its slope.",
            "Differentiate the new expression to find how the slope changes.",
        ],
        "support_id": "S1",
    }
    calls = []

    async def model_json(action, instructions, payload, *, temperature):
        calls.append((instructions, payload))
        return draft if "draft" not in payload else {"verdict": "accept"}

    monkeypatch.setattr(tutor, "_model_json", model_json)
    result = await tutor.generate(
        "question",
        {"title": "Derivatives"},
        [{"quote": "The derivative is the rate of change of the function."}],
        {
            "mode": "steps",
            "question": "Explain this",
            "learning_action": "explain",
            "selection": "Differentiate the function",
            "lesson": "Differentiate the function to find its slope.",
            "dialogue": [],
        },
    )
    assert result["accuracy_review"] == "model_checked_v1"
    author_instructions, _ = calls[0]
    review_instructions, review_payload = calls[1]
    assert "Explain the selected passage" in author_instructions
    assert "Explain the selected passage" not in review_instructions
    assert review_payload["requested_tutoring_action"] == "explain"
    assert "Return only a review verdict at the top level" in review_instructions
