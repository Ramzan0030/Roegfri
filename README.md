# Røgfri boksen

3\. semester projekt, IoMT. Boksen udleverer cigaretter efter en nedtrapningsplan og sender data til en lokal server.

## Kom i gang (kun første gang)

**1. Hent projektet i VS Code**

1. Accepter invitationen til repoet i din mail eller på github.com
2. Opret mappen `C:\Skole` (ikke i OneDrive)
3. I VS Code: `Ctrl+Shift+P` → skriv **Git: Clone** → **Clone from GitHub** → vælg `Ramzan0030/Roegfri`
4. Vælg mappen `C:\Skole` → **Select as Repository Destination** → **Open**
5. Klik **Yes, I trust the authors**

**2. Installer pakkerne**

Åbn terminalen med **Terminal → New Terminal** og kør:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Skriv `Y`, hvis den spørger. Når der står `(venv)` foran linjen, virker det.

**3. Vælg Python**

`Ctrl+Shift+P` → **Python: Select Interpreter** → vælg den med `venv`.

## Hver gang du arbejder

```powershell
git checkout main
git pull
git checkout -b dit_emne
```

Erstat `dit_emne` med det, du arbejder på, fx `database`, `plan`, `api` eller `traade`.

Når du er færdig:

```powershell
git add .
git commit -m "Kort beskrivelse af hvad du har lavet"
git push -u origin dit_emne
```

Gå derefter til GitHub → **Compare & pull request** → bed en anden i gruppen om at reviewe.

**Aldrig arbejde direkte på main.**

## Mapper

| Mappe | Indhold |
|---|---|
| `app/` | Selve programmet: API, database, plan, regex og UART |
| `tests/` | pytest tests. Kør alle med `pytest` |
| `scripts/` | `fake_uart.py`, der lader som om den er ESP32'en |
| `main.py` | Starter hele systemet: `python main.py` |
