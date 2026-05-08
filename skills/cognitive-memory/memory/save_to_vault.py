from pathlib import Path
from datetime import datetime

title = "Cyberpunk Reflection"

content = """
# Cyberpunk Reflection

## Learning

Neon lighting combined with cinematic camera drift
creates strong visual quality for cyberpunk scenes.

## Recommendation

Reuse this pattern in future cyberpunk workflows.
"""

timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

filename = f"{timestamp}_cyberpunk_reflection.md"

vault_path = Path("vault/learnings")

vault_path.mkdir(parents=True, exist_ok=True)

file_path = vault_path / filename

file_path.write_text(content)

print(f"Saved to vault: {file_path}")