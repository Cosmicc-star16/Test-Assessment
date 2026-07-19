"""
Equipment Rental — a small booking app.

Run it with:
    python app.py
Then open http://localhost:5000 in your browser.

Business rules:
  - A booking reserves one piece of equipment for a date range.
  - Rentals are billed *inclusively*: both the start day and the end day count.
    (A pick-up-and-return-same-day rental is therefore 1 day.)
  - You cannot book a piece of equipment for dates that overlap an existing booking,
    EXCEPT for same-day turnover: a new booking may start on the same day an
    existing booking for that equipment ends (or end on the day another booking
    starts). That single shared day is not a conflict; any other overlap still is.
  - Rentals of 7 days or more get a 10% discount off the total.
"""

from datetime import date
from flask import Flask, request, jsonify, send_file
import json
import os

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

EQUIPMENT = [
    {"id": 1, "name": "Canon DSLR Camera", "daily_rate": 1500.0, "status": "available"},
    {"id": 2, "name": "Cordless Drill",     "daily_rate": 480.0,  "status": "available"},
    {"id": 3, "name": "HD Projector",       "daily_rate": 900.0, "status": "maintenance"},
    {"id": 4, "name": "PA Speaker System",  "daily_rate": 1800.0, "status": "available"},
]

BOOKINGS_FILE = "bookings.json"


def load_bookings():
    if os.path.exists(BOOKINGS_FILE):
        with open(BOOKINGS_FILE) as f:
            return json.load(f)
    return []


def save_bookings(bookings):
    with open(BOOKINGS_FILE, "w") as f:
        json.dump(bookings, f, indent=2)


def get_equipment(equipment_id):
    for item in EQUIPMENT:
        if item["id"] == equipment_id:
            return item
    return None


# ---------------------------------------------------------------------------
# Booking logic
# ---------------------------------------------------------------------------

def parse_date(value):
    return date.fromisoformat(value)


def rental_days(from_date, to_date):
    return (to_date - from_date).days + 1



def dates_overlap(start_a, end_a, start_b, end_b):
    return start_a < end_b and start_b < end_a


def find_conflicting_booking(equipment_id, from_date, to_date, bookings):
    for b in bookings:
        if b["equipment_id"] != equipment_id:
            continue
        if b.get("status") == "cancelled":
            continue
        b_from = parse_date(b["from_date"])
        b_to = parse_date(b["to_date"])
        if dates_overlap(from_date, to_date, b_from, b_to):
            return b
    return None


def calculate_total(daily_rate, days):
    total = daily_rate * days
    if days >= 7:
        total *= 0.9
    return round(total, 2)


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_file("index.html")


@app.route("/api/equipment")
def list_equipment():
    available = [item for item in EQUIPMENT if item["status"] != "maintenance"]
    return jsonify(available)


@app.route("/api/bookings")
def list_bookings():
    return jsonify(load_bookings())


@app.route("/api/availability")
def availability():
    from_date = parse_date(request.args["from"])
    to_date = parse_date(request.args["to"])
    bookings = load_bookings()

    available = []
    for item in EQUIPMENT:
        conflict = find_conflicting_booking(item["id"], from_date, to_date, bookings)
        if conflict is None:
            available.append(item)
    return jsonify(available)


@app.route("/api/bookings", methods=["POST"])
def create_booking():
    data = request.get_json(force=True)

    equipment = get_equipment(data.get("equipment_id"))
    if equipment is None:
        return jsonify({"error": "Unknown equipment"}), 400

    if equipment["status"] == "maintenance":
        return jsonify({"error": f"{equipment['name']} is under maintenance and cannot be booked"}), 400

    if not data.get("customer", "").strip():
        return jsonify({"error": "Customer name is required"}), 400

    if not data.get("from_date"):
        return jsonify({"error": "Start date is required"}), 400

    if not data.get("to_date"):
        return jsonify({"error": "End date is required"}), 400

    from_date = parse_date(data["from_date"])
    to_date = parse_date(data["to_date"])
    if to_date < from_date:
        return jsonify({"error": "End date cannot be before start date"}), 400

    bookings = load_bookings()
    conflict = find_conflicting_booking(equipment["id"], from_date, to_date, bookings)
    if conflict is not None:
        return jsonify({
            "error": f"{equipment['name']} is already booked from "
                     f"{conflict['from_date']} to {conflict['to_date']}"
        }), 409

    days = rental_days(from_date, to_date)
    total = calculate_total(equipment["daily_rate"], days)

    booking = {
        "id": (max([b["id"] for b in bookings]) + 1) if bookings else 1,
        "equipment_id": equipment["id"],
        "equipment_name": equipment["name"],
        "customer": data.get("customer", ""),
        "from_date": data["from_date"],
        "to_date": data["to_date"],
        "total": total,
        "status": "confirmed",
    }
    bookings.append(booking)
    save_bookings(bookings)
    return jsonify(booking), 201


if __name__ == "__main__":
    app.run(debug=True, port=5000)
