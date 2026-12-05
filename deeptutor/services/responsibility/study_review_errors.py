"""Errors returned by the owner-held study-review store."""


class StudyReviewConflict(RuntimeError):
    """A command or result revision cannot be applied."""


class StudyReviewCapacity(StudyReviewConflict):
    """The owner already has the most open items of this kind."""


class StudyReviewMaintenanceError(StudyReviewConflict):
    """The current maintenance cut could not be fenced or verified."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class StudyReviewNotFound(RuntimeError):
    """The requested review is not available to this actor."""


class StudyReviewUnavailable(RuntimeError):
    """The store cannot be opened right now; a later open may succeed.

    ``reason`` is a short code for the availability report, for example ``store_busy``.
    """

    def __init__(self, reason: str = "store_busy"):
        super().__init__(reason)
        self.reason = reason
