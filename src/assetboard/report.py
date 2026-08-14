"""Review-bundle rendering for Assetboard."""

import csv
import hashlib
import json
from io import StringIO
from pathlib import Path

from assetboard.config import AssetPlan
from assetboard.service import Assessment

DECLARED_BOUNDARY = (
    "DECLARED ASSET INVENTORY - FILE PRESENCE, BYTES, SHA-256, AND EXTENSION ONLY; "
    "ACTUAL VISUAL CONTENT, DIMENSIONS, RIGHTS, LICENSING, METADATA, PUBLICATION, "
    "AND RELEASE STATUS UNVERIFIED"
)
INCOMPLETE_BOUNDARY = (
    "INCOMPLETE DECLARED ASSET INVENTORY - ONE OR MORE ASSETS ARE MISSING, OUTSIDE "
    "THE SELECTED ROOT, HAVE A DECLARED EXTENSION MISMATCH, ARE NOT FILES, OR REMAIN "
    "DRAFT/REVIEW; FILE PRESENCE, BYTES, SHA-256, AND EXTENSION ONLY; ACTUAL VISUAL "
    "CONTENT, DIMENSIONS, RIGHTS, LICENSING, METADATA, PUBLICATION, AND RELEASE STATUS "
    "UNVERIFIED"
)


def markdown_cell(value: str) -> str:
    """Keep declared text within one portable Markdown table cell."""
    return (
        value.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "<br>")
    )


def render_markdown(plan: AssetPlan, assessment: Assessment) -> str:
    """Render observed local-file facts and declared review state only."""
    boundary = INCOMPLETE_BOUNDARY if assessment.status == "incomplete" else DECLARED_BOUNDARY
    inspections = {inspection.id: inspection for inspection in assessment.assets}
    lines = [
        f"# Assetboard: {plan.release.title}",
        "",
        "## Declared assessment",
        "",
        f"**Status:** {assessment.status}",
        "",
        f"**Boundary:** {boundary}",
        "",
        f"**Artist:** {plan.release.artist}",
        f"**Declared basis:** {plan.release.requirements_basis}",
        "",
        "## Asset matrix",
        "",
        (
            "| Position | ID | Role | Relative path | "
            "Allowed extensions | State | Observed status | "
            "Observed extension | Bytes | SHA-256 | Notes |"
        ),
        "| ---: | --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- |",
    ]
    blockers = (
        ("Missing assets", assessment.missing_asset_ids),
        ("Extension mismatches", assessment.extension_mismatch_asset_ids),
        ("Outside selected root", assessment.outside_root_asset_ids),
        ("Unresolved declared assets", assessment.unresolved_asset_ids),
    )
    for label, ids in blockers:
        if ids:
            lines.extend(["", f"**{label}: {', '.join(ids)}**", ""])

    for asset in plan.assets:
        inspection = inspections[asset.id]
        allowed_extensions = ", ".join(asset.allowed_extensions)
        observed_extension = inspection.observed_extension or "not observed"
        bytes_value = "not observed" if inspection.bytes is None else str(inspection.bytes)
        digest = inspection.sha256 or "not observed"
        lines.append(
            "| "
            f"{asset.position} | {markdown_cell(asset.id)} | {markdown_cell(asset.role)} | "
            f"{markdown_cell(asset.relative_path)} | {markdown_cell(allowed_extensions)} | "
            f"{markdown_cell(asset.state)} | {inspection.observed_status} | "
            f"{observed_extension} | {bytes_value} | {digest} | {markdown_cell(asset.notes)} |"
        )
    return "\n".join(lines) + "\n"


def render_csv(plan: AssetPlan, assessment: Assessment) -> str:
    """Render declared asset contracts and observed file facts as a portable CSV table."""
    fields = (
        "position",
        "id",
        "role",
        "relative_path",
        "allowed_extensions",
        "state",
        "observed_status",
        "observed_extension",
        "bytes",
        "sha256",
        "notes",
    )
    inspections = {inspection.id: inspection for inspection in assessment.assets}
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for asset in plan.assets:
        inspection = inspections[asset.id]
        writer.writerow(
            {
                "position": asset.position,
                "id": asset.id,
                "role": asset.role,
                "relative_path": asset.relative_path,
                "allowed_extensions": " ".join(asset.allowed_extensions),
                "state": asset.state,
                "observed_status": inspection.observed_status,
                "observed_extension": inspection.observed_extension,
                "bytes": inspection.bytes,
                "sha256": inspection.sha256,
                "notes": asset.notes,
            }
        )
    return buffer.getvalue()


def write_bundle(plan: AssetPlan, assessment: Assessment, output_dir: Path) -> None:
    """Write a new portable asset review bundle without copying any declared asset."""
    output_dir = Path(output_dir)
    if output_dir.exists():
        raise FileExistsError(f"refusing to overwrite existing output: {output_dir}")

    artifacts = {
        "ASSET_BOARD.md": render_markdown(plan, assessment),
        "asset-inventory.csv": render_csv(plan, assessment),
    }
    output_dir.mkdir(parents=True)
    for name, content in artifacts.items():
        (output_dir / name).write_text(content, encoding="utf-8")

    boundary = INCOMPLETE_BOUNDARY if assessment.status == "incomplete" else DECLARED_BOUNDARY
    inspections = {inspection.id: inspection for inspection in assessment.assets}
    manifest = {
        "schema_version": 1,
        "tool": "assetboard",
        "declared_status": assessment.status,
        "boundary": boundary,
        "release": {
            "title": plan.release.title,
            "artist": plan.release.artist,
            "requirements_basis": plan.release.requirements_basis,
        },
        "assessment": {
            "extension_mismatch_asset_ids": list(assessment.extension_mismatch_asset_ids),
            "missing_asset_ids": list(assessment.missing_asset_ids),
            "outside_root_asset_ids": list(assessment.outside_root_asset_ids),
            "unresolved_asset_ids": list(assessment.unresolved_asset_ids),
        },
        "assets": [
            {
                "id": asset.id,
                "position": asset.position,
                "relative_path": asset.relative_path,
                "role": asset.role,
                "allowed_extensions": list(asset.allowed_extensions),
                "state": asset.state,
                "notes": asset.notes,
                "observed_status": inspections[asset.id].observed_status,
                "observed_extension": inspections[asset.id].observed_extension,
                "bytes": inspections[asset.id].bytes,
                "sha256": inspections[asset.id].sha256,
            }
            for asset in plan.assets
        ],
        "artifacts": {
            name: {
                "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                "bytes": len(content.encode("utf-8")),
            }
            for name, content in artifacts.items()
        },
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
