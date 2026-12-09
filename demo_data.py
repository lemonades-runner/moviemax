import os
import shutil
from datetime import datetime, timedelta
import common


def reset_demo_data(make_backup=True):
    if make_backup and os.path.isdir(common.DATA_DIR):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = os.path.join(os.path.dirname(common.DATA_DIR), "backups", stamp)
        shutil.copytree(common.DATA_DIR, backup)
        print("Previous data backed up to: " + backup)
    os.makedirs(common.DATA_DIR, exist_ok=True)
    today = datetime.now()
    tomorrow = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    next_day = (today + timedelta(days=2)).strftime("%Y-%m-%d")
    yesterday = (today - timedelta(days=1)).strftime("%Y-%m-%d")
    now = common.now_text()
    common.write_table("movies.csv", [
        ["M001", "The Last Orbit", "110", "Science fiction"],
        ["M002", "A Sunny Weekend", "95", "Comedy"],
        ["M003", "River of Stars", "100", "Animation"],
    ])
    common.write_table("halls.csv", [
        ["H001", "Hall One", "20"],
        ["H002", "Hall Two", "15"],
    ])
    common.write_table("showtimes.csv", [
        ["S001", "M001", "H001", tomorrow + " 18:00", "scheduled"],
        ["S002", "M002", "H001", tomorrow + " 21:00", "scheduled"],
        ["S003", "M003", "H002", next_day + " 16:00", "scheduled"],
        ["S004", "M001", "H002", yesterday + " 18:00", "completed"],
    ])
    common.write_table("customers.csv", [
        ["C001", "Alex"], ["C002", "Maya"], ["C003", "Sam"],
    ])
    common.write_table("bookings.csv", [
        ["B001", "C001", "S001", "1;2", "adult", "4000", "active", now],
        ["B002", "C002", "S002", "3", "student", "1500", "active", now],
        ["B003", "C001", "S004", "1", "child", "1000", "active", yesterday + " 15:00"],
        ["B004", "C003", "S003", "5", "adult", "2000", "cancelled", now],
    ])
    common.write_table("payments.csv", [
        ["P001", "B001", "4000", "paid", now, now],
        ["P002", "B003", "1000", "paid", yesterday + " 15:05", yesterday + " 15:05"],
        ["P003", "B004", "2000", "refunded", now, now],
    ])
    common.write_table("session_notes.csv", [
        ["N001", "S004", "completed", "Demonstration session completed normally", yesterday + " 20:00"],
    ])
    common.check_integrity()
    print("Demo data ready. Upcoming sessions are dated relative to today.")
    print("S001: " + tomorrow + " 18:00. Seats 1 and 2 are already booked.")
    print("B001 is paid; B002 is unpaid; B004 is cancelled and refunded.")


if __name__ == "__main__":
    print("This replaces all demonstration data after making a backup.")
    print("Close main.py before resetting data.")
    answer = input("Type RESET to continue, or anything else to cancel: ").strip()
    if answer == "RESET":
        try:
            reset_demo_data()
        except (ValueError, OSError) as error:
            print("Reset could not finish: " + str(error))
            print("If a backup was created, restore it before running the program.")
    else:
        print("Reset cancelled.")
