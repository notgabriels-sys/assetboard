"""Behavioral tests for declared release-asset plan parsing."""

import pytest

from assetboard import config


def test_validate_relative_path_accepts_a_normal_posix_asset_path() -> None:
    """A plan may point to a file only through an explicit relative path."""
    assert config.validate_relative_path("artwork/front-cover.png") == "artwork/front-cover.png"


def test_validate_relative_path_rejects_parent_directory_traversal() -> None:
    """A declaration cannot escape the explicitly selected asset root."""
    with pytest.raises(ValueError, match="safe POSIX-relative"):
        config.validate_relative_path("artwork/../outside.png")


def test_load_plan_returns_declared_asset_contracts(tmp_path) -> None:
    """A valid asset plan must retain the role, review state, and accepted extensions."""
    plan_path = tmp_path / "asset-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared release-asset handoff requirements."

[[assets]]
id = "front-cover"
position = 1
relative_path = "artwork/front-cover.png"
role = "Front cover"
allowed_extensions = [".png", ".jpg"]
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    plan = config.load_plan(plan_path)

    assert plan.release.title == "Example transmission"
    assert plan.assets[0].relative_path == "artwork/front-cover.png"
    assert plan.assets[0].allowed_extensions == (".png", ".jpg")
    assert plan.assets[0].state == "locked"


def test_load_plan_rejects_asset_ids_that_only_differ_by_case(tmp_path) -> None:
    """The exported inventory needs a stable case-insensitively unique asset ID."""
    plan_path = tmp_path / "asset-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared release-asset handoff requirements."

[[assets]]
id = "front-cover"
position = 1
relative_path = "artwork/front-cover.png"
role = "Front cover"
allowed_extensions = [".png"]
state = "locked"
notes = ""

[[assets]]
id = "FRONT-COVER"
position = 2
relative_path = "artwork/back-cover.png"
role = "Back cover"
allowed_extensions = [".png"]
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unique"):
        config.load_plan(plan_path)


def test_load_plan_rejects_an_asset_with_no_declared_allowed_extension(tmp_path) -> None:
    """The actual filename extension cannot be assessed without a declared accepted set."""
    plan_path = tmp_path / "asset-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared release-asset handoff requirements."

[[assets]]
id = "front-cover"
position = 1
relative_path = "artwork/front-cover.png"
role = "Front cover"
allowed_extensions = []
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="allowed_extensions"):
        config.load_plan(plan_path)


def test_load_plan_rejects_noncontiguous_asset_positions(tmp_path) -> None:
    """A handoff matrix must have a complete declared review order."""
    plan_path = tmp_path / "asset-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared release-asset handoff requirements."

[[assets]]
id = "front-cover"
position = 1
relative_path = "artwork/front-cover.png"
role = "Front cover"
allowed_extensions = [".png"]
state = "locked"
notes = ""

[[assets]]
id = "back-cover"
position = 3
relative_path = "artwork/back-cover.png"
role = "Back cover"
allowed_extensions = [".png"]
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="positions must be contiguous"):
        config.load_plan(plan_path)


def test_load_plan_rejects_an_unknown_asset_review_state(tmp_path) -> None:
    """An unknown state cannot silently imply that an asset was reviewed."""
    plan_path = tmp_path / "asset-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared release-asset handoff requirements."

[[assets]]
id = "front-cover"
position = 1
relative_path = "artwork/front-cover.png"
role = "Front cover"
allowed_extensions = [".png"]
state = "archived"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="state"):
        config.load_plan(plan_path)
