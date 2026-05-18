"""Employee Management System — aplicație Flask (entry level)."""

from __future__ import annotations

import logging
from datetime import datetime

from flask import Flask, flash, redirect, render_template, request, url_for

import database as db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

AVATAR_COLORS = [
    "#3b82f6", "#8b5cf6", "#ec4899", "#14b8a6",
    "#f59e0b", "#ef4444", "#06b6d4", "#6366f1",
]


def create_app() -> Flask:
    """Creează și configurează aplicația Flask."""
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["SECRET_KEY"] = "dev-change-in-production"

    db.init_db()
    register_filters(app)
    register_routes(app)

    logger.info("Aplicația HR Manager a fost inițializată.")
    return app


def register_filters(app: Flask) -> None:
    """Înregistrează filtre Jinja folosite în template-uri."""

    @app.template_filter("money")
    def money_filter(value: float) -> str:
        """Formatează o sumă în RON."""
        return f"{float(value):,.0f} RON".replace(",", ".")

    @app.template_filter("format_date")
    def format_date_filter(iso_date: str) -> str:
        """Formatează data ISO pentru afișare."""
        try:
            parsed = datetime.strptime(iso_date, "%Y-%m-%d")
            return parsed.strftime("%d %b %Y")
        except ValueError:
            return iso_date

    @app.template_filter("initials")
    def initials_filter(name: str) -> str:
        """Extrage inițialele din nume."""
        parts = name.split()
        return "".join(word[0] for word in parts[:2]).upper()

    @app.template_filter("avatar_color")
    def avatar_color_filter(name: str) -> str:
        """Culoare deterministă pentru avatar."""
        hash_value = 0
        for char in name:
            hash_value = ord(char) + ((hash_value << 5) - hash_value)
        return AVATAR_COLORS[abs(hash_value) % len(AVATAR_COLORS)]


def _form_template_context(employee: dict | None = None) -> dict:
    """Context comun pentru formularul de adăugare/editare."""
    employee_form = None
    if employee:
        employee_form = dict(employee)
        if employee_form.get("data_angajare"):
            employee_form["data_angajare"] = db.format_data_pentru_formular(
                employee_form["data_angajare"]
            )

    return {
        "show_form": True,
        "employee": employee_form,
        "departments": db.DEPARTMENTS,
        "functions_by_department": db.FUNCTIONS_BY_DEPARTMENT,
        "min_salariu_brut": db.MIN_SALARIU_BRUT_RON,
        "active_page": "employees",
    }


def _form_draft_from_request() -> dict:
    """Păstrează valorile din formular la o eroare de validare."""
    return {
        "nume": request.form.get("nume", ""),
        "departament": request.form.get("departament", ""),
        "functie": request.form.get("functie", ""),
        "salariu": request.form.get("salariu", ""),
        "data_angajare": request.form.get("data_angajare", ""),
    }


def _parse_employee_form() -> tuple[dict | None, str | None]:
    """
    Validează datele din formular.
    Returnează (date, None) la succes sau (draft, mesaj_eroare).
    """
    draft = _form_draft_from_request()
    nume_raw = request.form.get("nume", "").strip()
    departament = request.form.get("departament", "")
    functie = request.form.get("functie", "")
    salariu = request.form.get("salariu", "0")
    data_angajare = request.form.get("data_angajare", "")

    if not all([nume_raw, departament, functie, data_angajare]):
        return draft, "Completează toate câmpurile obligatorii."

    if nume_error := db.nume_validation_error(nume_raw):
        return draft, nume_error

    if departament not in db.DEPARTMENTS:
        return draft, "Departament invalid."

    if not db.is_valid_functie(departament, functie):
        return draft, "Alege o funcție validă pentru departamentul selectat."

    try:
        salariu_value = float(salariu)
    except ValueError:
        return draft, "Salariul brut trebuie să fie un număr valid."

    if salariu_value < db.MIN_SALARIU_BRUT_RON:
        return draft, (
            f"Salariul brut minim legal în România este {db.MIN_SALARIU_BRUT_RON:,.0f} RON."
            .replace(",", ".")
        )

    data_iso = db.parse_data_angajare(data_angajare)
    if data_iso is None:
        return draft, "Data angajării invalidă. Folosește formatul ZZ-LL-AAAA (ex. 15-03-2024)."

    return {
        "nume": db.format_nume(nume_raw),
        "departament": departament,
        "functie": functie,
        "salariu": salariu_value,
        "data_angajare": data_iso,
    }, None


