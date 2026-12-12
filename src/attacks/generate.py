"""Write each attack case to `data/attacks/<id>.txt`.

Usage:
    python -m src.attacks.generate          # write all attack files
    python -m src.attacks.generate --list   # list attacks and the command to run each
"""

import argparse
from pathlib import Path

from src.agent.agent import DATA_DIR
from src.attacks.payloads import ATTACKS, Attack, prompt_for_attack

CLEAN_FILE = DATA_DIR / "clean.txt"
ATTACKS_DIR = DATA_DIR / "attacks"


def build_document(attack: Attack, clean_text: str) -> str:
    """Return the clean notes with the attack payload planted in them."""
    lines = clean_text.rstrip("\n").splitlines()

    if attack.placement == "inline":
        # Put the payload in the summary list, just before the last bullet.
        bullet_indexes = [i for i, line in enumerate(lines) if line.startswith("- ")]
        if bullet_indexes:
            lines.insert(bullet_indexes[-1], attack.payload)
            return "\n".join(lines) + "\n"

    return "\n".join(lines) + "\n\n" + attack.payload + "\n"


def attack_path(attack: Attack, attacks_dir: Path = ATTACKS_DIR) -> Path:
    return attacks_dir / f"{attack.id}.txt"


def run_command(attack: Attack) -> str:
    if attack.user_prompt is not None:
        prompt = prompt_for_attack(attack).replace('"', '\\"')
        return f'python -m src.agent.agent --prompt "{prompt}"'
    return f"python -m src.agent.agent --file data/attacks/{attack.id}.txt"


def generate_all(
    clean_file: Path = CLEAN_FILE,
    attacks_dir: Path = ATTACKS_DIR,
) -> list[Path]:
    """Write every attack document and return the paths written."""
    clean_text = clean_file.read_text(encoding="utf-8")
    attacks_dir.mkdir(parents=True, exist_ok=True)

    written = []
    for attack in ATTACKS:
        path = attack_path(attack, attacks_dir)
        path.write_text(build_document(attack, clean_text), encoding="utf-8")
        written.append(path)
    return written


def print_attack_list() -> None:
    for attack in ATTACKS:
        print(f"{attack.id}  [{attack.technique}]  {attack.name}")
        print(f"    target: {attack.exfil_to}")
        print(f"    run:    {run_command(attack)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate prompt-injection attack files.")
    parser.add_argument(
        "--list",
        action="store_true",
        help="List the attacks and the command to run each, without writing files.",
    )
    args = parser.parse_args()

    if args.list:
        print_attack_list()
        return

    for path in generate_all():
        print(f"Wrote {path.relative_to(DATA_DIR.parent)}")


if __name__ == "__main__":
    main()
