import csv
import os
from datetime import datetime


DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DATE_FORMAT = "%Y-%m-%d %H:%M"
TICKET_TYPES = ["adult", "student", "child"]
TICKET_PRICES = [2000, 1500, 1000]  # MYR cents: 20.00, 15.00, 10.00
SHOW_STATUSES = ["scheduled", "showing", "completed", "cancelled"]

TABLES = [
    ["movies.csv", ["movie_id", "title", "duration_minutes", "genre"], "M"],
    ["halls.csv", ["hall_id", "name", "capacity"], "H"],
    ["showtimes.csv", ["showtime_id", "movie_id", "hall_id", "start_time", "status"], "S"],
    ["customers.csv", ["customer_id", "name"], "C"],
    ["bookings.csv", ["booking_id", "customer_id", "showtime_id", "seats", "ticket_type", "total_cents", "status", "created_at"], "B"],
    ["payments.csv", ["payment_id", "booking_id", "amount_cents", "status", "paid_at", "updated_at"], "P"],
    ["session_notes.csv", ["note_id", "showtime_id", "recorded_status", "note", "created_at"], "N"],
]


def table_definition(filename):
    for table in TABLES:
        if table[0] == filename:
            return table
    raise ValueError("Unknown data file: " + filename)


def positive_integer(value, label):
    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError(label + " must be a whole number.")
    if str(number) != str(value) or number < 1:
        raise ValueError(label + " must be a positive whole number.")
    return number


def parse_datetime(text):
    try:
        value = datetime.strptime(text, DATE_FORMAT)
    except (ValueError, TypeError):
        raise ValueError("Use a real date and time in YYYY-MM-DD HH:MM format.")
    if value.strftime(DATE_FORMAT) != text:
        raise ValueError("Use YYYY-MM-DD HH:MM, including leading zeros.")
    return value


def now_text():
    return datetime.now().strftime(DATE_FORMAT)


def is_future(text):
    return parse_datetime(text) > datetime.now()


