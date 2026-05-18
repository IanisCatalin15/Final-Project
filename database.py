"""Acces la baza de date SQLite pentru angajați."""

from __future__ import annotations

import logging
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent / "employees.db"

DEPARTMENTS = ("IT", "HR", "Financiar")

# Salariu minim brut lunar în România (lei) — nivel național 2025
MIN_SALARIU_BRUT_RON = 4050

# Cote rețineri salariu (angajat) — România
CAS_PROCENT = 0.25
CASS_PROCENT = 0.10
IMPOZIT_PROCENT = 0.10

FUNCTIONS_BY_DEPARTMENT: dict[str, tuple[str, ...]] = {
    "IT": ("Developer", "DevOps Engineer", "Team Lead IT", "Administrator Sisteme"),
    "HR": ("HR Manager", "Recruiter", "Specialist HR", "Coordonator HR"),
    "Financiar": ("Contabil", "Analist Financiar", "Contabil Șef", "Controller Financiar"),
}

SORT_SQL = {
    "nume-asc": "nume ASC",
    "salariu-desc": "salariu DESC",
    "salariu-asc": "salariu ASC",
    "data-desc": "data_angajare DESC",
    "data-asc": "data_angajare ASC",
}


def get_connection() -> sqlite3.Connection:
    """Deschide o conexiune la baza de date."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    """Creează tabelul employees și inserează date demo dacă e gol."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nume TEXT NOT NULL,
                functie TEXT NOT NULL,
                salariu REAL NOT NULL,
                departament TEXT NOT NULL,
                data_angajare TEXT NOT NULL
            )
            """
        )
        count = connection.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        connection.commit()
    logger.info("Baza de date inițializată: %s", DB_PATH)


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convertește un rând SQLite într-un dicționar."""
    return dict(row)


_NUME_VALID_RE = re.compile(r"^[a-zA-ZăâîșțĂÂÎȘȚăâîşţ\s\-']+$")
_NUME_LETTER_RE = re.compile(r"[a-zA-ZăâîșțĂÂÎȘȚăâîşţ]")
MIN_NUME_LITERE = 3


def count_nume_letters(nume: str) -> int:
    """Numără literele din nume (fără spații sau cratimă)."""
    return len(_NUME_LETTER_RE.findall(nume.strip()))


def nume_validation_error(nume: str) -> str | None:
    """Returnează mesaj de eroare pentru nume invalid, sau None dacă e valid."""
    text = nume.strip()
    if not text:
        return None
    if not _NUME_VALID_RE.match(text):
        return "Numele poate conține doar litere, spații și cratimă."
    if count_nume_letters(text) < MIN_NUME_LITERE:
        return f"Numele trebuie să aibă cel puțin {MIN_NUME_LITERE} litere."
    return None


def is_valid_nume(nume: str) -> bool:
    """Verifică dacă numele e valid (doar litere permise, minim 3 litere)."""
    return nume_validation_error(nume) is None


def format_nume(nume: str) -> str:
    """Formatează numele: literă mare la începutul fiecărui cuvânt."""
    return " ".join(part.capitalize() for part in nume.strip().split())


def parse_data_angajare(data_text: str) -> str | None:
    """
    Convertește data introdusă manual în format YYYY-MM-DD.
    Acceptă: ZZ-LL-AAAA, ZZ.LL.AAAA, ZZ/LL/AAAA sau AAAA-LL-ZZ.
    """
    text = data_text.strip()
    formate = ("%d-%m-%Y", "%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d")
    for fmt in formate:
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def format_data_pentru_formular(iso_date: str) -> str:
    """Afișează data în formular ca ZZ-LL-AAAA."""
    try:
        parsed = datetime.strptime(iso_date, "%Y-%m-%d")
        return parsed.strftime("%d-%m-%Y")
    except ValueError:
        return iso_date


def get_functii_for_department(departament: str) -> list[str]:
    """Returnează funcțiile disponibile pentru un departament."""
    return list(FUNCTIONS_BY_DEPARTMENT.get(departament, ()))


def is_valid_functie(departament: str, functie: str) -> bool:
    """Verifică dacă funcția aparține departamentului ales."""
    return functie in FUNCTIONS_BY_DEPARTMENT.get(departament, ())


def get_all_employees(
    search: str = "",
    department: str = "",
    sort: str = "nume-asc",
) -> list[dict[str, Any]]:
    """
    Returnează angajații cu filtrare după nume, departament și sortare.

    Filtrare/sortare (minim 3 opțiuni pentru proiect):
    - căutare după nume
    - filtrare după departament
    - sortare după salariu sau data angajării
    """
    query = "SELECT * FROM employees WHERE 1=1"
    params: list[Any] = []

    if search.strip():
        query += " AND nume LIKE ?"
        params.append(f"%{search.strip()}%")

    if department.strip():
        query += " AND departament = ?"
        params.append(department.strip())

    order_clause = SORT_SQL.get(sort, SORT_SQL["nume-asc"])
    query += f" ORDER BY {order_clause}"

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    return [_row_to_dict(row) for row in rows]


