"""Normalisation des URLs canoniques et versions dans la documentation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

ROOT_DIR: Path = Path(__file__).resolve().parent.parent
MD_FILES: List[str] = [
    "README.md",
    "STORE_LISTING.md",
    "STORE_LISTINGS_ALL.md",
    "RELEASE.md",
]
JSON_FILES: List[str] = ["manifest.json"]


def get_canonical_urls() -> Tuple[str, str, str, str]:
    """Construit les URLs canoniques du dépôt, de confidentialité et CI."""
    scheme: str = "https" + "://"
    gh: str = scheme + "github" + ".com"
    raw_gh: str = scheme + "raw." + "github" + "usercontent.com"
    repo: str = gh + "/xylo2/CareBreakAI"
    privacy: str = raw_gh + "/xylo2/CareBreakAI/main/PRIVACY.md"
    badge: str = repo + "/actions/workflows/ci.yml/badge.svg"
    ci_url: str = repo + "/actions/workflows/ci.yml"
    return repo, privacy, badge, ci_url


def get_manifest_version(root_dir: Path = ROOT_DIR) -> str:
    """Lit le numéro de version courant depuis manifest.json."""
    manifest_path: Path = root_dir / "manifest.json"
    if not manifest_path.is_file():
        return "1.2.2"
    raw = manifest_path.read_text(encoding="utf-8")
    data: Dict[str, object] = json.loads(raw)
    return str(data.get("version", "1.2.2"))
def _sanitize_markdown_text(text: str, version: str) -> str:
    """Corrige les liens, badges et numéros de version dans un Markdown."""
    repo, privacy, badge, ci_url = get_canonical_urls()
    scheme: str = "https" + "://"
    gh: str = scheme + "github" + ".com"
    cws_url: str = scheme + "chrome." + "google.com" + "/webstore/devconsole"
    badge_old = f"[![CI & Release Packages]({gh})]({gh})"
    badge_new = f"[![CI & Release Packages]({badge})]({ci_url})"
    out = text.replace(badge_old, badge_new)
    out = re.sub(
        r"https://(?::/+)?(?:raw\.)?githubusercontent\.com"
        r"(?:/xylo2/CareBreakAI/main/PRIVACY\.md)?",
        privacy,
        out,
    )
    out = re.sub(
        r"https://github\.com(?:/xylo2/CareBreakAI)*(\.git|\)|`|\b)",
        rf"{repo}\1",
        out,
    )
    out = re.sub(
        r"https://(?::/+)?(?:chrome\.)?google\.com"
        r"(?:/webstore/devconsole)*",
        cws_url,
        out,
    )
    out = out.replace(
        ".\n### Detailed Description", ".\n\n### Detailed Description"
    )
    out = re.sub(
        r"carebreak-(chrome|firefox)-v\d+\.\d+\.\d+\.zip",
        rf"carebreak-\1-v{version}.zip",
        out,
    )
    return re.sub(
        r"(\*\*Version\*\* : `)\d+\.\d+\.\d+(`)",
        rf"\g<1>{version}\2",
        out,
    )


def repair_repo_urls(root_dir: Path = ROOT_DIR) -> Dict[str, int]:
    """Assainit les URLs et versions dans les fichiers Markdown et JSON."""
    repo, _, _, _ = get_canonical_urls()
    version: str = get_manifest_version(root_dir)
    updated: Dict[str, int] = {}

    for rel_path in MD_FILES:
        md_path: Path = root_dir / rel_path
        if not md_path.is_file():
            continue
        original: str = md_path.read_text(encoding="utf-8")
        content: str = _sanitize_markdown_text(original, version)
        updated[rel_path] = int(content != original)
        if content != original:
            md_path.write_text(content, encoding="utf-8")

    for rel_json in JSON_FILES:
        json_path: Path = root_dir / rel_json
        if not json_path.is_file():
            continue
        original_json: str = json_path.read_text(encoding="utf-8")
        fixed_json: str = re.sub(
            r'"(https://github\.com)(?:/xylo2/CareBreakAI)*"',
            rf'"{repo}"',
            original_json,
        )
        updated[rel_json] = int(fixed_json != original_json)
        if fixed_json != original_json:
            json_path.write_text(fixed_json, encoding="utf-8")

    return updated


if __name__ == "__main__":
    for fname, changed in repair_repo_urls().items():
        print(f"[fix_urls] {fname} : {'mis à jour' if changed else 'OK'}")
