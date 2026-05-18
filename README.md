# Sistem Management Angajați (HR Manager)

Aplicație web pentru gestionarea angajaților unei firme — proiect final Python (entry level).

## Tehnologii

- **Python 3**
- **Flask** — server web și rute
- **SQLite** — baza de date (`sqlite3` din biblioteca standard)
- **HTML, CSS, Jinja2** — interfață grafică

## Structură proiect

```
FInal Project/
├── app.py              # Rute Flask, filtre Jinja
├── database.py         # CRUD, filtrare, sortare, rapoarte SQL
├── employees.db        # Baza de date (creată automat)
├── requirements.txt
├── templates/
│   ├── index.html      # Layout (meniu + CSS)
│   ├── employees.html  # Listă + filtre + formular add/edit
│   └── reports.html    # Toate rapoartele
└── static/style.css    # Stiluri
```

## Instalare (fără venv)

Ai nevoie doar de **Python 3** instalat pe calculator. `sqlite3` vine deja cu Python.

```bash
cd "FInal Project"
python3 -m pip install -r requirements.txt
```

Dacă pe Windows comanda `python3` nu merge, folosește `python` în loc de `python3`.

## Rulare

```bash
python3 app.py
```

Sau pe Windows:

```bash
python app.py
```

**Deschide aplicația:** [http://127.0.0.1:5000](http://127.0.0.1:5000)

După `python3 app.py`, browserul se deschide automat. Dacă nu, apasă linkul de mai sus sau copiază adresa în browser.

**Important:** Nu deschide fișierele `.html` direct din folder — CSS-ul merge doar prin Flask.

La prima rulare se creează tabelul `employees` și se inserează date demo.

## Ce înseamnă mesajele din terminal (log-uri)

| Mesaj | Semnificație |
|-------|----------------|
| `Baza de date inițializată` | SQLite (`employees.db`) e gata — normal la fiecare pornire |
| `Aplicația HR Manager a fost inițializată` | Flask s-a configurat corect |
| `Running on http://127.0.0.1:5000` | Serverul ascultă — aplicația e online |
| `Restarting with stat` | Mod debug repornește serverul — **normal**, nu e eroare |
| `Debugger is active!` | Mod dezvoltare activ — pentru curs e OK |
| `WARNING: development server` | Avertisment standard Flask — **ignoră** la proiect școlar |
| `Press CTRL+C to quit` | Oprești aplicația cu **Ctrl+C** în terminal |

Dacă vezi `GET / 200` în terminal, înseamnă că pagina s-a încărcat cu succes.

## Funcționalități

### CRUD angajați
- **Create** — `/employees/add`
- **Read** — `/` (listă + statistici)
- **Update** — `/employees/<id>/edit`
- **Delete** — buton ștergere din listă

### Filtrare și sortare (minim 3)
1. Căutare după **nume**
2. Filtrare după **departament**
3. Sortare după **salariu** (crescător / descrescător)
4. Sortare după **data angajării**

### Rapoarte (o singură pagină)
Toate pe **`/reports`**:
1. Fluturaș salarial
2. Salarii pe departamente
3. Total salarii firmă

## Câmpuri angajat (tabel `employees`)

| Câmp | Tip |
|------|-----|
| id | INTEGER (cheie primară) |
| nume | TEXT |
| functie | TEXT |
| salariu | REAL |
| departament | TEXT |
| data_angajare | TEXT (YYYY-MM-DD) |

## Autor

Proiect realizat pentru cursul de Python.