def get_employee_by_id(employee_id: int) -> dict[str, Any] | None:
    """Returnează un angajat după id sau None."""
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM employees WHERE id = ?", (employee_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def add_employee(
    nume: str,
    functie: str,
    salariu: float,
    departament: str,
    data_angajare: str,
) -> int:
    """Adaugă un angajat nou și returnează id-ul generat."""
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO employees (nume, functie, salariu, departament, data_angajare)
            VALUES (?, ?, ?, ?, ?)
            """,
            (format_nume(nume), functie.strip(), salariu, departament, data_angajare),
        )
        connection.commit()
        new_id = int(cursor.lastrowid)
    logger.info("Angajat adăugat: id=%s, nume=%s", new_id, format_nume(nume))
    return new_id


def update_employee(
    employee_id: int,
    nume: str,
    functie: str,
    salariu: float,
    departament: str,
    data_angajare: str,
) -> bool:
    """Actualizează datele unui angajat. Returnează True dacă a existat."""
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE employees
            SET nume = ?, functie = ?, salariu = ?, departament = ?, data_angajare = ?
            WHERE id = ?
            """,
            (format_nume(nume), functie.strip(), salariu, departament, data_angajare, employee_id),
        )
        connection.commit()
        updated = cursor.rowcount > 0
    if updated:
        logger.info("Angajat actualizat: id=%s", employee_id)
    return updated


def delete_employee(employee_id: int) -> bool:
    """Șterge un angajat. Returnează True dacă a existat."""
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
        connection.commit()
        deleted = cursor.rowcount > 0
    if deleted:
        logger.info("Angajat șters: id=%s", employee_id)
    return deleted


def get_departments_in_use() -> list[str]:
    """Lista departamentelor folosite în DB."""
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT DISTINCT departament FROM employees ORDER BY departament"
        ).fetchall()
    return [row["departament"] for row in rows]


def get_dashboard_stats() -> dict[str, Any]:
    """Statistici pentru pagina dashboard."""
    with get_connection() as connection:
        count = connection.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        total_salary = connection.execute(
            "SELECT COALESCE(SUM(salariu), 0) FROM employees"
        ).fetchone()[0]
        dept_count = connection.execute(
            "SELECT COUNT(DISTINCT departament) FROM employees"
        ).fetchone()[0]

        cutoff = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
        recent_count = connection.execute(
            "SELECT COUNT(*) FROM employees WHERE data_angajare >= ?", (cutoff,)
        ).fetchone()[0]

    return {
        "count": count,
        "total_salary": float(total_salary),
        "dept_count": dept_count,
        "recent_count": recent_count,
    }


def get_salaries_by_department() -> list[dict[str, Any]]:
    """Total salarii brute grupate pe departament (angajați + total brut)."""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT departament,
                   COUNT(*) AS nr_angajati,
                   SUM(salariu) AS total_salariu
            FROM employees
            GROUP BY departament
            """
        ).fetchall()

    by_dept = {_row_to_dict(row)["departament"]: _row_to_dict(row) for row in rows}
    result: list[dict[str, Any]] = []

    for dept in DEPARTMENTS:
        if dept in by_dept:
            result.append(by_dept[dept])
        else:
            result.append(
                {"departament": dept, "nr_angajati": 0, "total_salariu": 0.0}
            )

    for dept, entry in by_dept.items():
        if dept not in DEPARTMENTS:
            result.append(entry)

    result.sort(key=lambda row: float(row["total_salariu"]), reverse=True)
    return result


def get_recent_employees(limit: int = 5) -> list[dict[str, Any]]:
    """Cei mai recenți angajați după data angajării."""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM employees
            ORDER BY data_angajare DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def get_total_salary() -> float:
    """Suma totală a salariilor brute."""
    with get_connection() as connection:
        total = connection.execute(
            "SELECT COALESCE(SUM(salariu), 0) FROM employees"
        ).fetchone()[0]
    return float(total)


def calculeaza_fluturas(salariu_brut: float) -> dict[str, float]:
    """
    Calculează salariul net din brut: CAS 25%, CASS 10%, impozit 10% pe bază impozabilă.

    Bază impozabilă = Brut - CAS - CASS
    Impozit = Bază × 10%
    Net = Brut - CAS - CASS - Impozit
    """
    brut = float(salariu_brut)
    cas = round(brut * CAS_PROCENT, 2)
    cass = round(brut * CASS_PROCENT, 2)

    baza_impozit = max(0.0, round(brut - cas - cass, 2))
    impozit = round(baza_impozit * IMPOZIT_PROCENT, 2)
    total_retineri = round(cas + cass + impozit, 2)
    salariu_net = round(brut - total_retineri, 2)

    return {
        "brut": brut,
        "cas": cas,
        "cass": cass,
        "baza_impozit": baza_impozit,
        "impozit": impozit,
        "total_retineri": total_retineri,
        "salariu_net": salariu_net,
    }