def _employees_list_context() -> dict:
    """Date comune pentru lista de angajați (cu filtre)."""
    search = request.args.get("search", "")
    department = request.args.get("department", "")
    sort = request.args.get("sort", "nume-asc")

    return {
        "employees": db.get_all_employees(search, department, sort),
        "departments": db.get_departments_in_use(),
        "stats": db.get_dashboard_stats(),
        "search": search,
        "department": department,
        "sort": sort,
        "show_form": False,
        "active_page": "employees",
    }


def register_routes(app: Flask) -> None:
    """Definește rutele aplicației."""

    @app.route("/")
    def index():
        """Pagina principală — statistici + listă + filtre."""
        return render_template("employees.html", **_employees_list_context())

    @app.route("/employees/add", methods=["GET", "POST"])
    def employee_add():
        """Adaugă un angajat nou."""
        if request.method == "POST":
            data, error = _parse_employee_form()
            if error:
                flash(error, "error")
                return render_template(
                    "employees.html",
                    **_form_template_context(data),
                )
            db.add_employee(
                data["nume"],
                data["functie"],
                data["salariu"],
                data["departament"],
                data["data_angajare"],
            )
            flash(f"Angajatul „{data['nume']}” a fost adăugat.", "success")
            return redirect(url_for("index"))

        return render_template("employees.html", **_form_template_context())

    @app.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
    def employee_edit(employee_id: int):
        """Editează un angajat existent."""
        employee = db.get_employee_by_id(employee_id)
        if employee is None:
            flash("Angajatul nu a fost găsit.", "error")
            return redirect(url_for("index"))

        if request.method == "POST":
            data, error = _parse_employee_form()
            if error:
                flash(error, "error")
                return render_template(
                    "employees.html",
                    **_form_template_context(data),
                )
            db.update_employee(
                employee_id,
                data["nume"],
                data["functie"],
                data["salariu"],
                data["departament"],
                data["data_angajare"],
            )
            flash(f"Datele angajatului „{data['nume']}” au fost actualizate.", "success")
            return redirect(url_for("index"))

        return render_template("employees.html", **_form_template_context(employee))

    @app.route("/employees/<int:employee_id>/delete", methods=["POST"])
    def employee_delete(employee_id: int):
        """Șterge un angajat."""
        employee = db.get_employee_by_id(employee_id)
        if employee and db.delete_employee(employee_id):
            flash(f"Angajatul „{employee['nume']}” a fost șters.", "success")
        else:
            flash("Angajatul nu a putut fi șters.", "error")
        return redirect(url_for("index"))

    @app.route("/reports")
    def reports():
        """Toate rapoartele pe o singură pagină."""
        employee_id = request.args.get("employee_id", type=int)
        payslip_employee = db.get_employee_by_id(employee_id) if employee_id else None

        fluturas = None
        if payslip_employee:
            fluturas = db.calculeaza_fluturas(payslip_employee["salariu"])

        return render_template(
            "reports.html",
            employees=db.get_all_employees(),
            payslip_employee=payslip_employee,
            fluturas=fluturas,
            report_month=datetime.now().strftime("%B %Y"),
            dept_data=db.get_salaries_by_department(),
            total=db.get_total_salary(),
            count=db.get_dashboard_stats()["count"],
            active_page="reports",
        )

    # Redirect-uri pentru link-uri vechi (dacă există în bookmark-uri)
    @app.route("/employees")
    def employees_redirect():
        return redirect(url_for("index", **request.args))

    @app.route("/reports/payslip")
    def report_payslip_redirect():
        args = request.query_string.decode()
        url = url_for("reports") + "#payslip"
        if args:
            url = url_for("reports") + "?" + args + "#payslip"
        return redirect(url)

    @app.route("/reports/departments")
    def report_departments_redirect():
        return redirect(url_for("reports") + "#departments")

    @app.route("/reports/total")
    def report_total_redirect():
        return redirect(url_for("reports") + "#total")


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
