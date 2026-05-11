"""Tests for github-digest formatting logic."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from main import format_digest


FAKE_USER = {"login": "testuser"}


def test_empty_digest():
    result = format_digest(FAKE_USER, [], [], [], [], 24)
    assert "testuser" in result
    assert "All clear" in result


def test_notifications_grouping():
    notifications = [
        {"reason": "mention", "repository": {"full_name": "org/repo"}, "subject": {"title": "Bug: something broken"}},
        {"reason": "mention", "repository": {"full_name": "org/repo"}, "subject": {"title": "Feature: cool thing"}},
        {"reason": "review_requested", "repository": {"full_name": "org/repo2"}, "subject": {"title": "Add feature X"}},
    ]
    result = format_digest(FAKE_USER, notifications, [], [], [], 24)
    assert "Notifications (3)" in result
    assert "mention" in result
    assert "review_requested" in result


def test_review_requests():
    prs = [
        {
            "number": 42,
            "title": "Add cool feature",
            "html_url": "https://github.com/org/repo/pull/42",
            "repository_url": "https://api.github.com/repos/org/repo",
        }
    ]
    result = format_digest(FAKE_USER, [], [], prs, [], 24)
    assert "Review Requests (1)" in result
    assert "#42" in result
    assert "Add cool feature" in result


def test_assigned_issues():
    issues = [
        {
            "number": 7,
            "title": "Fix the login bug",
            "repository_url": "https://api.github.com/repos/org/repo",
        }
    ]
    result = format_digest(FAKE_USER, [], issues, [], [], 24)
    assert "Assigned Issues (1)" in result
    assert "#7" in result


def test_authored_prs_draft():
    prs = [
        {
            "number": 99,
            "title": "WIP: refactor auth",
            "draft": True,
            "repository_url": "https://api.github.com/repos/org/repo",
        }
    ]
    result = format_digest(FAKE_USER, [], [], [], prs, 24)
    assert "Your Open PRs (1)" in result
    assert "[DRAFT]" in result


def test_hours_shown():
    result = format_digest(FAKE_USER, [], [], [], [], 48)
    assert "last 48h" in result


def test_truncation_at_five():
    prs = [
        {
            "number": i,
            "title": f"PR number {i}",
            "draft": False,
            "repository_url": "https://api.github.com/repos/org/repo",
        }
        for i in range(8)
    ]
    result = format_digest(FAKE_USER, [], [], [], prs, 24)
    assert "and 3 more" in result
