# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

"""
Conventional Django app model entry points for Issue and Epic.

Plane's canonical data models continue to live in ``plane.db.models``.
This module provides the standard ``models.py`` surface for the issues app.
"""

from plane.db.models import Epic, Issue

__all__ = ["Epic", "Issue"]

