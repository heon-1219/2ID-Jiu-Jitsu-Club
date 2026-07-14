import json
from pathlib import Path


def test_vercel_uses_fastapi_to_serve_the_built_frontend_and_api() -> None:
    config = json.loads(Path("vercel.json").read_text(encoding="utf-8"))

    assert config["framework"] == "fastapi"
    assert "installCommand" not in config
    assert config["buildCommand"] == "npm install && npm run build"
    assert config["functions"]["api/index.py"]["includeFiles"] == "dist/**"
    assert "outputDirectory" not in config
