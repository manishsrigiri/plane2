# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

"""
Conventional Django app URL entry point for Issue and Epic APIs.

The concrete route definitions continue to live in ``plane.app.urls.issue``.
This app-level ``urls.py`` keeps the project organized around a dedicated
issues app without changing any endpoint paths.
"""

from django.urls import include, path

urlpatterns = [
    path("", include("plane.app.urls.issue")),
]

