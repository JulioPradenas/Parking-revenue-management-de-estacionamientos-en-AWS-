from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_makefile_has_parking_targets():
    makefile = (ROOT / "Makefile").read_text()
    assert ".PHONY: parking parking-stop test lint" in makefile
    assert "streamlit run app.py" in makefile
    assert "--server.port $(PORT)" in makefile
    assert "http://localhost:$(PORT)" in makefile
    assert "parking-stop" in makefile
    assert "kill" in makefile
