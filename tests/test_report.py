"""Behavioral tests for Assetboard review outputs."""

import hashlib
import json

import pytest

from assetboard import config, report, service


def test_render_markdown_states_observed_file_boundary_and_asset_facts(tmp_path) -> None:
    """The human handoff must show observed facts without claiming visual approval."""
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

    handoff = report.render_markdown(plan, service.inspect(plan, root))

    assert "DECLARED ASSET INVENTORY" in handoff
    assert "ACTUAL VISUAL CONTENT" in handoff
    assert (
        "| 1 | front-cover | Front cover | artwork/front-cover.png | .png | locked | present |"
        in handoff
    )
    assert hashlib.sha256(content).hexdigest() in handoff


def test_render_csv_exports_observed_asset_facts_and_declared_contract(tmp_path) -> None:
    """The portable inventory must retain both declared and observed values."""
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
                allowed_extensions=(".png", ".jpg"),
                state="locked",
                notes="",
            ),
        ),
    )

    content = report.render_csv(plan, service.inspect(plan, root))

    assert content.splitlines()[0] == (
        "position,id,role,relative_path,allowed_extensions,state,observed_status,"
        "observed_extension,bytes,sha256,notes"
    )
    assert (
        "1,front-cover,Front cover,artwork/front-cover.png,.png .jpg,locked,present,.png,"
        in content
    )


def test_write_bundle_creates_portable_asset_review_without_root_path(tmp_path) -> None:
    """The review bundle must contain no absolute asset-root path when handed to someone else."""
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
                state="locked",
                notes="",
            ),
        ),
    )
    output_dir = tmp_path / "asset-review"

    report.write_bundle(plan, service.inspect(plan, root), output_dir)

    assert sorted(path.name for path in output_dir.iterdir()) == [
        "ASSET_BOARD.md",
        "asset-inventory.csv",
        "manifest.json",
    ]
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["declared_status"] == "declared"
    markdown = (output_dir / "ASSET_BOARD.md").read_bytes()
    assert manifest["artifacts"]["ASSET_BOARD.md"] == {
        "bytes": len(markdown),
        "sha256": hashlib.sha256(markdown).hexdigest(),
    }
    assert str(root) not in json.dumps(manifest)


def test_write_bundle_refuses_to_replace_an_existing_asset_review(tmp_path) -> None:
    """A pre-existing review folder must remain untouched rather than be overwritten."""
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
                state="locked",
                notes="",
            ),
        ),
    )
    output_dir = tmp_path / "asset-review"
    output_dir.mkdir()
    marker = output_dir / "keep.txt"
    marker.write_text("preserve", encoding="utf-8")

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        report.write_bundle(plan, service.inspect(plan, root), output_dir)

    assert marker.read_text(encoding="utf-8") == "preserve"
