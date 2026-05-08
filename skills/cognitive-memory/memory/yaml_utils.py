"""Shared YAML frontmatter parser utility."""

def parse_frontmatter(content: str) -> dict:
    """Extract YAML frontmatter from markdown content.

    Args:
        content: Markdown content with --- delimiters

    Returns:
        dict with parsed frontmatter keys/values
    """
    if not content.startswith("---"):
        return {}

    try:
        _, frontmatter, _ = content.split("---", 2)
    except ValueError:
        return {}

    result = {}
    for line in frontmatter.split("\n"):
        line = line.strip()
        if ":" not in line:
            continue

        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()

        # Parse arrays: tags: [tag1, tag2]
        if value.startswith("[") and value.endswith("]"):
            value = [v.strip() for v in value[1:-1].split(",")]

        result[key] = value

    return result


def build_frontmatter(data: dict) -> str:
    """Build YAML frontmatter from dict.

    Args:
        data: Dictionary with frontmatter fields

    Returns:
        Formatted YAML frontmatter string (with --- delimiters)
    """
    lines = ["---"]

    for key, value in data.items():
        if isinstance(value, list):
            # Format lists as: [item1, item2, item3]
            formatted = ", ".join(str(v) for v in value)
            lines.append(f"{key}: [{formatted}]")
        else:
            lines.append(f"{key}: {value}")

    lines.append("---")
    return "\n".join(lines)


def extract_body(content: str) -> str:
    """Extract markdown body (after frontmatter).

    Args:
        content: Markdown content with frontmatter

    Returns:
        Markdown body without frontmatter
    """
    if not content.startswith("---"):
        return content

    try:
        _, _, body = content.split("---", 2)
        return body.strip()
    except ValueError:
        return content
