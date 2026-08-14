"""Behavioral tests for Assetboard's local file inspection."""

import hashlib

from assetboard import config, service


def test_inspect_marks_a_locked_present_asset_with_an_allowed_extension_as_declared(
    tmp_path,
) -> None:
    """An explicit local asset must report observed file facts and declared review state only."""
    root = tmp_path / "assets"
    artwork = root / "artwork"
    artwork.mkdir(parents=True)
    content = b"fictional-png-bytes"
    (artwork / "front-cover.png").write_bytes(content)
    plan = config.AssetPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared release-asset handoff requirements.",
        ),
        assets=(
            config.Asset(
                id="front-cover",
                position=1,
                relative_path="artwork/front-cover.png",
                role="Front cover",
                allowed_extensions=(".png",),
                state="locked",
                notes="",
            ),
        ),
    )

    assessment = service.inspect(plan, root)

    assert assessment.status == "declared"
    assert assessment.assets[0].observed_status == "present"
    assert assessment.assets[0].bytes == len(content)
    assert assessment.assets[0].sha256 == hashlib.sha256(content).hexdigest()


def test_inspect_marks_a_missing_declared_asset_incomplete(tmp_path) -> None:
    """A missing file must remain distinct from an asset that merely needs review."""
    root = tmp_path / "assets"
    root.mkdir()
    plan = config.AssetPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared release-asset handoff requirements.",
        ),
        assets=(
            config.Asset(
                id="front-cover",
                position=1,
                relative_path="artwork/front-cover.png",
                role="Front cover",
                allowed_extensions=(".png",),
                state="locked",
                notes="",
            ),
        ),
    )

    assessment = service.inspect(plan, root)

    assert assessment.status == "incomplete"
    assert assessment.assets[0].observed_status == "missing"
    assert assessment.missing_asset_ids == ("front-cover",)


def test_inspect_reports_a_present_asset_with_a_disallowed_declared_extension(tmp_path) -> None:
    """A file can exist yet still be unsuitable for its own written extension contract."""
    root = tmp_path / "assets"
    artwork = root / "artwork"
    artwork.mkdir(parents=True)
    (artwork / "front-cover.jpg").write_bytes(b"fictional-jpg-bytes")
    plan = config.AssetPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared release-asset handoff requirements.",
        ),
        assets=(
            config.Asset(
                id="front-cover",
                position=1,
                relative_path="artwork/front-cover.jpg",
                role="Front cover",
                allowed_extensions=(".png",),
                state="locked",
                notes="",
            ),
        ),
    )

    assessment = service.inspect(plan, root)

    assert assessment.status == "incomplete"
    assert assessment.assets[0].observed_status == "extension_mismatch"
    assert assessment.extension_mismatch_asset_ids == ("front-cover",)


def test_inspect_keeps_a_present_unlocked_asset_incomplete(tmp_path) -> None:
    """A valid file remains a declared review gap until its state is locked."""
    root = tmp_path / "assets"
    artwork = root / "artwork"
    artwork.mkdir(parents=True)
    (artwork / "front-cover.png").write_bytes(b"fictional-png-bytes")
    plan = config.AssetPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared release-asset handoff requirements.",
        ),
        assets=(
            config.Asset(
                id="front-cover",
                position=1,
                relative_path="artwork/front-cover.png",
                role="Front cover",
                allowed_extensions=(".png",),
                state="review",
                notes="Confirm typography is final.",
            ),
        ),
    )

    assessment = service.inspect(plan, root)

    assert assessment.status == "incomplete"
    assert assessment.assets[0].observed_status == "present"
    assert assessment.unresolved_asset_ids == ("front-cover",)


def test_inspect_refuses_to_hash_a_declared_asset_symlinked_outside_the_selected_root(
    tmp_path,
) -> None:
    """A relative plan path must not gain read access outside the explicit root via a symlink."""
    root = tmp_path / "assets"
    artwork = root / "artwork"
    artwork.mkdir(parents=True)
    outside_file = tmp_path / "outside.png"
    outside_file.write_bytes(b"outside-root")
    (artwork / "front-cover.png").symlink_to(outside_file)
    plan = config.AssetPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared release-asset handoff requirements.",
        ),
        assets=(
            config.Asset(
                id="front-cover",
                position=1,
                relative_path="artwork/front-cover.png",
                role="Front cover",
                allowed_extensions=(".png",),
                state="locked",
                notes="",
            ),
        ),
    )

    assessment = service.inspect(plan, root)

    assert assessment.status == "incomplete"
    assert assessment.assets[0].observed_status == "outside_root"
    assert assessment.assets[0].sha256 is None
    assert assessment.outside_root_asset_ids == ("front-cover",)
