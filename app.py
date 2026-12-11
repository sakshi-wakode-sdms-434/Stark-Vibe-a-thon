import os
import re
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database import get_db, init_db, table_is_available

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "stark-vibeathon-dev-change-in-production")

init_db()


def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return wrapped


@app.before_request
def load_db():
    if "db" not in g:
        g.db = get_db()


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


PHONE_RE = re.compile(r"^\+?[\d\s\-]{10,15}$")


def validate_reservation_form(data, exclude_id=None):
    errors = []
    name = (data.get("customer_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    party = data.get("party_size", "").strip()
    res_date = (data.get("reservation_date") or "").strip()
    res_time = (data.get("reservation_time") or "").strip()
    table_id = (data.get("table_id") or "").strip()

    if len(name) < 2:
        errors.append("Customer name must be at least 2 characters.")
    if not PHONE_RE.match(phone):
        errors.append("Enter a valid phone number (10–15 digits).")
    try:
        party_size = int(party)
        if party_size < 1 or party_size > 20:
            errors.append("Party size must be between 1 and 20.")
    except ValueError:
        errors.append("Party size must be a number.")
        party_size = None

    try:
        datetime.strptime(res_date, "%Y-%m-%d")
    except ValueError:
        errors.append("Choose a valid reservation date.")

    try:
        datetime.strptime(res_time, "%H:%M")
    except ValueError:
        errors.append("Choose a valid reservation time.")

    tid = None
    if table_id:
        try:
            tid = int(table_id)
        except ValueError:
            errors.append("Invalid table selection.")

    if not errors and tid and party_size:
        row = g.db.execute(
            "SELECT capacity, is_active FROM restaurant_tables WHERE id = ?", (tid,)
        ).fetchone()
        if not row or not row["is_active"]:
            errors.append("Selected table is not available.")
        elif party_size > row["capacity"]:
            errors.append(f"Party size exceeds table capacity ({row['capacity']}).")
        elif not table_is_available(g.db, tid, res_date, res_time, exclude_id):
            errors.append("That table is already booked for this date and time.")

    return errors, {
        "customer_name": name,
        "phone": phone,
        "party_size": party_size,
        "reservation_date": res_date,
        "reservation_time": res_time,
        "table_id": tid,
        "notes": (data.get("notes") or "").strip(),
    }


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("home.html")


@app.route("/home")
def home():
    return redirect(url_for("index"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or not password:
            flash("Username and password are required.", "error")
        else:
            user = g.db.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                flash("Welcome back!", "success")
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    today = date.today().isoformat()
    stats = {
        "today_reservations": g.db.execute(
            "SELECT COUNT(*) AS c FROM reservations WHERE reservation_date = ? AND status = 'confirmed'",
            (today,),
        ).fetchone()["c"],
        "waiting": g.db.execute(
            "SELECT COUNT(*) AS c FROM waiting_list WHERE status = 'waiting'"
        ).fetchone()["c"],
        "tables_active": g.db.execute(
            "SELECT COUNT(*) AS c FROM restaurant_tables WHERE is_active = 1"
        ).fetchone()["c"],
        "cancelled_today": g.db.execute(
            "SELECT COUNT(*) AS c FROM reservations WHERE reservation_date = ? AND status = 'cancelled'",
            (today,),
        ).fetchone()["c"],
    }
    upcoming = g.db.execute(
        """
        SELECT r.*, t.name AS table_name
        FROM reservations r
        LEFT JOIN restaurant_tables t ON r.table_id = t.id
        WHERE r.reservation_date >= ? AND r.status = 'confirmed'
        ORDER BY r.reservation_date, r.reservation_time
        LIMIT 8
        """,
        (today,),
    ).fetchall()
    return render_template("dashboard.html", stats=stats, upcoming=upcoming, today=today)


@app.route("/reservations")
@login_required
def reservations_list():
    status_filter = request.args.get("status", "active")
    if status_filter == "all":
        rows = g.db.execute(
            """
            SELECT r.*, t.name AS table_name
            FROM reservations r
            LEFT JOIN restaurant_tables t ON r.table_id = t.id
            ORDER BY r.reservation_date DESC, r.reservation_time DESC
            """
        ).fetchall()
    elif status_filter == "cancelled":
        rows = g.db.execute(
            """
            SELECT r.*, t.name AS table_name
            FROM reservations r
            LEFT JOIN restaurant_tables t ON r.table_id = t.id
            WHERE r.status = 'cancelled'
            ORDER BY r.reservation_date DESC
            """
        ).fetchall()
    else:
        rows = g.db.execute(
            """
            SELECT r.*, t.name AS table_name
            FROM reservations r
            LEFT JOIN restaurant_tables t ON r.table_id = t.id
            WHERE r.status IN ('confirmed', 'seated')
            ORDER BY r.reservation_date, r.reservation_time
            """
        ).fetchall()
    return render_template(
        "reservations.html", reservations=rows, status_filter=status_filter
    )


@app.route("/reservations/new", methods=["GET", "POST"])
@login_required
def reservation_new():
    tables = g.db.execute(
        "SELECT * FROM restaurant_tables WHERE is_active = 1 ORDER BY capacity, name"
    ).fetchall()
    form_data = {}
    if request.method == "POST":
        errors, form_data = validate_reservation_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            g.db.execute(
                """
                INSERT INTO reservations
                (customer_name, phone, party_size, reservation_date, reservation_time, table_id, status, notes)
                VALUES (?, ?, ?, ?, ?, ?, 'confirmed', ?)
                """,
                (
                    form_data["customer_name"],
                    form_data["phone"],
                    form_data["party_size"],
                    form_data["reservation_date"],
                    form_data["reservation_time"],
                    form_data["table_id"],
                    form_data["notes"],
                ),
            )
            g.db.commit()
            flash("Reservation created successfully.", "success")
            return redirect(url_for("reservations_list"))
    else:
        form_data = {
            "reservation_date": date.today().isoformat(),
            "reservation_time": "19:00",
        }
    return render_template(
        "reservation_form.html",
        reservation=None,
        tables=tables,
        form_data=form_data,
        title="New Reservation",
    )


@app.route("/reservations/<int:res_id>/edit", methods=["GET", "POST"])
@login_required
def reservation_edit(res_id):
    reservation = g.db.execute(
        "SELECT * FROM reservations WHERE id = ?", (res_id,)
    ).fetchone()
    if not reservation:
        flash("Reservation not found.", "error")
        return redirect(url_for("reservations_list"))
    if reservation["status"] == "cancelled":
        flash("Cancelled reservations cannot be edited.", "error")
        return redirect(url_for("reservations_list"))

    tables = g.db.execute(
        "SELECT * FROM restaurant_tables WHERE is_active = 1 ORDER BY capacity, name"
    ).fetchall()
    form_data = dict(reservation)
    if request.method == "POST":
        errors, form_data = validate_reservation_form(request.form, exclude_id=res_id)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            g.db.execute(
                """
                UPDATE reservations SET
                customer_name=?, phone=?, party_size=?, reservation_date=?,
                reservation_time=?, table_id=?, notes=?
                WHERE id=?
                """,
                (
                    form_data["customer_name"],
                    form_data["phone"],
                    form_data["party_size"],
                    form_data["reservation_date"],
                    form_data["reservation_time"],
                    form_data["table_id"],
                    form_data["notes"],
                    res_id,
                ),
            )
            g.db.commit()
            flash("Reservation updated.", "success")
            return redirect(url_for("reservations_list"))
    return render_template(
        "reservation_form.html",
        reservation=reservation,
        tables=tables,
        form_data=form_data,
        title="Edit Reservation",
    )


@app.route("/reservations/<int:res_id>/cancel", methods=["POST"])
@login_required
def reservation_cancel(res_id):
    res = g.db.execute("SELECT status FROM reservations WHERE id = ?", (res_id,)).fetchone()
    if not res:
        flash("Reservation not found.", "error")
    elif res["status"] == "cancelled":
        flash("Already cancelled.", "error")
    else:
        g.db.execute(
            "UPDATE reservations SET status = 'cancelled', table_id = NULL WHERE id = ?",
            (res_id,),
        )
        g.db.commit()
        flash("Reservation cancelled.", "success")
    return redirect(url_for("reservations_list"))


@app.route("/tables")
@login_required
def tables_view():
    view_date = request.args.get("date") or date.today().isoformat()
    view_time = request.args.get("time") or "19:00"
    try:
        datetime.strptime(view_date, "%Y-%m-%d")
        datetime.strptime(view_time, "%H:%M")
    except ValueError:
        flash("Invalid date or time filter.", "error")
        view_date = date.today().isoformat()
        view_time = "19:00"

    tables = g.db.execute(
        "SELECT * FROM restaurant_tables WHERE is_active = 1 ORDER BY zone, name"
    ).fetchall()
    availability = []
    for t in tables:
        booking = g.db.execute(
            """
            SELECT customer_name, party_size FROM reservations
            WHERE table_id = ? AND reservation_date = ? AND reservation_time = ?
            AND status IN ('confirmed', 'seated')
            """,
            (t["id"], view_date, view_time),
        ).fetchone()
        availability.append(
            {
                "table": t,
                "available": booking is None,
                "booking": booking,
            }
        )
    return render_template(
        "tables.html",
        availability=availability,
        view_date=view_date,
        view_time=view_time,
    )


@app.route("/waiting")
@login_required
def waiting_list():
    entries = g.db.execute(
        """
        SELECT * FROM waiting_list
        ORDER BY CASE status WHEN 'waiting' THEN 0 ELSE 1 END, joined_at
        """
    ).fetchall()
    tables = g.db.execute(
        "SELECT * FROM restaurant_tables WHERE is_active = 1 ORDER BY capacity"
    ).fetchall()
    return render_template("waiting.html", entries=entries, tables=tables)


@app.route("/waiting/add", methods=["POST"])
@login_required
def waiting_add():
    name = (request.form.get("customer_name") or "").strip()
    phone = (request.form.get("phone") or "").strip()
    party = request.form.get("party_size", "").strip()
    notes = (request.form.get("notes") or "").strip()
    errors = []
    if len(name) < 2:
        errors.append("Name is required.")
    if not PHONE_RE.match(phone):
        errors.append("Valid phone required.")
    try:
        party_size = int(party)
        if party_size < 1 or party_size > 20:
            errors.append("Party size 1–20.")
    except ValueError:
        errors.append("Invalid party size.")
        party_size = None
    if errors:
        for e in errors:
            flash(e, "error")
    else:
        g.db.execute(
            "INSERT INTO waiting_list (customer_name, phone, party_size, notes) VALUES (?, ?, ?, ?)",
            (name, phone, party_size, notes),
        )
        g.db.commit()
        flash("Guest added to waiting list.", "success")
    return redirect(url_for("waiting_list"))


@app.route("/waiting/<int:entry_id>/seat", methods=["POST"])
@login_required
def waiting_seat(entry_id):
    entry = g.db.execute(
        "SELECT * FROM waiting_list WHERE id = ? AND status = 'waiting'", (entry_id,)
    ).fetchone()
    if not entry:
        flash("Waiting entry not found.", "error")
        return redirect(url_for("waiting_list"))

    table_id = request.form.get("table_id", "").strip()
    res_date = (request.form.get("reservation_date") or date.today().isoformat()).strip()
    res_time = (request.form.get("reservation_time") or "19:00").strip()
    try:
        tid = int(table_id)
    except ValueError:
        flash("Select a table.", "error")
        return redirect(url_for("waiting_list"))

    fake = {
        "customer_name": entry["customer_name"],
        "phone": entry["phone"],
        "party_size": str(entry["party_size"]),
        "reservation_date": res_date,
        "reservation_time": res_time,
        "table_id": str(tid),
        "notes": entry["notes"] or "From waiting list",
    }
    errors, data = validate_reservation_form(fake)
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("waiting_list"))

    g.db.execute(
        """
        INSERT INTO reservations
        (customer_name, phone, party_size, reservation_date, reservation_time, table_id, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, 'confirmed', ?)
        """,
        (
            data["customer_name"],
            data["phone"],
            data["party_size"],
            data["reservation_date"],
            data["reservation_time"],
            data["table_id"],
            data["notes"],
        ),
    )
    g.db.execute(
        "UPDATE waiting_list SET status = 'seated' WHERE id = ?", (entry_id,)
    )
    g.db.commit()
    flash("Guest seated — reservation created.", "success")
    return redirect(url_for("waiting_list"))


@app.route("/waiting/<int:entry_id>/cancel", methods=["POST"])
@login_required
def waiting_cancel(entry_id):
    g.db.execute(
        "UPDATE waiting_list SET status = 'cancelled' WHERE id = ? AND status = 'waiting'",
        (entry_id,),
    )
    g.db.commit()
    flash("Removed from waiting list.", "success")
    return redirect(url_for("waiting_list"))


@app.route("/customers")
@login_required
def customers():
    rows = g.db.execute(
        """
        SELECT customer_name, phone,
               COUNT(*) AS visits,
               MAX(reservation_date) AS last_visit
        FROM reservations
        WHERE status != 'cancelled'
        GROUP BY customer_name, phone
        ORDER BY visits DESC, last_visit DESC
        """
    ).fetchall()
    return render_template("customers.html", customers=rows)


@app.route("/reports")
@login_required
def reports():
    by_status = g.db.execute(
        "SELECT status, COUNT(*) AS c FROM reservations GROUP BY status"
    ).fetchall()
    by_zone = g.db.execute(
        """
        SELECT t.zone, COUNT(r.id) AS c
        FROM reservations r
        JOIN restaurant_tables t ON r.table_id = t.id
        WHERE r.status IN ('confirmed', 'seated')
        GROUP BY t.zone
        """
    ).fetchall()
    top_tables = g.db.execute(
        """
        SELECT t.name, COUNT(r.id) AS c
        FROM reservations r
        JOIN restaurant_tables t ON r.table_id = t.id
        WHERE r.status != 'cancelled'
        GROUP BY t.id
        ORDER BY c DESC
        LIMIT 5
        """
    ).fetchall()
    return render_template(
        "reports.html", by_status=by_status, by_zone=by_zone, top_tables=top_tables
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="127.0.0.1", port=port)