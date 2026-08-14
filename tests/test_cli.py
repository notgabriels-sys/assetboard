"""Behavioral tests for Assetboard's command-line contract."""

from assetboard import cli


def test_check_returns_zero_for_a_locked_present_asset_without_writing(tmp_path, capsys) -> None:
    """Checking an asset handoff must be read-only and successful when it matches its plan."""
    root = tmp_path / "assets"
    artwork = root / "artwork"
    artwork.mkdir(parents=True)
    (artwork / "front-cover.png").write_bytes(b"fictional-png-bytes")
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
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path), "--root", str(root)])

    assert result == 0
    assert "status: declared" in capsys.readouterr().out
    assert not (tmp_path / "review").exists()


def test_check_returns_two_and_names_missing_declared_assets(tmp_path, capsys) -> None:
    """A valid plan with a missing file must remain reviewable but visibly incomplete."""
    root = tmp_path / "assets"
    root.mkdir()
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
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path), "--root", str(root)])

    output = capsys.readouterr().out
    assert result == 2
    assert "status: incomplete" in output
    assert "missing assets: front-cover" in output


def test_build_writes_an_incomplete_asset_review_bundle_and_returns_two(tmp_path, capsys) -> None:
    """Missing or unsettled assets still need a portable review record for handoff."""
    root = tmp_path / "assets"
    root.mkdir()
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
state = "review"
notes = "Confirm typography is final."
""".strip(),
        encoding="utf-8",
    )
    output_dir = tmp_path / "review"

    result = cli.main(["build", str(plan_path), "--root", str(root), "--output", str(output_dir)])

    assert result == 2
    assert (output_dir / "ASSET_BOARD.md").is_file()
    assert (output_dir / "asset-inventory.csv").is_file()
    assert (output_dir / "manifest.json").is_file()
    assert "status: incomplete" in capsys.readouterr().out
