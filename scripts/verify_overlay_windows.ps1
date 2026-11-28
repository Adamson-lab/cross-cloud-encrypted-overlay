$ErrorActionPreference = "Stop"
$env:PYTHONPATH = "$PWD\src"
python -m overlayctl.cli validate
python -m overlayctl.cli run
python -m overlayctl.cli compile
python scripts\doctor.py
python -m unittest discover -s tests -p "test_*.py" -v
