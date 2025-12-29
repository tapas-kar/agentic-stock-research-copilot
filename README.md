## Quickstart (Windows / PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -r requirements.txt  # (or install deps from pyproject)
Copy-Item .env.example .env

# Fill OPENAI_API_KEY in .env
python -m app.cli --ticker AAPL
```
