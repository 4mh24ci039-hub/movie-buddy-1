from pathlib import Path


def test_project_structure():
    root = Path(__file__).resolve().parent.parent
    assert (root / "requirements.txt").exists()
    assert (root / ".gitignore").exists()
    assert (root / ".env.example").exists()
    assert (root / "src" / "__init__.py").exists()


def test_core_imports():
    import dotenv
    import groq
    import openpyxl
    import fastapi
    assert dotenv is not None
    assert groq is not None
    assert openpyxl is not None
    assert fastapi is not None
