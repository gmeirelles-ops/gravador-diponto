"""Generate config.json from Google Drive Desktop product folders."""
import json
import re
from pathlib import Path

BASE = Path(
    r"G:\Shared drives\dev\Eletronica\Firmwares para gravação\Gravação_produção"
)

PREFIXES = (
    "Gravação_",
    "Gravacao_",
    "Gravaçao_",
    "Gravacao ",
    "Gravador_",
    "Gravação ",
    "Gravaçao ",
)


def clean_label(folder_name: str) -> str:
    label = folder_name
    for prefix in sorted(PREFIXES, key=len, reverse=True):
        if label.startswith(prefix):
            label = label[len(prefix) :]
            break
    return label.replace(" - ", "_").replace(" ", "_").upper()


def slug(name: str) -> str:
    s = name.lower().replace(" ", "-").replace("_", "-")
    s = re.sub(r"[^a-z0-9-]+", "", s)
    return re.sub(r"-+", "-", s).strip("-")


def has_manifest(folder: Path) -> bool:
    return any(
        (folder / name).is_file()
        for name in ("Onde Gravar.txt", "onde gravar.txt")
    ) or any(
        p.is_file() and p.name.lower() == "onde gravar.txt" for p in folder.iterdir()
    )


def has_audios(folder: Path) -> bool:
    for name in ("Audios", "audios", "pasaudios", "PastaAudios"):
        if (folder / name).is_dir():
            return True
    return False


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    products = []
    skipped = []

    for folder in sorted(BASE.iterdir(), key=lambda p: p.name.lower()):
        if not folder.is_dir():
            continue
        if not has_manifest(folder):
            skipped.append(folder.name)
            continue
        label = clean_label(folder.name)
        if label == folder.name.replace(" ", "_").upper():
            label = folder.name.replace(" ", "_").upper()
        entry: dict[str, object] = {
            "id": slug(label),
            "label": label,
            "drive_folder_id": str(folder),
        }
        if has_audios(folder):
            entry["requires_audio_selection"] = True
        # DPSin boards have RV8803 — set wall clock after flash
        if "dpsin" in slug(label) or "dpsin" in label.lower() or "dp-sin" in slug(label):
            entry["set_rtc_after_flash"] = True
            entry["timezone"] = "auto"
        products.append(entry)

    existing: dict[str, object] = {}
    out = root / "config.json"
    if out.is_file():
        existing = json.loads(out.read_text(encoding="utf-8"))
        # Preserve per-product RTC flags when regenerating from Drive folders
        old_by_id = {
            p.get("id"): p
            for p in existing.get("products", [])
            if isinstance(p, dict) and p.get("id")
        }
        for entry in products:
            old = old_by_id.get(entry["id"])
            if not old:
                continue
            if "set_rtc_after_flash" in old:
                entry["set_rtc_after_flash"] = old["set_rtc_after_flash"]
            if "timezone" in old:
                entry["timezone"] = old["timezone"]

    config = {
        "com_port": existing.get("com_port", "auto"),
        "flash_baud": existing.get("flash_baud", 1152000),
        "erase_flash_before": existing.get("erase_flash_before", True),
        "timezone": existing.get("timezone", "auto"),
        "products": products,
    }
    out.write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(products)} products to {out}")
    if skipped:
        print(f"Skipped {len(skipped)} folders (sem Onde Gravar.txt):")
        for name in skipped:
            print(f"  - {name}")


if __name__ == "__main__":
    main()
