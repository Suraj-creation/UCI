# Mastery learning domain

## Overview

The learning domain owns typed topics/objectives/progress, transactional SQLite persistence and migrations, deterministic grading, per-type mastery policy, source lesson evidence, interaction ledgers, retention/review scheduling and shared cross-surface assessment records.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/learning/__init__.py](../../deeptutor/learning/__init__.py) | Mastery Path — structured mastery-based learning engine. |
| [deeptutor/learning/assessment.py](../../deeptutor/learning/assessment.py) | Unified assessment adapter for the Question Notebook review layer. |
| [deeptutor/learning/event_hub.py](../../deeptutor/learning/event_hub.py) | Low-latency wake-up channel for durable Mastery Topic events. |
| [deeptutor/learning/grading.py](../../deeptutor/learning/grading.py) | Deterministic answer grading + coarse error classification for Mastery Path. |
| [deeptutor/learning/identity.py](../../deeptutor/learning/identity.py) | Stable identity rules for Mastery Path aggregates. |
| [deeptutor/learning/lesson_evidence.py](../../deeptutor/learning/lesson_evidence.py) | Prepare bounded, objective-bound PDF lessons using the configured model. |
| [deeptutor/learning/mastery.py](../../deeptutor/learning/mastery.py) | Mastery scoring policy — intentionally simple and swappable. |
| [deeptutor/learning/migration.py](../../deeptutor/learning/migration.py) | One-way workspace migration for the Mastery Path V2 store. |
| [deeptutor/learning/models.py](../../deeptutor/learning/models.py) | Implementation module; public definitions are cited below. |
| [deeptutor/learning/navigation.py](../../deeptutor/learning/navigation.py) | Reading the mastery atlas from outside a tutoring turn. |
| [deeptutor/learning/objective_relations.py](../../deeptutor/learning/objective_relations.py) | Validation and request-reference handling for mastery objective relations. |
| [deeptutor/learning/outline_revision.py](../../deeptutor/learning/outline_revision.py) | Exact outline preview differences, independent of model summaries. |
| [deeptutor/learning/pending.py](../../deeptutor/learning/pending.py) | Public, stable views of pending mastery questions. |
| [deeptutor/learning/policy.py](../../deeptutor/learning/policy.py) | Mastery Path policy — pure decisions over a :class:`LearningProgress`. |
| [deeptutor/learning/prompts.py](../../deeptutor/learning/prompts.py) | Mastery Path LLM prompt templates. |
| [deeptutor/learning/prompts/en.yaml](../../deeptutor/learning/prompts/en.yaml) | Localized prompt or instruction resource. |
| [deeptutor/learning/prompts/zh.yaml](../../deeptutor/learning/prompts/zh.yaml) | Localized prompt or instruction resource. |
| [deeptutor/learning/question_card.py](../../deeptutor/learning/question_card.py) | How a mastery question is put in front of the learner. |
| [deeptutor/learning/scheduler.py](../../deeptutor/learning/scheduler.py) | Implementation module; public definitions are cited below. |
| [deeptutor/learning/semantic_assessment.py](../../deeptutor/learning/semantic_assessment.py) | Bounded semantic assessment against immutable server question contracts. |
| [deeptutor/learning/service.py](../../deeptutor/learning/service.py) | Implementation module; public definitions are cited below. |
| [deeptutor/learning/storage.py](../../deeptutor/learning/storage.py) | Transactional persistence for Mastery Path and Reading learning records. |
| [deeptutor/learning/teaching.py](../../deeptutor/learning/teaching.py) | Bounded, keyed teaching feedback owned by the path's learner profile. |
| [deeptutor/learning/topic_generation.py](../../deeptutor/learning/topic_generation.py) | Bounded mixed-source route generation for Mastery Topics. |
| [deeptutor/learning/topic_materials.py](../../deeptutor/learning/topic_materials.py) | Expose a mastery topic's selected materials to the tutoring turn. |
| [deeptutor/learning/topic_naming.py](../../deeptutor/learning/topic_naming.py) | Name a mastery goal from what the learner asked for. |
| [deeptutor/learning/visual_practice.py](../../deeptutor/learning/visual_practice.py) | Source-bound visual questions, conservative keys and explicit assistance (#1611). |

## Interface

- `class RecordAssessmentError(RuntimeError)` [deeptutor/learning/assessment.py:RecordAssessmentError] — Raised when a review record cannot be persisted consistently.
- `class AssessmentOutcome(BaseModel)` [deeptutor/learning/assessment.py:AssessmentOutcome].
- `result_to_is_correct(result: str) -> bool` [deeptutor/learning/assessment.py:result_to_is_correct] — Bool compatibility: only a fully correct result is true.
- `is_correct_to_result(is_correct: bool | None) -> AssessmentResult` [deeptutor/learning/assessment.py:is_correct_to_result] — Map the legacy bool onto a graded result; unknown stays ungraded.
- `build_grade_result(*, result: str='', is_correct: bool | None=None) -> AssessmentResult` [deeptutor/learning/assessment.py:build_grade_result] — Canonical result string; an explicit result wins over the bool.
- `class AssessmentRecord(BaseModel)` [deeptutor/learning/assessment.py:AssessmentRecord] — Normalized payload for one review upsert.
- `to_notebook_item(record: AssessmentRecord, diagnostics: list[str]) -> dict[str, Any]` [deeptutor/learning/assessment.py:to_notebook_item] — Build the dict ``upsert_notebook_entries`` expects.
- `async record_assessment(record: AssessmentRecord) -> AssessmentOutcome` [deeptutor/learning/assessment.py:record_assessment] — Persist the latest projection, immutable attempt, and linked evidence.
- `async reconcile_linked_assessments() -> tuple[int, int]` [deeptutor/learning/assessment.py:reconcile_linked_assessments] — Replay durable cross-surface attempts left pending by an interrupted run.
- `class TopicSignal()` [deeptutor/learning/event_hub.py:TopicSignal].
- `class TopicSubscription()` [deeptutor/learning/event_hub.py:TopicSubscription].
- `class MasteryTopicEventHub()` [deeptutor/learning/event_hub.py:MasteryTopicEventHub].
- `publish_topic_signal(path_id: str, revision: int, reason: str='topic.changed', *, scope: str='default') -> None` [deeptutor/learning/event_hub.py:publish_topic_signal].
- `grade_answer(user_answer: str, expected_answer: str, question_type: str='short') -> bool` [deeptutor/learning/grading.py:grade_answer] — Grade user answer against expected answer. Args: user_answer: The user's submitted answer. expected_answer: The stored expected answer. question_type: One of "choice", "short", "open". Returns: True if answer is correct.
- `classify_error(user_answer: str) -> ErrorType` [deeptutor/learning/grading.py:classify_error] — Coarse error classification for a wrong answer. A blank answer signals the student did not know (metacognitive); anything else is treated as a wrong application. The richer four-type taxonomy is assigned later by the LLM in the error-diagnosis stage.
- `sanitize_mastery_path_id(raw: str) -> str` [deeptutor/learning/identity.py:sanitize_mastery_path_id] — Return a storage-safe path id, falling back to ``default``.
- `class MasteryPathBinding()` [deeptutor/learning/identity.py:MasteryPathBinding] — Resolved path identity and its lifecycle relationship to a session.
- `resolve_mastery_path_binding(*, configured_path_id: str='', book_references: Any=None, session_id: str='') -> MasteryPathBinding` [deeptutor/learning/identity.py:resolve_mastery_path_binding] — Resolve explicit path -> selected book -> session-owned fallback.
- `class LessonUnavailable(CapabilityPrerequisiteError)` [deeptutor/learning/lesson_evidence.py:LessonUnavailable] — Stop source-grounded tutoring, rather than silently fall back to guesses.
- `cached_lesson(store: Any, progress: Any, kp_id: str, config: Any, *, focus: str | None=None) -> dict[str, Any] | None` [deeptutor/learning/lesson_evidence.py:cached_lesson] — A cache hit is current, authorized evidence, never just a ready flag.
- `objective_fingerprint(progress: Any, kp_id: str) -> str` [deeptutor/learning/lesson_evidence.py:objective_fingerprint].
- `selected_scope(topic: Any, progress: Any, kp_id: str) -> dict[str, list[str] | None]` [deeptutor/learning/lesson_evidence.py:selected_scope].
- `scope_snapshot(topic: Any, progress: Any, kp_id: str, *, prepare_legacy: bool=False) -> tuple[str, dict[str, Any]]` [deeptutor/learning/lesson_evidence.py:scope_snapshot] — Authorize KBs first, then fingerprint published page catalogs and selection.
- `validate_evidence(store: Any, progress: Any, kp_id: str, evidence: dict[str, Any], *, allow_partial: bool=False) -> None` [deeptutor/learning/lesson_evidence.py:validate_evidence].
- `question_snapshot(store: Any, progress: Any, kp_id: str) -> dict[str, Any]` [deeptutor/learning/lesson_evidence.py:question_snapshot].
- `image_message(sources: list[dict[str, Any]]) -> dict[str, Any]` [deeptutor/learning/lesson_evidence.py:image_message].
- `async prepare_lesson(store: Any, path_id: str, kp_id: str, config: Any, stream: Any=None, *, language: str='en', focus: str='', learner_request: str='', refresh: bool=False) -> dict[str, Any]` [deeptutor/learning/lesson_evidence.py:prepare_lesson] — No write transaction is held across retrieval or model calls.
- `lesson_context(evidence: dict[str, Any]) -> str` [deeptutor/learning/lesson_evidence.py:lesson_context].
- `public_sources(evidence: dict[str, Any]) -> list[dict[str, Any]]` [deeptutor/learning/lesson_evidence.py:public_sources].
- `compute_mastery(correctness: list[bool | float]) -> float` [deeptutor/learning/mastery.py:compute_mastery] — Return a 0..1 mastery score from a knowledge point's attempt outcomes. Args: correctness: per-attempt correctness or bounded partial credit, chronologically.
- `mastery_v2_root(learning_root: Path) -> Path` [deeptutor/learning/migration.py:mastery_v2_root] — Where the V2 store lives under *learning_root*, creating nothing. Split out of the migration so a caller can ask "is there a mastery store at all?" without running one. :func:`prepare_mastery_v2_root` is the only thing allowed to create or move files.
- `prepare_mastery_v2_root(learning_root: Path) -> Path` [deeptutor/learning/migration.py:prepare_mastery_v2_root] — Return the V2 store root and log any migration crash before re-raising.
- `class KnowledgeType(str, Enum)` [deeptutor/learning/models.py:KnowledgeType].
- `class ErrorType(str, Enum)` [deeptutor/learning/models.py:ErrorType].
- `class LearningStage(str, Enum)` [deeptutor/learning/models.py:LearningStage] — The Mastery Path loop: diagnose once, then per knowledge point teach and check understanding, then practice the module, diagnose errors, and schedule spaced review.
- `class KnowledgePoint(BaseModel)` [deeptutor/learning/models.py:KnowledgePoint].
- `class LearningModule(BaseModel)` [deeptutor/learning/models.py:LearningModule].
- `class DiagnosticResult(BaseModel)` [deeptutor/learning/models.py:DiagnosticResult].
- `class QuizAttempt(BaseModel)` [deeptutor/learning/models.py:QuizAttempt].
- `class RetryAttempt(BaseModel)` [deeptutor/learning/models.py:RetryAttempt].
- `class ErrorRecord(BaseModel)` [deeptutor/learning/models.py:ErrorRecord].
- `class LearningEvidence(BaseModel)` [deeptutor/learning/models.py:LearningEvidence] — One durable review/assessment event that can recompute retention state. Quality is a normalized 0..1 review strength inferred from the outcome (not a learner self-rating). Trusted linked assessments may originate in another learning surface.
- `class RepetitionState(BaseModel)` [deeptutor/learning/models.py:RepetitionState].
- `class ReviewTask(BaseModel)` [deeptutor/learning/models.py:ReviewTask].
- `class PendingOption(BaseModel)` [deeptutor/learning/models.py:PendingOption] — One choice a mastery question offers: a stable label and its answer text. Two fields rather than one ``"A: body"`` string because they are two different things — the learner picks the label, the card renders the body, and grading compares labels. The flat string was inherited from the generic ``a...
- `class PendingQuestion(BaseModel)` [deeptutor/learning/models.py:PendingQuestion] — A question posed to the learner and awaiting their answer. Persisted so grading is deterministic across turns: the expected answer lives here server-side and never round-trips through the model. The tutor poses a question with ``mastery_quiz`` (storing this), the learner answers on a later turn, ...
- `class InteractionStatus(str, Enum)` [deeptutor/learning/models.py:InteractionStatus] — Durable lifecycle for one learner-facing mastery interaction. The chat runtime may disappear at any point; this state is the source of truth for whether a question still needs an answer or has already been graded. Terminal interactions are retained for idempotent retries and audit history.
- `class MasteryInteraction(BaseModel)` [deeptutor/learning/models.py:MasteryInteraction] — A persisted question/answer transaction for a mastery path.
- `class MasteryEvent(BaseModel)` [deeptutor/learning/models.py:MasteryEvent] — Committed path event consumed by recovery and future live UIs.
- `class MasteryPathLease(BaseModel)` [deeptutor/learning/models.py:MasteryPathLease] — The one active mutating turn allowed for a mastery path.
- `class TopicSourceKind(str, Enum)` [deeptutor/learning/models.py:TopicSourceKind] — What a learner may point a mastery goal at. Everything AVEN already holds for them is fair game: their library (``BOOK``), their notes (``NOTEBOOK``), an indexed corpus or one document inside it (``KNOWLEDGE_BASE`` / ``FILE``), and — added with the mastery goal rework — the working history t...
- `class TopicSource(BaseModel)` [deeptutor/learning/models.py:TopicSource] — One ordered source selected while designing a learning topic.
- `class TopicMetadata(BaseModel)` [deeptutor/learning/models.py:TopicMetadata] — Product-level identity around the deterministic learning aggregate.
- `class MasteryTopic(BaseModel)` [deeptutor/learning/models.py:MasteryTopic].
- `class LearnerMasteryOverride(BaseModel)` [deeptutor/learning/models.py:LearnerMasteryOverride] — Explicit learner claim that bypasses, but never impersonates, evidence.
- `class DeferredObjective(BaseModel)` [deeptutor/learning/models.py:DeferredObjective] — Learner asked to leave this objective for now without claiming mastery.
- `class TeachingPreference(BaseModel)` [deeptutor/learning/models.py:TeachingPreference] — An explicit path-local request, independent of other preferences.
- `class TeachingObservation(BaseModel)` [deeptutor/learning/models.py:TeachingObservation] — A teaching attempt or difficulty; never an assessment of mastery.
- `class LearnerProfile(BaseModel)` [deeptutor/learning/models.py:LearnerProfile] — Who is learning this goal — collected once, honoured every turn. An outline used to be designed from the goal and the materials alone, so the same "I want to learn linear algebra" produced the same route for a second-year undergraduate and for a backend engineer with six evenings. These are the t...
- `class ReadingProgressRecord(BaseModel)` [deeptutor/learning/models.py:ReadingProgressRecord] — One material's Reading progress in an account's learning records.
- `class ReadingActivityRecord(BaseModel)` [deeptutor/learning/models.py:ReadingActivityRecord] — One successful Reading-extension action, without source content.
- `class ReadingLearningRecords(BaseModel)` [deeptutor/learning/models.py:ReadingLearningRecords] — Account-scoped Reading summary for reporting surfaces.
- `class LearningProgress(BaseModel)` [deeptutor/learning/models.py:LearningProgress].
- `learner_has_topics() -> bool` [deeptutor/learning/navigation.py:learner_has_topics] — Whether this learner has any mastery topic worth navigating to. The mount gate for chat's navigation tools, so it runs on every ordinary chat turn. Probing the database file before opening a store keeps that gate from creating one for a learner who has never used a mastery path, and it fails clos...
- `topic_cards(*, query: str='', store: LearningStore | None=None) -> dict[str, Any]` [deeptutor/learning/navigation.py:topic_cards] — Every active topic the learner owns, with its module outline. ``query`` is matched against the topic's name, its goal and its module names, so "the stats course" and "the one with the Bayes lesson" both land. Matching happens here rather than in the model's head because the full atlas is what wou...
- `find_topic(path_id: str, *, store: LearningStore | None=None) -> dict[str, Any] | None` [deeptutor/learning/navigation.py:find_topic] — One topic's card, or ``None`` when nothing is stored under *path_id*. Used to validate a model-supplied id before it becomes a hand-off the learner can click: a card pointing at a path that does not exist would open an empty screen, and the model has no way to tell the difference without asking.
- `resolve_module(topic: dict[str, Any], module_ref: str) -> dict[str, Any] | None` [deeptutor/learning/navigation.py:resolve_module] — Match a module by id, by name, or by the position named in a phrase. A learner says "lesson 1", "第一课" or "the regression chapter"; a model relays whichever of those it holds. Accepting all of them here keeps that translation out of the tools and out of the prompt. Returning ``None`` on a miss is ...
- `async topic_sessions(path_id: str, *, store: LearningStore | None=None) -> list[dict[str, Any]]` [deeptutor/learning/navigation.py:topic_sessions] — The conversations held on one topic, most recently active first. Two stores answer this together: the mastery store knows which sessions are bound to the path (and which one holds its open question), the session store knows what each conversation is called and when it last moved. Neither is autho...
- `navigable_session_rows(rows: list[dict[str, Any]]) -> dict[str, Any]` [deeptutor/learning/navigation.py:navigable_session_rows] — Trim the REST session shape down to what a navigator needs. The atlas screen renders pins, archive state and creation dates; a model choosing which conversation to reopen needs the title, how alive it is, and a reminder of what was last said there. Archived conversations are dropped rather than l...
- `class ObjectiveRelationError(ValueError)` [deeptutor/learning/objective_relations.py:ObjectiveRelationError] — Raised when a mutation would leave an invalid objective graph.
- `class RelationRefs()` [deeptutor/learning/objective_relations.py:RelationRefs] — Request-local references carried alongside provisional objective ids.
- `normalize_refs(values: Iterable[Any] | None, *, label: str) -> list[str]` [deeptutor/learning/objective_relations.py:normalize_refs].
- `source_ref_map(sources: Iterable[TopicSource], aliases: Mapping[str, str] | None=None) -> dict[str, str]` [deeptutor/learning/objective_relations.py:source_ref_map] — Map request-local source aliases and durable source ids to durable ids.
- `validate_objective_relations(modules: Iterable[LearningModule], sources: Iterable[TopicSource]) -> None` [deeptutor/learning/objective_relations.py:validate_objective_relations].
- `resolve_relation_refs(modules: list[LearningModule], relation_refs: Mapping[str, RelationRefs], *, prerequisite_aliases: Mapping[str, str], source_aliases: Mapping[str, str], sources: Iterable[TopicSource]) -> None` [deeptutor/learning/objective_relations.py:resolve_relation_refs] — Resolve request-local refs into durable ids on the final module tree.
- `reorder_modules(modules: list[LearningModule], module_order: list[str]) -> list[LearningModule]` [deeptutor/learning/outline_revision.py:reorder_modules] — Reorder an existing module set without changing objective identity or content.
- `state_digest(progress: LearningProgress) -> str` [deeptutor/learning/outline_revision.py:state_digest].
- `exact_diff(before: Any, after: Any, path: str='') -> list[dict[str, Any]]` [deeptutor/learning/outline_revision.py:exact_diff] — JSON-pointer changes with exact old/new values, including additions/removals.
- `positional_label(index: int) -> str` [deeptutor/learning/pending.py:positional_label] — The label an option carries by its position: A, B, C, … then 27, 28, …
- `option_label_intent(options: list[str]) -> list[str] | None` [deeptutor/learning/pending.py:option_label_intent] — The A/B/C labels the caller *meant* to give, or ``None`` if unlabelled. "Meant to" is decided by two things together: every option carries a single-letter prefix, and the first one is ``A``. A leading letter alone is not evidence — ``"x - 1 = 0"`` matches the prefix pattern and would otherwise re...
- `canonical_labels(count: int) -> set[str]` [deeptutor/learning/pending.py:canonical_labels] — The label set a well-formed *count*-option question must carry.
- `parse_options(options: list[str]) -> dict[str, str]` [deeptutor/learning/pending.py:parse_options] — Map persisted option strings to their stable ``{label: body}`` form.
- `has_option_bodies(options: dict[str, str]) -> bool` [deeptutor/learning/pending.py:has_option_bodies] — Whether a choice map holds real answer text, not only A/B/C labels.
- `resolve_answer(answer: str, options: dict[str, str]) -> str` [deeptutor/learning/pending.py:resolve_answer] — Resolve a label, labelled option, or unique body to its stable label.
- `resolve_choice_submission(answer: str, options: dict[str, str]) -> str` [deeptutor/learning/pending.py:resolve_choice_submission] — Resolve a learner submission to the option label it picked, or ``""``. A learner typing into the composer instead of tapping the card writes ``"选C"``, ``"答案是 C"`` or the option body itself — none of which the label-only comparison could read, so a correct answer was graded wrong. Every form that ...
- `is_readable_choice_answer(answer: str, options: list[str] | dict[str, str]) -> bool` [deeptutor/learning/pending.py:is_readable_choice_answer] — Whether *answer* identifies exactly one option on a choice question. Composer text that is a clarifying question (or otherwise unmappable) must not be treated as a committed pick — see mastery gate stall #1004.
- `class PublicPendingOption()` [deeptutor/learning/pending.py:PublicPendingOption] — One learner-visible option; ``id`` and ``label`` are intentionally stable.
- `class PublicPendingQuestion()` [deeptutor/learning/pending.py:PublicPendingQuestion] — Learner-visible pending state, deliberately excluding the answer key.
- `public_pending_question(pending: PendingQuestion) -> PublicPendingQuestion` [deeptutor/learning/pending.py:public_pending_question] — Project persisted pending state without exposing ``expected_answer``.
- `path_display_name(progress: LearningProgress) -> str` [deeptutor/learning/policy.py:path_display_name] — What to call this path, everywhere it is named. A path's own :attr:`~deeptutor.learning.models.LearningProgress.name` wins. Without one the first module's name stands in, and failing that the storage id — the behaviour every surface implemented separately before this function existed, which is wh...
- `gate_threshold(kp_type: KnowledgeType) -> float` [deeptutor/learning/policy.py:gate_threshold] — The quantitative mastery bar for *kp_type* (qualitative types report their pass-display value so callers have a single number to show).
- `is_assessed_mastered(progress: LearningProgress, kp: KnowledgePoint) -> bool` [deeptutor/learning/policy.py:is_assessed_mastered] — Whether ``kp`` clears its mastery gate. * MEMORY / PROCEDURE: recency-weighted accuracy ≥ the type's threshold. * CONCEPT / DESIGN: a recorded qualitative pass (``mastery_assess``).
- `visual_achievements(progress: LearningProgress, kp_id: str) -> list[str]` [deeptutor/learning/policy.py:visual_achievements] — Independent source-verified visual tasks, separate from generic text scores.
- `learning_stage(progress: LearningProgress, kp_id: str) -> str` [deeptutor/learning/policy.py:learning_stage].
- `mastery_source(progress: LearningProgress, kp: KnowledgePoint) -> str` [deeptutor/learning/policy.py:mastery_source] — Return ``system`` or ``learner`` provenance for a cleared waypoint.
- `is_mastered(progress: LearningProgress, kp: KnowledgePoint) -> bool` [deeptutor/learning/policy.py:is_mastered] — Whether the route may advance past ``kp``. The deterministic assessed gate remains available through :func:`is_assessed_mastered`. An explicit learner claim may advance the route, but every public report exposes that different provenance.
- `display_mastery(progress: LearningProgress, kp: KnowledgePoint) -> float` [deeptutor/learning/policy.py:display_mastery] — A 0..1 number for the map UI. Qualitatively-mastered points show full; otherwise the recency-weighted accuracy stands in.
- `objective_status(progress: LearningProgress, kp: KnowledgePoint) -> str` [deeptutor/learning/policy.py:objective_status] — ``"mastered"`` | ``"learning"`` | ``"new"`` for one knowledge point.
- `due_reviews(progress: LearningProgress, *, now: float | None=None) -> list[ReviewTask]` [deeptutor/learning/policy.py:due_reviews] — Spaced-repetition tasks whose ``due_at`` has passed, highest forgetting risk first. Pure read over ``progress.review_queue`` (built by the scheduler).
- `class NextStep()` [deeptutor/learning/policy.py:NextStep] — What the tutor should do next, decided by the gate — not a stage cursor. ``action`` is advisory for the model's pedagogy; the binding fact is the objective and whether it is mastered. Values: * ``answer_pending`` — a posed question awaits the learner's answer. * ``review`` — a spaced-repetition i...
- `find_knowledge_point(progress: LearningProgress, kp_id: str) -> tuple[KnowledgePoint | None, str, str]` [deeptutor/learning/policy.py:find_knowledge_point] — Return ``(kp, module_id, module_name)`` for *kp_id*, or ``(None, "", "")``.
- `gate_kind(kp: KnowledgePoint) -> str` [deeptutor/learning/policy.py:gate_kind] — Which gate ``kp`` has to clear — ``qualitative`` or ``quantitative``. Public because the tutor's tools report it too: a quiz attempt on a qualitative objective moves ``mastery_levels`` without moving the gate, so every surface that shows a mastery number has to be able to say which kind of gate t...
- `next_objective(progress: LearningProgress, *, now: float | None=None, pending_session_id: str='') -> NextStep` [deeptutor/learning/policy.py:next_objective] — Decide the next thing to work on. Order of precedence: 1. an outstanding posed question (grade it before moving on); 2. a due spaced-repetition review (don't let mastered ground decay); 3. the first not-yet-mastered objective in module/KP order (the gate IS the cursor — mastered objectives are sk...
- `map_summary(progress: LearningProgress, *, now: float | None=None) -> dict` [deeptutor/learning/policy.py:map_summary] — A compact, render-ready snapshot of the whole path for the tutor's ``mastery_status`` tool and the dashboard.
- `objective_report(progress: LearningProgress, kp_id: str, *, now: float | None=None) -> dict | None` [deeptutor/learning/policy.py:objective_report] — Everything the engine knows about one objective, for review. ``map_summary`` stays deliberately thin because the tutor reads it on every turn; this is the opposite trade — the whole evidence trail behind a single objective, read only when someone opens it. ``None`` when *kp_id* is not on the path.
- `get_learning_prompts(language: str='zh') -> dict[str, Any]` [deeptutor/learning/prompts.py:get_learning_prompts] — Load localized Mastery Path LLM prompts.
- `prompt_text(language: str, path: str, default: str='') -> str` [deeptutor/learning/prompts.py:prompt_text].
- `notebook_generation_prompts(language: str, records_json: str) -> tuple[str, str]` [deeptutor/learning/prompts.py:notebook_generation_prompts].
- `topic_generation_prompts(language: str, *, name: str, goal: str, sources_json: str, module_limit: int=8, must_cover: list[str] | None=None) -> tuple[str, str]` [deeptutor/learning/prompts.py:topic_generation_prompts].
- `default_module_name(language: str, index: int) -> str` [deeptutor/learning/prompts.py:default_module_name].
- `attempt_number(progress: LearningProgress, knowledge_point_id: str) -> int` [deeptutor/learning/question_card.py:attempt_number] — Which attempt on this objective the next answer will be (1-based). Counted from the durable attempt log rather than tracked separately: a question posed twice because a turn was interrupted must not inflate it.
- `build_question_card(pending: PendingQuestion, *, objective_name: str='', attempt: int=1) -> dict[str, Any]` [deeptutor/learning/question_card.py:build_question_card] — The pause payload for one posed mastery question. Never carries ``expected_answer`` or ``explanation``: both are withheld until the answer is committed, and this payload is rendered to the learner.
- `build_grade_result(*, question_id: str, is_correct: bool | None, learner_answer: str, correct_label: str, choice_options: dict[str, str], explanation: str, result: str='', independent: bool | None=None, final: bool=True, needs_clarification: bool=False, feedback: str='', confidence: float | None=None) -> dict[str, Any]` [deeptutor/learning/question_card.py:build_grade_result] — What the answered card shows once the gate has ruled on it. Safe to send now and only now: the expected answer and the explanation are the answer key, withheld while the question is open and released the moment it is graded — which is exactly when they are worth reading.
- `validate_desired_retention(value: float) -> float` [deeptutor/learning/scheduler.py:validate_desired_retention].
- `class RetentionScheduler(Protocol)` [deeptutor/learning/scheduler.py:RetentionScheduler] — Pluggable retention model. The default baseline is exponential forgetting with type-specific cold-start priors — not a calibrated FSRS fit.
- `review_sort_key(task: ReviewTask, *, now: float) -> tuple[float, float, int]` [deeptutor/learning/scheduler.py:review_sort_key] — Higher forgetting risk, then more overdue, then lower type/error priority.
- `class SpacedRepetitionScheduler()` [deeptutor/learning/scheduler.py:SpacedRepetitionScheduler].
- `class AssessmentUnavailable(ValueError)` [deeptutor/learning/semantic_assessment.py:AssessmentUnavailable].
- `class Verdict(BaseModel)` [deeptutor/learning/semantic_assessment.py:Verdict].
- `fingerprint(value) -> str` [deeptutor/learning/semantic_assessment.py:fingerprint].
- `question_contract(question)` [deeptutor/learning/semantic_assessment.py:question_contract].
- `exact_verdict(question, answer)` [deeptutor/learning/semantic_assessment.py:exact_verdict].
- `async judge_answers(config, items)` [deeptutor/learning/semantic_assessment.py:judge_answers].
- `async bind_question(store, progress, question, config=None)` [deeptutor/learning/semantic_assessment.py:bind_question].
- `async bind_questions(store, progress, questions, config=None)` [deeptutor/learning/semantic_assessment.py:bind_questions] — One bounded source check for up to four exact contracts, with shared images.
- `validate_question(store, progress, question)` [deeptutor/learning/semantic_assessment.py:validate_question].
- `assign_objective_identities(progress: LearningProgress, modules: list[LearningModule], *, identity_mode: str) -> dict[str, list[str] | str]` [deeptutor/learning/service.py:assign_objective_identities] — Rewrite *modules* in place so IDs never inherit unrelated evidence. ``semantic`` (full replace) preserves an ID only when ``(name, type)`` is unique in both maps. ``explicit`` (targeted revise / topic edits) keeps caller-supplied IDs unless the same ID now names different content.
- `class MasteryInteractionError(RuntimeError)` [deeptutor/learning/service.py:MasteryInteractionError] — Base error for invalid durable question lifecycle transitions.
- `class NoPendingInteractionError(MasteryInteractionError)` [deeptutor/learning/service.py:NoPendingInteractionError] — Raised when grading or resuming without an outstanding question.
- `class StaleInteractionError(MasteryInteractionError)` [deeptutor/learning/service.py:StaleInteractionError] — Raised when a caller submits an answer for a superseded question.
- `class LearningService()` [deeptutor/learning/service.py:LearningService].
- `class LearningStoreError(RuntimeError)` [deeptutor/learning/storage.py:LearningStoreError] — Base error for durable mastery state operations.
- `class LearningConflictError(LearningStoreError)` [deeptutor/learning/storage.py:LearningConflictError] — Raised when a stale aggregate revision attempts to overwrite a path.
- `class PathLeaseConflictError(LearningStoreError)` [deeptutor/learning/storage.py:PathLeaseConflictError] — Raised when another turn already owns a path's mutation lease.
- `class LearningTransaction()` [deeptutor/learning/storage.py:LearningTransaction] — Unit-of-work over one locked ``LearningProgress`` aggregate. Domain services mutate :attr:`progress`, call :meth:`touch`, update any interaction rows, and enqueue public events. The store commits all of it with one revision bump or rolls everything back.
- `class LearningStore()` [deeptutor/learning/storage.py:LearningStore] — Workspace-scoped transactional store for Mastery Path state.
- `class TeachingUpdate(BaseModel)` [deeptutor/learning/teaching.py:TeachingUpdate].
- `parse_teaching_updates(raw: list[dict], learner_message: str) -> list[TeachingUpdate]` [deeptutor/learning/teaching.py:parse_teaching_updates].
- `apply_teaching_updates(profile: LearnerProfile, updates: list[TeachingUpdate], objective_ids: set[str], *, session_id: str, turn_id: str) -> dict` [deeptutor/learning/teaching.py:apply_teaching_updates] — Return changed profile fields; omitted entries are never overwritten.
- `teaching_guidance(profile: LearnerProfile, knowledge_point_id: str, *, include_history: bool=False) -> dict` [deeptutor/learning/teaching.py:teaching_guidance] — Deliver explicit path preferences and only relevant objective notes.
- `class TopicGenerationError(RuntimeError)` [deeptutor/learning/topic_generation.py:TopicGenerationError].
- `source_documents(source: TopicSource) -> list[str]` [deeptutor/learning/topic_generation.py:source_documents] — The document names a grounded source says it holds. Written by :func:`_ground_knowledge_base_source` and read by both the prompt payload and the coverage report, so "what the model was shown" and "what the route is measured against" are the same list.
- `async ground_topic_sources(*, name: str, goal: str, sources: list[TopicSource]) -> list[TopicSource]` [deeptutor/learning/topic_generation.py:ground_topic_sources].
- `materialize_modules(path_id: str, raw_modules: list[dict[str, Any]], *, strict: bool=False, existing_module_ids: set[str] | None=None, existing_objective_ids: set[str] | None=None, existing_objective_counts: dict[str, int] | None=None, discarded_modules: list[dict[str, Any]] | None=None, module_limit: int=DEFAULT_MODULE_LIMIT) -> list[LearningModule]` [deeptutor/learning/topic_generation.py:materialize_modules] — Validate and normalize a route while keeping existing entity identity. Draft generation is intentionally forgiving because model JSON can contain one malformed item among otherwise useful content. User-confirmed routes use ``strict=True`` so saving can never report success after silently dropping...
- `module_limit_for(sources: list[TopicSource]) -> int` [deeptutor/learning/topic_generation.py:module_limit_for] — How many regions this material can justify. A goal-only route wants a handful of regions; a knowledge base holding fourteen documents cannot be covered by eight, and squeezing it into eight is what made a generated route look like it had ignored most of the library. One region per document is the...
- `async generate_topic_draft(*, name: str, goal: str, sources: list[TopicSource], language: str, must_cover: list[str] | None=None) -> dict[str, Any]` [deeptutor/learning/topic_generation.py:generate_topic_draft].
- `class TopicMaterial()` [deeptutor/learning/topic_materials.py:TopicMaterial] — One row of the topic-materials manifest. ``sid`` is empty for materials that are searched rather than read (a knowledge base), and for materials that could not be loaded. Only rows with a ``sid`` reach ``source_index``.
- `class TopicMaterials()` [deeptutor/learning/topic_materials.py:TopicMaterials].
- `build_topic_materials(sources: Iterable[Any]) -> TopicMaterials` [deeptutor/learning/topic_materials.py:build_topic_materials] — Resolve a topic's persisted sources into readable / searchable rows. Synchronous storage I/O — call it off the event loop. One unloadable source degrades to an ``unavailable`` row and never takes the turn down with it: tutoring that silently loses a material is worse than tutoring that says so.
- `render_topic_manifest(materials: TopicMaterials) -> tuple[str, dict[str, str]]` [deeptutor/learning/topic_materials.py:render_topic_manifest] — Render the manifest block and the ``read_source`` index. The closing rule is the whole point of the block: an unreadable material must be *named* as unreadable, so the tutor answers "I can see the outline but not the text" instead of asserting it has read a book it never saw.
- `async suggest_topic_name(goal: str, *, source_labels: list[str] | None=None, language: str='') -> str` [deeptutor/learning/topic_naming.py:suggest_topic_name] — A short name for this goal, or ``""`` when one could not be written. ``""`` is a real answer, not an error: the caller already has a fallback, and a goal that cannot be named still has to be creatable.
- `normalized_answer(value: str) -> str` [deeptutor/learning/visual_practice.py:normalized_answer].
- `visual_hint_count(value: Any) -> int` [deeptutor/learning/visual_practice.py:visual_hint_count] — Normalize explicit assistance before resolving any source or image.
- `visual_request_schema() -> dict[str, Any]` [deeptutor/learning/visual_practice.py:visual_request_schema] — The same typed visual contract for single cards and grouped leaves.
- `prepare_visual(request: dict[str, Any], *, expected_answer: str, options: dict[str, str], attached_kbs: list[str] | None=None, inspected_image_hashes: list[str] | None=None) -> tuple[dict[str, Any], list[str]]` [deeptutor/learning/visual_practice.py:prepare_visual].
- `public_visual(context: dict[str, Any]) -> dict[str, Any]` [deeptutor/learning/visual_practice.py:public_visual].
- `account_for_recent_assistance(context: dict[str, Any], attempts, kp_id: str) -> dict[str, Any]` [deeptutor/learning/visual_practice.py:account_for_recent_assistance] — Use the existing retention session boundary, not a visual scheduler.
- `verified_visual_images(pending) -> list[dict]` [deeptutor/learning/visual_practice.py:verified_visual_images] — Revalidate the original visual authority and return its current pixels.
- `evaluate_visual(pending, answer: str) -> tuple[str, str]` [deeptutor/learning/visual_practice.py:evaluate_visual] — Return (result, diagnosis); uncertainty produces no mastery evidence.
- `async get(self) -> TopicSignal` [deeptutor/learning/event_hub.py:TopicSubscription.get].
- `subscribe(self, path_id: str, *, scope: str='default') -> TopicSubscription` [deeptutor/learning/event_hub.py:MasteryTopicEventHub.subscribe].
- `publish(self, path_id: str, revision: int, reason: str='topic.changed', *, scope: str='default') -> None` [deeptutor/learning/event_hub.py:MasteryTopicEventHub.publish].
- `save(self, progress: LearningProgress) -> None` [deeptutor/learning/service.py:LearningService.save].
- `load(self, book_id: str) -> LearningProgress | None` [deeptutor/learning/storage.py:LearningStore.load].
- `save(self, progress: LearningProgress) -> None` [deeptutor/learning/storage.py:LearningStore.save].

### Mastery gates, revisions and interaction ownership

`[deeptutor/learning/mastery.py:compute_mastery]` uses the latest five outcomes, clamped partial credit and recency weights 0.5/0.7/0.85/0.95/1.0; one/two outcomes cap mastery at 0.5/0.8. `[deeptutor/learning/policy.py:is_assessed_mastered]` first requires all visual tasks to be independently verified without hints; memory/procedure then require 0.9, concept/design require recorded qualitative pass. `[deeptutor/learning/policy.py:is_mastered]` also admits an explicit learner override, and mastery_source exposes that different provenance. A blanket claim that the system threshold is the only route forward would be incorrect.

`[deeptutor/learning/storage.py:LearningTransaction]` commits aggregate mutations, interaction rows and public events with one revision bump or rolls them all back. LearningStore compare-and-swap rejects stale versions with LearningConflictError; PathLeaseConflictError identifies another owning turn/session. The durable mastery_interactions table owns question lifecycle/idempotency while pending_question remains a compatibility projection. Registered/awaiting_input/answered are active states; graded and abandoned are terminal self-only transitions.

`[deeptutor/learning/pending.py:public_pending_question]` strips server-only expected answers. The event hub is a thread-safe wake-up optimization; SQLite events remain replay authority.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.book.context`: `deeptutor.book.context`. Import evidence: [deeptutor/learning/topic_materials.py](../../deeptutor/learning/topic_materials.py).
- `deeptutor.book.storage`: `deeptutor.book.storage`. Import evidence: [deeptutor/learning/topic_materials.py](../../deeptutor/learning/topic_materials.py).
- `deeptutor.co_writer.storage`: `deeptutor.co_writer.storage`. Import evidence: [deeptutor/learning/topic_materials.py](../../deeptutor/learning/topic_materials.py).
- `deeptutor.core.assessment`: `deeptutor.core.assessment`. Import evidence: [deeptutor/learning/assessment.py](../../deeptutor/learning/assessment.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/learning/lesson_evidence.py](../../deeptutor/learning/lesson_evidence.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/learning/lesson_evidence.py](../../deeptutor/learning/lesson_evidence.py).
- `deeptutor.services.config`: `deeptutor.services.config`. Import evidence: [deeptutor/learning/prompts.py](../../deeptutor/learning/prompts.py).
- `deeptutor.services.file_io`: `deeptutor.services.file_io`. Import evidence: [deeptutor/learning/migration.py](../../deeptutor/learning/migration.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.factory`, `deeptutor.services.llm.capabilities`, `deeptutor.services.llm.config`, `deeptutor.services.llm.image_replay`, `deeptutor.services.llm`. Import evidence: [deeptutor/learning/lesson_evidence.py](../../deeptutor/learning/lesson_evidence.py).
- `deeptutor.services.model_selection`: `deeptutor.services.model_selection.tasks`. Import evidence: [deeptutor/learning/topic_naming.py](../../deeptutor/learning/topic_naming.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook`. Import evidence: [deeptutor/learning/topic_materials.py](../../deeptutor/learning/topic_materials.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/learning/storage.py](../../deeptutor/learning/storage.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt`, `deeptutor.services.prompt.lookup`, `deeptutor.services.prompt.language`. Import evidence: [deeptutor/learning/lesson_evidence.py](../../deeptutor/learning/lesson_evidence.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.source_pages`, `deeptutor.services.rag.embedding_signature`, `deeptutor.services.rag.index_versioning`, `deeptutor.services.rag.pipelines.llamaindex.pipeline`, `deeptutor.services.rag.pipelines.llamaindex.retrievers`, `deeptutor.services.rag.kb_paths`, `deeptutor.services.rag.source_visuals`. Import evidence: [deeptutor/learning/lesson_evidence.py](../../deeptutor/learning/lesson_evidence.py).
- `deeptutor.services.session`: `deeptutor.services.session`, `deeptutor.services.session.source_inventory`. Import evidence: [deeptutor/learning/assessment.py](../../deeptutor/learning/assessment.py).
- `deeptutor.services.settings`: `deeptutor.services.settings.interface_settings`. Import evidence: [deeptutor/learning/topic_naming.py](../../deeptutor/learning/topic_naming.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.knowledge`, `deeptutor.services.workspace.context`. Import evidence: [deeptutor/learning/lesson_evidence.py](../../deeptutor/learning/lesson_evidence.py).
- `deeptutor.tools.rag_tool`: `deeptutor.tools.rag_tool`. Import evidence: [deeptutor/learning/topic_generation.py](../../deeptutor/learning/topic_generation.py).
- `deeptutor.utils.document_extractor`: `deeptutor.utils.document_extractor`. Import evidence: [deeptutor/learning/topic_generation.py](../../deeptutor/learning/topic_generation.py).
- `deeptutor.utils.json_parser`: `deeptutor.utils.json_parser`. Import evidence: [deeptutor/learning/topic_generation.py](../../deeptutor/learning/topic_generation.py).
- `deeptutor.utils.text_display`: `deeptutor.utils.text_display`. Import evidence: [deeptutor/learning/pending.py](../../deeptutor/learning/pending.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py), [deeptutor/book/inputs.py](../../deeptutor/book/inputs.py), [deeptutor/capabilities/mastery/binding.py](../../deeptutor/capabilities/mastery/binding.py), [deeptutor/capabilities/mastery/capability.py](../../deeptutor/capabilities/mastery/capability.py), [deeptutor/capabilities/mastery/choices.py](../../deeptutor/capabilities/mastery/choices.py), [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py), [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py), [deeptutor/capabilities/mastery/tools.py](../../deeptutor/capabilities/mastery/tools.py), [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py), [deeptutor/tools/mastery_nav.py](../../deeptutor/tools/mastery_nav.py).

## Invariants

Study suggestions read due paths through `LearningStore.read_due_review_snapshots` in the current content workspace. The read opens the existing V2 database in SQLite read-only mode. It selects active paths with due repetition state and skips paths with an unfinished question. The application signal reader then validates objective membership, deferred state and available declared sources. The schedule deadline and anchor identify an occurrence. The latest evidence ID and time remain separate. A targeted recheck resolves the named path directly.

`LearningStore.read_study_review_objective` resolves one objective in the existing scoped V2 database for a private review pin. It reads the current objective name, the path name, the named evidence identity, and required source availability from one read-only transaction. The selected reference can remain readable as the schedule advances. A missing exact evidence row, an archived path, or an unavailable required source withholds its content projection.

- Learning identity resolves explicit path then selected book then session-owned fallback. Pending public projections omit expected answers. Assessment identity is (origin_type, origin_ref, turn_id, question_id); immutable attempts accompany the latest review projection. Objective relation metadata is validated but does not itself gate learning/retrieval.

## Side Effects

- Persists topic/progress/attempt/evidence/interaction/review data transactionally; publishes wake-up signals after durable changes. Lesson/topic generation calls authorized retrieval/models without holding a write transaction across network calls. Migrations archive/copy legacy stores before removing live old artifacts.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/learning/__init__.py deeptutor/learning/assessment.py deeptutor/learning/event_hub.py deeptutor/learning/grading.py deeptutor/learning/identity.py deeptutor/learning/lesson_evidence.py deeptutor/learning/mastery.py deeptutor/learning/migration.py deeptutor/learning/models.py deeptutor/learning/navigation.py deeptutor/learning/objective_relations.py deeptutor/learning/outline_revision.py deeptutor/learning/pending.py deeptutor/learning/policy.py deeptutor/learning/prompts deeptutor/learning/prompts.py deeptutor/learning/question_card.py deeptutor/learning/scheduler.py deeptutor/learning/semantic_assessment.py deeptutor/learning/service.py deeptutor/learning/storage.py deeptutor/learning/teaching.py deeptutor/learning/topic_generation.py deeptutor/learning/topic_materials.py deeptutor/learning/topic_naming.py deeptutor/learning/visual_practice.py`. These commands are documented, not executed here.
