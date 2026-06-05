"""Script document → YAML serialization using ruamel.yaml."""
from ruamel.yaml import YAML
from io import StringIO


def serialize_script(document: dict) -> str:
    """Serialize script document dict to YAML string."""
    yaml = YAML()
    yaml.default_flow_style = False
    yaml.allow_unicode = True
    yaml.indent(mapping=2, sequence=4, offset=2)
    yaml.width = 120

    # Ensure schema_version is present
    output = {"schema_version": "1.0.0", **document}

    stream = StringIO()
    yaml.dump(output, stream)
    return stream.getvalue()


def parse_yaml(text: str) -> tuple[dict | None, str | None]:
    """Parse YAML text. Returns (data, error_msg)."""
    yaml = YAML()
    yaml.allow_unicode = True
    try:
        data = yaml.load(text)
        return data, None
    except Exception as exc:
        return None, str(exc)
