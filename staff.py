import common


def set_show_status(showtime_id, status):
    status = status.strip().lower()
    if status not in ["scheduled", "showing", "completed", "cancelled"]:
        raise ValueError("Unknown session status.")
    shows = common.read_table("showtimes.csv")
    show = common.find_row(shows, showtime_id)
    if show is None:
        raise ValueError("Showtime not found.")
    old_status = show[4]
    if status == old_status:
        raise ValueError("The session already has that status.")
    if old_status == "completed" or old_status == "cancelled":
        raise ValueError("Completed and cancelled sessions cannot be reopened.")
    if old_status == "scheduled" and status not in ["showing", "cancelled"]:
        raise ValueError("A scheduled session can become showing or cancelled.")
    if old_status == "showing" and status != "completed":
        raise ValueError("A showing session can only become completed.")
    if status in ["showing", "completed"] and common.is_future(show[3]):
        raise ValueError("The session has not reached its start time yet.")
    if status == "cancelled":
        for booking in common.read_table("bookings.csv"):
            if booking[2] == showtime_id and booking[6] == "active":
                raise ValueError("Cancel the active bookings before cancelling this session.")
    show[4] = status
    common.write_table("showtimes.csv", shows)


def add_note(showtime_id, text):
    text = text.strip()
    if text == "" or "\n" in text or "\r" in text:
        raise ValueError("The note must be nonempty and on one line.")
    show = common.require_row("showtimes.csv", showtime_id, "Showtime")
    notes = common.read_table("session_notes.csv")
    note_id = common.new_id(notes, "N")
    notes.append([note_id, showtime_id, show[4], text, common.now_text()])
    common.write_table("session_notes.csv", notes)
    return note_id


def delete_note(note_id):
    notes = common.read_table("session_notes.csv")
    note = common.find_row(notes, note_id)
    if note is None:
        raise ValueError("Session note not found.")
    notes.remove(note)
    common.write_table("session_notes.csv", notes)


def view_sessions(status=""):
    rows = []
    movies = common.read_table("movies.csv")
    halls = common.read_table("halls.csv")
    for show in common.read_table("showtimes.csv"):
        if status != "" and show[4] != status:
            continue
        movie = common.find_row(movies, show[1])
        hall = common.find_row(halls, show[2])
        if movie is None or hall is None:
            raise ValueError("Showtime refers to a missing movie or hall.")
        capacity = int(hall[2])
        free = capacity - len(common.occupied_seats(show[0]))
        rows.append([show[0], movie[1], hall[1], show[3], show[4], str(free), str(capacity)])
    common.print_rows(["ID", "Movie", "Hall", "Start", "Status", "Free", "Capacity"], rows)


def view_notes(showtime_id=""):
    rows = []
    for note in common.read_table("session_notes.csv"):
        if showtime_id == "" or note[1] == showtime_id:
            rows.append(note)
    common.print_rows(["Note", "Showtime", "Recorded status", "Text", "Created"], rows)
    print("Recorded status is a historical snapshot. Real status is in showtimes.csv.")


def occupancy_report():
    movies = common.read_table("movies.csv")
    halls = common.read_table("halls.csv")
    shows = common.read_table("showtimes.csv")
    lines = ["MOVIEMAX SESSION OCCUPANCY", "Generated: " + common.now_text()]
    lines.append("Occupancy = seats in active bookings / hall capacity * 100.")
    lines.append("Active bookings include paid and unpaid reservations.")
    lines.append("Cancelled bookings do not occupy seats.")
    lines.append("")
    if len(shows) == 0:
        lines.append("No showtimes found.")
    for show in shows:
        movie = common.find_row(movies, show[1])
        hall = common.find_row(halls, show[2])
        if movie is None or hall is None:
            raise ValueError("Showtime refers to a missing movie or hall.")
        capacity = int(hall[2])
        occupied = len(common.occupied_seats(show[0]))
        percentage = occupied * 100 / capacity
        lines.append(show[0] + " | " + movie[1] + " | " + hall[1])
        lines.append("  " + show[3] + " | " + show[4])
        lines.append("  Reserved: " + str(occupied) + "/" + str(capacity)
                     + " | Free: " + str(capacity - occupied)
                     + " | Occupancy: " + format(percentage, ".1f") + "%")
    return common.save_report("session_occupancy.txt", lines)


def menu():
    while True:
        print("\nCINEMA STAFF - Member 4")
        print("1 View all sessions and seat availability")
        print("2 View scheduled sessions")
        print("3 Update session status or cancel a session")
        print("4 Add a session note or cancellation record")
        print("5 View session notes\n6 Delete an incorrect note or status record")
        print("7 Session occupancy report\n0 Back to role menu")
        choice = input("Choose: ").strip()
        try:
            if choice == "0":
                return
            elif choice == "1":
                view_sessions()
            elif choice == "2":
                view_sessions("scheduled")
            elif choice == "3":
                showtime_id = common.ask_text("Showtime ID: ").upper()
                show = common.require_row("showtimes.csv", showtime_id, "Showtime")
                print("Current status: " + show[4])
                status = common.ask_choice("New status (showing/completed/cancelled): ",
                                           ["showing", "completed", "cancelled"])
                if common.confirm("Change " + showtime_id + " to " + status + "?"):
                    set_show_status(showtime_id, status)
                    print("Session status updated.")
                    if status == "cancelled":
                        print("Use option 4 to record the cancellation reason as a note.")
            elif choice == "4":
                showtime_id = common.ask_text("Showtime ID: ").upper()
                common.require_row("showtimes.csv", showtime_id, "Showtime")
                text = common.ask_text("Session note or cancellation reason: ")
                print("Added note " + add_note(showtime_id, text))
            elif choice == "5":
                showtime_id = input("Showtime ID, or Enter for all: ").strip().upper()
                if showtime_id != "":
                    common.require_row("showtimes.csv", showtime_id, "Showtime")
                view_notes(showtime_id)
            elif choice == "6":
                note_id = common.ask_text("Note ID: ").upper()
                if common.confirm("Delete " + note_id + "? Actual session status is unchanged."):
                    delete_note(note_id)
                    print("Incorrect note deleted.")
            elif choice == "7":
                occupancy_report()
            else:
                print("Choose an option from 0 to 7.")
        except (ValueError, OSError) as error:
            print("Cannot complete this action: " + str(error))
