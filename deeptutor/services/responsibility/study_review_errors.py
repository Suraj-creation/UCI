"""Errors returned by the owner-held study-review store."""


class StudyReviewConflict(RuntimeError):
    """A command or result revision cannot be applied."""


class StudyReviewNotFound(RuntimeError):
    """The requested review is not available to this actor."""