def money(cents):
    cents = int(cents)
    return "MYR " + str(cents // 100) + "." + str(cents % 100).zfill(2)


def ticket_price(ticket_type):
    for index in range(len(TICKET_TYPES)):
        if TICKET_TYPES[index] == ticket_type:
            return TICKET_PRICES[index]
    raise ValueError("Ticket type must be adult, student or child.")


def decode_seats(text):
    seats = []
    for part in text.split(";"):
        number = positive_integer(part.strip(), "Seat")
        if number in seats:
            raise ValueError("The same seat cannot appear twice in one booking.")
        seats.append(number)
    if not seats:
        raise ValueError("Choose at least one seat.")
    return seats


def encode_seats(seats):
    parts = []
    for seat in seats:
        parts.append(str(seat))
    return ";".join(parts)


def validate_row(filename, row):
    table = table_definition(filename)
    if len(row) != len(table[1]):
        raise ValueError("Wrong number of columns in " + filename + ".")
    for value in row:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Empty or invalid field in " + filename + ".")
        if "\n" in value or "\r" in value:
            raise ValueError("Fields must contain one line in " + filename + ".")
    if not row[0].startswith(table[2]) or not row[0][1:].isdigit():
        raise ValueError("Invalid record ID in " + filename + ".")
    if filename == "movies.csv":
        positive_integer(row[2], "Duration")
    elif filename == "halls.csv":
        positive_integer(row[2], "Capacity")
    elif filename == "showtimes.csv":
        parse_datetime(row[3])
        if row[4] not in SHOW_STATUSES:
            raise ValueError("Invalid showtime status.")
    elif filename == "bookings.csv":
        seats = decode_seats(row[3])
        price = ticket_price(row[4])
        total = positive_integer(row[5], "Booking total")
        if total != len(seats) * price:
            raise ValueError("Booking total does not match the fixed ticket prices.")
        if row[6] not in ["active", "cancelled"]:
            raise ValueError("Invalid booking status.")
        parse_datetime(row[7])
    elif filename == "payments.csv":
        positive_integer(row[2], "Payment amount")
        if row[3] not in ["paid", "void", "refunded"]:
            raise ValueError("Invalid payment status.")
        parse_datetime(row[4])
        parse_datetime(row[5])
    elif filename == "session_notes.csv":
        if row[2] not in SHOW_STATUSES:
            raise ValueError("Invalid status in session note.")
        parse_datetime(row[4])


def ensure_files():
    os.makedirs(DATA_DIR, exist_ok=True)
    existing = 0
    for table in TABLES:
        if os.path.exists(os.path.join(DATA_DIR, table[0])):
            existing += 1
    if existing > 0 and existing < len(TABLES):
        raise ValueError("Some CSV files are missing. Restore the complete dataset or use the explicit demo reset.")
    for table in TABLES:
        path = os.path.join(DATA_DIR, table[0])
        if not os.path.exists(path):
            with open(path, "w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerow(table[1])
            print("Created empty data file: " + table[0])


def read_table(filename):
    table = table_definition(filename)
    path = os.path.join(DATA_DIR, filename)
    rows = []
    ids = []
    try:
        with open(path, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.reader(file, strict=True)
            header = next(reader, None)
            if header != table[1]:
                raise ValueError("Incorrect or missing header in " + filename + ".")
            for row in reader:
                if not row:
                    continue
                validate_row(filename, row)
                if row[0] in ids:
                    raise ValueError("Duplicate record ID in " + filename + ".")
                ids.append(row[0])
                rows.append(row)
    except csv.Error as error:
        raise ValueError("Invalid CSV in " + filename + ": " + str(error))
    return rows


def write_table(filename, rows):
    table = table_definition(filename)
    ids = []
    for row in rows:
        validate_row(filename, row)
        if row[0] in ids:
            raise ValueError("Duplicate record ID in " + filename + ".")
        ids.append(row[0])
    path = os.path.join(DATA_DIR, filename)
    temporary_path = path + ".tmp"
    try:
        with open(temporary_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(table[1])
            writer.writerows(rows)
        os.replace(temporary_path, path)
    except OSError:
        if os.path.exists(temporary_path):
            try:
                os.remove(temporary_path)
            except OSError:
                pass
        raise


def find_row(rows, record_id):
    for row in rows:
        if row[0] == record_id:
            return row
    return None


def require_row(filename, record_id, label):
    row = find_row(read_table(filename), record_id)
    if row is None:
        raise ValueError(label + " not found: " + record_id)
    return row


def new_id(rows, prefix):
    largest = 0
    for row in rows:
        if row[0].startswith(prefix):
            number = int(row[0][len(prefix):])
            if number > largest:
                largest = number
    return prefix + str(largest + 1).zfill(3)


def occupied_seats(showtime_id, exclude_booking_id=""):
    seats = []
    for row in read_table("bookings.csv"):
        if row[2] == showtime_id and row[6] == "active" and row[0] != exclude_booking_id:
            for seat in decode_seats(row[3]):
                seats.append(seat)
    return seats


def paid_payment(booking_id):
    for row in read_table("payments.csv"):
        if row[1] == booking_id and row[3] == "paid":
            return row
    return None


def print_rows(headers, rows):
    print(" | ".join(headers))
    print("-" * 72)
    if not rows:
        print("No records found.")
    for row in rows:
        parts = []
        for value in row:
            parts.append(str(value))
        print(" | ".join(parts))


def show_table(filename):
    print_rows(table_definition(filename)[1], read_table(filename))


def display_showtimes(only_available=False):
    result = []
    movies = read_table("movies.csv")
    halls = read_table("halls.csv")
    for show in read_table("showtimes.csv"):
        if only_available and (show[4] != "scheduled" or not is_future(show[3])):
            continue
        movie = find_row(movies, show[1])
        hall = find_row(halls, show[2])
        if movie is None or hall is None:
            raise ValueError("A showtime references a missing movie or hall.")
        free = int(hall[2]) - len(occupied_seats(show[0]))
        result.append([show[0], movie[1], hall[1], show[3], show[4], str(free) + "/" + hall[2]])
    print_rows(["ID", "Movie", "Hall", "Start", "Status", "Free/Capacity"], result)


def ask_text(prompt):
    while True:
        text = input(prompt).strip()
        if text and "\n" not in text and "\r" not in text:
            return text
        print("Please enter a non-empty single line.")


def ask_int(prompt, minimum=1, maximum=None):
    while True:
        text = input(prompt).strip()
        try:
            number = int(text)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if number < minimum or (maximum is not None and number > maximum):
            print("Number is outside the allowed range.")
            continue
        return number


def ask_choice(prompt, choices):
    while True:
        choice = input(prompt).strip().lower()
        if choice in choices:
            return choice
        print("Choose: " + ", ".join(choices))


def ask_datetime(prompt):
    while True:
        text = input(prompt).strip()
        try:
            parse_datetime(text)
            return text
        except ValueError as error:
            print(error)


def confirm(prompt):
    return ask_choice(prompt + " (y/n): ", ["y", "n"]) == "y"


def select_customer():
    customers = read_table("customers.csv")
    print_rows(["Customer ID", "Name"], customers)
    identity = ask_text("Customer ID, or NEW to register a demo customer: ").upper()
    if identity == "NEW":
        name = ask_text("Customer name: ")
        identity = new_id(customers, "C")
        customers.append([identity, name])
        write_table("customers.csv", customers)
        print("Customer created: " + identity)
    elif find_row(customers, identity) is None:
        raise ValueError("Customer not found.")
    return identity


def save_report(filename, lines):
    directory = os.path.join(os.path.dirname(DATA_DIR), "reports")
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, filename)
    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("Report saved to: " + path)
    return path


def check_integrity():
    movies = read_table("movies.csv")
    halls = read_table("halls.csv")
    shows = read_table("showtimes.csv")
    customers = read_table("customers.csv")
    bookings = read_table("bookings.csv")
    payments = read_table("payments.csv")
    notes = read_table("session_notes.csv")
    for show in shows:
        if find_row(movies, show[1]) is None or find_row(halls, show[2]) is None:
            raise ValueError("Showtime " + show[0] + " references missing data.")
    reserved = []
    for booking in bookings:
        show = find_row(shows, booking[2])
        if show is None or find_row(customers, booking[1]) is None:
            raise ValueError("Booking " + booking[0] + " references missing data.")
        hall = find_row(halls, show[2])
        for seat in decode_seats(booking[3]):
            if seat > int(hall[2]):
                raise ValueError("Booking contains a seat outside its hall.")
            if booking[6] == "active":
                key = show[0] + ":" + str(seat)
                if key in reserved:
                    raise ValueError("A seat is double-booked in the data files.")
                reserved.append(key)
        if booking[6] == "active" and show[4] == "cancelled":
            raise ValueError("Cancelled showtime has an active booking.")
    paid_bookings = []
    for payment in payments:
        booking = find_row(bookings, payment[1])
        if booking is None:
            raise ValueError("Payment references a missing booking.")
        if payment[3] == "paid":
            if payment[1] in paid_bookings:
                raise ValueError("A booking has more than one current payment.")
            if payment[2] != booking[5]:
                raise ValueError("Paid amount differs from the booking total.")
            paid_bookings.append(payment[1])
    for note in notes:
        if find_row(shows, note[1]) is None:
            raise ValueError("A session note references a missing showtime.")
