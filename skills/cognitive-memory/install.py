from pathlib import Path
import shutil


VAULT_FOLDERS = [
    "vault",
    "vault/workflows",
    "vault/learnings",
    "vault/failures",
    "vault/styles",
    "vault/prompts",
]


def create_structure(base_path: Path):
    for folder in VAULT_FOLDERS:
        (base_path / folder).mkdir(parents=True, exist_ok=True)


def copy_prompt(base_path: Path):
    source = (
        Path(__file__).parent
        / "prompts"
        / "cognitive-system-prompt.md"
    )

    destination = (
        base_path
        / "vault"
        / "prompts"
        / "cognitive-system-prompt.md"
    )

    shutil.copy(source, destination)


def main():
    current_project = Path.cwd()

    print("Installing Cognitive Memory Skill...")
    print(f"Target project: {current_project}")

    create_structure(current_project)
    copy_prompt(current_project)

    print("Vault structure created.")
    print("Prompt installed.")
    print("Installation complete.")


if __name__ == "__main__":
    main()