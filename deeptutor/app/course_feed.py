"""Run subscribed feed checks under the existing AVEN background leader."""

import logging
import sqlite3

from deeptutor.services.course_feed import FeedUnavailable
from deeptutor.services.courses import CourseNotFoundError, get_course_service
from deeptutor.services.responsibility.access import AccessError


def check_subscribed_courses(feed, access):
    try:
        scopes = feed.subscriptions()
    except (FeedUnavailable, OSError, sqlite3.Error):
        logging.getLogger(__name__).warning("Course feed subscription state unavailable")
        return
    for scope in scopes:
        owner, workspace, course_id = scope
        try:
            with access.current_account(owner, workspace, write=True):
                if get_course_service().get(course_id).status == "active":
                    feed.check(scope)
        except (AccessError, CourseNotFoundError, FeedUnavailable, OSError, sqlite3.Error):
            continue
