# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

"""
Conventional Django app view entry points for Issue and Epic APIs.

These classes are re-exported from the established Plane API implementation so
the new ``plane.issues`` app presents the expected ``views.py`` surface.
"""

from plane.app.views import (
    EpicIssueDetailEndpoint,
    EpicIssueListEndpoint,
    EpicIssuesEndpoint,
    EpicPaginatedViewSet,
    EpicViewSet,
    IssueDetailEndpoint,
    IssueListEndpoint,
    IssuePaginatedViewSet,
    IssueViewSet,
    SubIssuesEndpoint,
)

__all__ = [
    "EpicIssueDetailEndpoint",
    "EpicIssueListEndpoint",
    "EpicIssuesEndpoint",
    "EpicPaginatedViewSet",
    "EpicViewSet",
    "IssueDetailEndpoint",
    "IssueListEndpoint",
    "IssuePaginatedViewSet",
    "IssueViewSet",
    "SubIssuesEndpoint",
]

