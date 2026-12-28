"""
Retail Sales & Inventory Management Dashboard
Main Flask application - connects all modules and pages.

Run:  python app.py   then open http://127.0.0.1:5000
"""
import os
import shutil

from flask import Flask, render_template, request, redirect, url_for, flash
from modules.data_processor import DataProcessor
from modules.sales_analyzer import SalesAnalyzer
from modules.inventory_manager import InventoryManager
from modules.email_notifier import EmailNotifier
from modules.settings_manager import SettingsManager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Vercel's project folder is read-only: only /tmp can be written, and it is temporary
ON_VERCEL = bool(os.environ.get("VERCEL")) or not os.access(BASE_DIR, os.W_OK)
DATA_DIR = "/tmp/retail_data" if ON_VERCEL else os.path.join(BASE_DIR, "data")
SAMPLE_DIR = os.path.join(BASE_DIR, "sample_data")
SALES_FILE = os.path.join(DATA_DIR, "sales.csv")
INVENTORY_FILE = os.path.join(DATA_DIR, "inventory.csv")

# Vercel serves public/ from its CDN, so public/static/x is available at /static/x
app = Flask(__name__, static_folder="public/static", static_url_path="/static")
# Needed for flash messages. Set SECRET_KEY in the Vercel environment variables.
app.secret_key = os.environ.get("SECRET_KEY", "retail-dashboard-internship")
os.makedirs(DATA_DIR, exist_ok=True)

settings_manager = SettingsManager(os.path.join(BASE_DIR, "settings.json"))


def copy_sample_data():
    # copyfile (not copy) so the read-only permission on Vercel is not copied too
    shutil.copyfile(os.path.join(SAMPLE_DIR, "sales.csv"), SALES_FILE)
    shutil.copyfile(os.path.join(SAMPLE_DIR, "inventory.csv"), INVENTORY_FILE)


# Every new Vercel instance starts with an empty /tmp, so fill it with the sample data
if ON_VERCEL and not (os.path.exists(SALES_FILE) and os.path.exists(INVENTORY_FILE)):
    copy_sample_data()


# ---------- Helper functions ----------

def data_available():
    return os.path.exists(SALES_FILE) and os.path.exists(INVENTORY_FILE)


def load_data():
    """Read both CSVs using the DataProcessor class."""
    settings = settings_manager.load()
    processor = DataProcessor(SALES_FILE, INVENTORY_FILE)
    sales_df = processor.load_sales()
    inventory_df = processor.load_inventory(int(settings["default_threshold"]))
    return sales_df, inventory_df


def send_alert():
    """Find low-stock items and email them. Returns (success, message)."""
    _, inventory_df = load_data()
    low_items = InventoryManager(inventory_df).get_low_stock_items()
    notifier = EmailNotifier(settings_manager.load())
    return notifier.send_low_stock_alert(low_items)


# ---------- Routes (pages) ----------

@app.route("/")
def home():
    if data_available():
        return redirect(url_for("dashboard"))
    return redirect(url_for("upload"))


@app.route("/upload", methods=["GET", "POST"])
def upload():
    """Module 1: Upload sales and inventory CSV files."""
    if request.method == "POST":
        sales_file = request.files.get("sales_file")
        inventory_file = request.files.get("inventory_file")

        if not sales_file or sales_file.filename == "" or \
                not inventory_file or inventory_file.filename == "":
            flash("Please choose both CSV files.", "danger")
            return redirect(url_for("upload"))

        if not (sales_file.filename.endswith(".csv") and inventory_file.filename.endswith(".csv")):
            flash("Only .csv files are allowed.", "danger")
            return redirect(url_for("upload"))

        # Save to temporary names first, check them, then replace old data
        temp_sales = os.path.join(DATA_DIR, "temp_sales.csv")
        temp_inventory = os.path.join(DATA_DIR, "temp_inventory.csv")
        sales_file.save(temp_sales)
        inventory_file.save(temp_inventory)

        try:
            processor = DataProcessor(temp_sales, temp_inventory)
            sales_df = processor.load_sales()
            processor.load_inventory()
            if sales_df.empty:
                raise ValueError("Sales CSV has no valid rows.")
        except Exception as e:
            os.remove(temp_sales)
            os.remove(temp_inventory)
            flash(f"Upload failed: {e}", "danger")
            return redirect(url_for("upload"))

        os.replace(temp_sales, SALES_FILE)
        os.replace(temp_inventory, INVENTORY_FILE)
        flash(f"Files uploaded successfully. {len(sales_df)} sales rows loaded.", "success")

        # Automatic alert after upload (if switched on in Settings)
        if settings_manager.load().get("auto_alert"):
            success, message = send_alert()
            flash("Auto alert: " + message, "success" if success else "warning")

        return redirect(url_for("dashboard"))

    return render_template("upload.html", has_data=data_available(), on_vercel=ON_VERCEL)


