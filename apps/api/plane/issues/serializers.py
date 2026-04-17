# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

"""
Conventional Django app serializer entry points for Issue and Epic APIs.

The implementations are re-exported from the existing serializer modules so
current API behavior remains unchanged while the issues app exposes the
expected ``serializers.py`` interface.
"""

from plane.app.serializers import (
    IssueCreateSerializer,
    IssueDetailSerializer,
    IssueListDetailSerializer,
    IssueLiteSerializer,
    IssueSerializer,
)

EpicCreateSerializer = IssueCreateSerializer
EpicDetailSerializer = IssueDetailSerializer
EpicListDetailSerializer = IssueListDetailSerializer
EpicSerializer = IssueSerializer

__all__ = [
    "EpicCreateSerializer",
    "EpicDetailSerializer",
    "EpicListDetailSerializer",
    "EpicSerializer",
    "IssueCreateSerializer",
    "IssueDetailSerializer",
    "IssueListDetailSerializer",
    "IssueLiteSerializer",
    "IssueSerializer",
]

