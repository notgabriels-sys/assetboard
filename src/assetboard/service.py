"""Read-only declared asset inspection for Assetboard."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from assetboard.config import AssetPlan


@dataclass(frozen=True)
class AssetInspection:
    """Observed local file facts for one declared asset."""

    id: str
    relative_path: str
    observed_status: str
    observed_extension: str | None
    bytes: int | None
    sha256: str | None


@dataclass(frozen=True)
class Assessment:
    """Declared handoff state based only on explicitly inspected local files."""

    status: str
    assets: tuple[AssetInspection, ...]
    missing_asset_ids: tuple[str, ...]
    extension_mismatch_asset_ids: tuple[str, ...]
    unresolved_asset_ids: tuple[str, ...]
    outside_root_asset_ids: tuple[str, ...]


def sha256_file(path: Path) -> str:
    """Return the SHA-256 of an explicitly selected local file without changing it."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(plan: AssetPlan, root: Path) -> Assessment:
    """Inspect only declared relative files below a supplied root directory."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("asset root must be a directory")

    inspections: list[AssetInspection] = []
    for asset in plan.assets:
        candidate = root / asset.relative_path
        if not candidate.exists():
            inspections.append(
                AssetInspection(
                    id=asset.id,
                    relative_path=asset.relative_path,
                    observed_status="missing",
                    observed_extension=None,
                    bytes=None,
                    sha256=None,
                )
            )
            continue
        if not candidate.is_file():
            inspections.append(
                AssetInspection(
                    id=asset.id,
                    relative_path=asset.relative_path,
                    observed_status="not_file",
                    observed_extension=None,
                    bytes=None,
                    sha256=None,
                )
            )
            continue

        resolved = candidate.resolve(strict=True)
        if not resolved.is_relative_to(root):
            inspections.append(
                AssetInspection(
                    id=asset.id,
                    relative_path=asset.relative_path,
                    observed_status="outside_root",
                    observed_extension=candidate.suffix.casefold(),
                    bytes=None,
                    sha256=None,
                )
            )
            continue

        observed_extension = candidate.suffix.casefold()
        observed_status = (
            "present" if observed_extension in asset.allowed_extensions else "extension_mismatch"
        )
        inspections.append(
            AssetInspection(
                id=asset.id,
                relative_path=asset.relative_path,
                observed_status=observed_status,
                observed_extension=observed_extension,
                bytes=resolved.stat().st_size,
                sha256=sha256_file(resolved),
            )
        )

    status = (
        "declared"
        if all(
            inspection.observed_status == "present" and asset.state == "locked"
            for asset, inspection in zip(plan.assets, inspections, strict=True)
        )
        else "incomplete"
    )
    missing_asset_ids = tuple(
        inspection.id for inspection in inspections if inspection.observed_status == "missing"
    )
    extension_mismatch_asset_ids = tuple(
        inspection.id
        for inspection in inspections
        if inspection.observed_status == "extension_mismatch"
    )
    unresolved_asset_ids = tuple(asset.id for asset in plan.assets if asset.state != "locked")
    outside_root_asset_ids = tuple(
        inspection.id for inspection in inspections if inspection.observed_status == "outside_root"
    )
    return Assessment(
        status=status,
        assets=tuple(inspections),
        missing_asset_ids=missing_asset_ids,
        extension_mismatch_asset_ids=extension_mismatch_asset_ids,
        unresolved_asset_ids=unresolved_asset_ids,
        outside_root_asset_ids=outside_root_asset_ids,
    )