@app.route("/load-sample")
def load_sample():
    """Copy the sample CSVs so the dashboard can be tried quickly."""
    copy_sample_data()
    flash("Sample data loaded.", "success")
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    """Modules 3, 5, 6: Sales analytics with filters and charts."""
    if not data_available():
        flash("Please upload data first.", "warning")
        return redirect(url_for("upload"))

    try:
        sales_df, inventory_df = load_data()
    except Exception as e:
        flash(f"Could not read data: {e}", "danger")
        return redirect(url_for("upload"))

    analyzer = SalesAnalyzer(sales_df)
    min_date, max_date = analyzer.get_date_range()

    # Module 5: read filter values from the URL (Flask request)
    filters = {
        "start_date": request.args.get("start_date", min_date),
        "end_date": request.args.get("end_date", max_date),
        "category": request.args.get("category", "All"),
        "store": request.args.get("store", "All"),
    }
    analyzer.filter_data(**filters)

    inventory = InventoryManager(inventory_df)

    return render_template(
        "dashboard.html",
        filters=filters,
        categories=analyzer.get_categories(),
        stores=analyzer.get_stores(),
        min_date=min_date,
        max_date=max_date,
        kpis=analyzer.get_kpis(),
        daily=analyzer.get_daily_revenue(),
        top_skus=analyzer.get_top_skus(10),
        category_summary=analyzer.get_category_summary(),
        stock_summary=inventory.get_summary(),
        no_data=analyzer.data.empty,
    )


@app.route("/inventory")
def inventory():
    """Module 4: Stock levels and low-stock list."""
    if not data_available():
        flash("Please upload data first.", "warning")
        return redirect(url_for("upload"))

    _, inventory_df = load_data()
    manager = InventoryManager(inventory_df)
    status_filter = request.args.get("status", "All")
    items = manager.get_stock_report()
    if status_filter != "All":
        items = [i for i in items if i["status"] == status_filter]

    return render_template(
        "inventory.html",
        items=items,
        summary=manager.get_summary(),
        status_filter=status_filter,
        email_ready=EmailNotifier(settings_manager.load()).is_configured(),
    )


@app.route("/send-alert", methods=["POST"])
def send_alert_route():
    """Module 7: Send the low-stock email when the button is clicked."""
    if not data_available():
        flash("Please upload data first.", "warning")
        return redirect(url_for("upload"))
    success, message = send_alert()
    flash(message, "success" if success else "danger")
    return redirect(url_for("inventory"))


@app.route("/settings", methods=["GET", "POST"])
def settings():
    """Email settings entered from the web page (saved in settings.json)."""
    # The deployed site is public, so visitors must not be able to change these.
    # There the settings come from environment variables instead.
    if ON_VERCEL:
        if request.method == "POST":
            flash("Email settings can only be changed in the Vercel environment variables.", "warning")
            return redirect(url_for("settings"))
        email_ready = EmailNotifier(settings_manager.load()).is_configured()
        return render_template("settings.html", on_vercel=True, email_ready=email_ready)

    current = settings_manager.load()

    if request.method == "POST":
        password = request.form.get("sender_password", "").strip()
        new_settings = {
            "smtp_server": request.form.get("smtp_server", "").strip(),
            "smtp_port": int(request.form.get("smtp_port") or 587),
            "sender_email": request.form.get("sender_email", "").strip(),
            # keep the old password if the box is left empty
            "sender_password": password if password else current["sender_password"],
            "receiver_email": request.form.get("receiver_email", "").strip(),
            "default_threshold": int(request.form.get("default_threshold") or 10),
            "auto_alert": request.form.get("auto_alert") == "on",
        }
        settings_manager.save(new_settings)
        flash("Settings saved.", "success")

        if request.form.get("action") == "test":
            success, message = EmailNotifier(settings_manager.load()).send_test_email()
            flash(message, "success" if success else "danger")

        return redirect(url_for("settings"))

    return render_template("settings.html", s=current)


if __name__ == "__main__":
    app.run(debug=True)
