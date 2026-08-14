"""Configuration parsing for Assetboard."""

import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


@dataclass(frozen=True)
class Release:
    """Declared release context for an asset handoff."""

    title: str
    artist: str
    requirements_basis: str


@dataclass(frozen=True)
class Asset:
    """One declared local asset contract."""

    id: str
    position: int
    relative_path: str
    role: str
    allowed_extensions: tuple[str, ...]
    state: str
    notes: str


@dataclass(frozen=True)
class AssetPlan:
    """A declared local asset-handoff plan."""

    release: Release
    assets: tuple[Asset, ...]


def validate_relative_path(value: str) -> str:
    """Validate a portable explicit asset path relative to the selected asset root."""
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValueError("asset relative_path must be a nonempty safe POSIX-relative path")
    return value


def load_plan(path: Path) -> AssetPlan:
    """Load a declared asset plan without opening any declared asset file."""
    with path.open("rb") as handle:
        document = tomllib.load(handle)

    release_document = document["release"]
    release = Release(
        title=release_document["title"],
        artist=release_document["artist"],
        requirements_basis=release_document["requirements_basis"],
    )
    assets = tuple(
        Asset(
            id=item["id"],
            position=item["position"],
            relative_path=validate_relative_path(item["relative_path"]),
            role=item["role"],
            allowed_extensions=tuple(
                extension.casefold() for extension in item["allowed_extensions"]
            ),
            state=item["state"],
            notes=item["notes"],
        )
        for item in document["assets"]
    )
    ordered_assets = tuple(sorted(assets, key=lambda asset: asset.position))
    if not ordered_assets:
        raise ValueError("asset plan requires at least one declared asset")
    if len({asset.id.casefold() for asset in ordered_assets}) != len(ordered_assets):
        raise ValueError("asset IDs must be unique without regard to case")
    if any(
        not asset.allowed_extensions
        or any(
            not extension.startswith(".") or extension == "."
            for extension in asset.allowed_extensions
        )
        for asset in ordered_assets
    ):
        raise ValueError("asset allowed_extensions must contain one or more dotted extensions")
    if [asset.position for asset in ordered_assets] != list(range(1, len(ordered_assets) + 1)):
        raise ValueError("asset positions must be contiguous and begin at 1")
    if any(asset.state not in {"draft", "review", "locked"} for asset in ordered_assets):
        raise ValueError("asset state must be draft, review, or locked")
    return AssetPlan(release=release, assets=ordered_assets)
