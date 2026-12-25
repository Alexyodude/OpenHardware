# OpenHardware - a skip in CI for want of something CI has is a failure.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""$OH_CI_HAS is a pattern naming what a CI job fetched or was given. A test
that skips there for want of one of those did not check what the job is for,
and a skip is green, so it is reported as a failure (OH-669).

Unset, as in every local run, this changes nothing. A module skipped whole
while pytest collects it is not seen here.
"""

import os
import re

import pytest


def names_held_material(reason: str, held: str) -> bool:
    """`held` is $OH_CI_HAS. Empty matches nothing."""
    return bool(held) and re.search(held, reason) is not None


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    report = yield
    # An xfail is reported as skipped too, and carries `wasxfail`.
    if report.skipped and not hasattr(report, "wasxfail"):
        reason = report.longrepr[2]
        if names_held_material(reason, os.environ.get("OH_CI_HAS", "")):
            report.outcome = "failed"
            report.longrepr = f"CI says it has this, and the test skipped: {reason}"
    return report
