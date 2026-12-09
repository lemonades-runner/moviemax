import common


def check_booking_details(customer_id, showtime_id, seats, ticket_type, exclude_id=""):
    common.require_row("customers.csv", customer_id, "Customer")
    show = common.require_row("showtimes.csv", showtime_id, "Showtime")
    if show[4] != "scheduled" or not common.is_future(show[3]):
        raise ValueError("Bookings require a future scheduled showtime.")
    hall = common.require_row("halls.csv", show[2], "Hall")
    seats = common.decode_seats(common.encode_seats(seats))
    occupied = common.occupied_seats(showtime_id, exclude_id)
    for seat in seats:
        if seat > int(hall[2]):
            raise ValueError("Seat " + str(seat) + " does not exist in this hall.")
        if seat in occupied:
            raise ValueError("Seat " + str(seat) + " is already booked.")
    return len(seats) * common.ticket_price(ticket_type)


def create_booking(customer_id, showtime_id, seats, ticket_type):
    total = check_booking_details(customer_id, showtime_id, seats, ticket_type)
    rows = common.read_table("bookings.csv")
    booking_id = common.new_id(rows, "B")
    rows.append([booking_id, customer_id, showtime_id, common.encode_seats(seats),
                 ticket_type, str(total), "active", common.now_text()])
    common.write_table("bookings.csv", rows)
    return booking_id


def check_editable(booking, customer_id="", cancelling=False):
    if customer_id and booking[1] != customer_id:
        raise ValueError("You can change only your own bookings.")
    if booking[6] != "active":
        raise ValueError("This booking has already been cancelled.")
    show = common.require_row("showtimes.csv", booking[2], "Showtime")
    if show[4] in ["showing", "completed"]:
        raise ValueError("Bookings cannot change after the session has started.")
    if not common.is_future(show[3]):
        if customer_id or not cancelling:
            raise ValueError("This action is allowed only for upcoming bookings.")
        # An officer can clear bookings for a late, unstarted session.
    return show


def update_booking(booking_id, showtime_id, seats, ticket_type, customer_id=""):
    rows = common.read_table("bookings.csv")
    booking = common.find_row(rows, booking_id)
    if booking is None:
        raise ValueError("Booking not found.")
    old_show = check_editable(booking, customer_id)
    if old_show[4] != "scheduled":
        raise ValueError("The original showtime must still be scheduled.")
    total = check_booking_details(booking[1], showtime_id, seats, ticket_type, booking_id)
    if common.paid_payment(booking_id) is not None and total != int(booking[5]):
        raise ValueError("Refund or void the payment before changing the total price.")
    booking[2] = showtime_id
    booking[3] = common.encode_seats(seats)
    booking[4] = ticket_type
    booking[5] = str(total)
    common.write_table("bookings.csv", rows)


def cancel_booking(booking_id, customer_id=""):
    rows = common.read_table("bookings.csv")
    booking = common.find_row(rows, booking_id)
    if booking is None:
        raise ValueError("Booking not found.")
    check_editable(booking, customer_id, cancelling=True)
    booking[6] = "cancelled"
    common.write_table("bookings.csv", rows)
    # Payments are deliberately retained. Finance will display REFUND DUE.


def payment_label(booking):
    if common.paid_payment(booking[0]) is not None:
        if booking[6] == "cancelled":
            return "REFUND DUE"
        return "paid"
    if booking[6] == "active":
        return "unpaid"
    return "no current payment"


def show_bookings(customer_id="", query=""):
    rows = []
    shows = common.read_table("showtimes.csv")
    movies = common.read_table("movies.csv")
    for booking in common.read_table("bookings.csv"):
        if customer_id and booking[1] != customer_id:
            continue
        if query and query.lower() not in " ".join(booking).lower():
            continue
        show = common.find_row(shows, booking[2])
        if show is None:
            raise ValueError("Booking references a missing showtime.")
        movie = common.find_row(movies, show[1])
        if movie is None:
            raise ValueError("Showtime references a missing movie.")
        rows.append([booking[0], booking[1], movie[1], show[3], booking[3],
                     booking[4], common.money(booking[5]), booking[6], payment_label(booking)])
    common.print_rows(["ID", "Customer", "Movie", "Start", "Seats", "Type", "Total", "Status", "Payment"], rows)


def show_seats(showtime_id, exclude_id=""):
    show = common.require_row("showtimes.csv", showtime_id, "Showtime")
    hall = common.require_row("halls.csv", show[2], "Hall")
    occupied = common.occupied_seats(showtime_id, exclude_id)
    free = []
    for number in range(1, int(hall[2]) + 1):
        if number not in occupied:
            free.append(str(number))
    print("Hall: " + hall[1] + "; capacity: " + hall[2])
    print("Show status: " + show[4] + "; start: " + show[3])
    if free:
        print("Free seats: " + ", ".join(free))
    else:
        print("No seats available.")


def ask_booking_details(exclude_id=""):
    common.display_showtimes(only_available=True)
    showtime_id = common.ask_text("Showtime ID: ").upper()
    show_seats(showtime_id, exclude_id)
    text = common.ask_text("Seats, separated by commas (for example 1,2): ")
    seats = common.decode_seats(text.replace(",", ";"))
    print("adult = MYR 20.00; student = MYR 15.00; child = MYR 10.00")
    ticket_type = common.ask_choice("Ticket type: ", common.TICKET_TYPES)
    return showtime_id, seats, ticket_type


def create_interactive(customer_id=""):
    if not customer_id:
        customer_id = common.select_customer()
    showtime_id, seats, ticket_type = ask_booking_details()
    total = check_booking_details(customer_id, showtime_id, seats, ticket_type)
    print("Total: " + common.money(total))
    if common.confirm("Create this booking?"):
        booking_id = create_booking(customer_id, showtime_id, seats, ticket_type)
        print("Booking created: " + booking_id + ". Payment is recorded by Finance.")


def update_interactive(customer_id=""):
    show_bookings(customer_id)
    booking_id = common.ask_text("Booking ID to update: ").upper()
    booking = common.require_row("bookings.csv", booking_id, "Booking")
    check_editable(booking, customer_id)
    showtime_id, seats, ticket_type = ask_booking_details(booking_id)
    total = check_booking_details(booking[1], showtime_id, seats, ticket_type, booking_id)
    print("New total: " + common.money(total))
    if common.confirm("Save these changes?"):
        update_booking(booking_id, showtime_id, seats, ticket_type, customer_id)
        print("Booking updated.")


def cancel_interactive(customer_id=""):
    show_bookings(customer_id)
    booking_id = common.ask_text("Booking ID to cancel: ").upper()
    booking = common.require_row("bookings.csv", booking_id, "Booking")
    check_editable(booking, customer_id, cancelling=True)
    if common.confirm("Cancel this booking and release its seats?"):
        cancel_booking(booking_id, customer_id)
        print("Booking cancelled; seats released.")
        if common.paid_payment(booking_id) is not None:
            print("REFUND DUE: Finance must record the refund. Payment history was preserved.")


def booking_report(day=""):
    if day:
        common.parse_datetime(day + " 00:00")
    lines = ["MOVIEMAX BOOKING REPORT", "Generated: " + common.now_text(),
             "Showtime date: " + (day or "all dates"),
             "Booking value is not paid revenue.", ""]
    bookings = common.read_table("bookings.csv")
    movies = common.read_table("movies.csv")
    active_count = 0
    active_seats = 0
    value = 0
    for show in common.read_table("showtimes.csv"):
        if day and show[3][:10] != day:
            continue
        movie = common.find_row(movies, show[1])
        if movie is None:
            raise ValueError("Movie not found for showtime.")
        lines.append(show[0] + " | " + movie[1] + " | " + show[3])
        found = False
        for booking in bookings:
            if booking[2] == show[0]:
                found = True
                lines.append("  " + booking[0] + " | " + booking[1] + " | seats " + booking[3]
                             + " | " + common.money(booking[5]) + " | " + booking[6]
                             + " | " + payment_label(booking))
                if booking[6] == "active":
                    active_count += 1
                    active_seats += len(common.decode_seats(booking[3]))
                    value += int(booking[5])
        if not found:
            lines.append("  No bookings.")
    lines.append("Active bookings: " + str(active_count))
    lines.append("Active booked seats: " + str(active_seats))
    lines.append("Active booking value: " + common.money(value))
    return common.save_report("bookings_" + (day or "all") + ".txt", lines)


def menu():
    while True:
        print("\nTICKETING OFFICER - Member 2")
        print("1. View showtimes and free seats")
        print("2. Create booking")
        print("3. View or search bookings")
        print("4. Update booking")
        print("5. Cancel booking")
        print("6. Daily booking report by showtime")
        print("0. Back")
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                common.display_showtimes(only_available=True)
                showtime_id = input("Showtime ID for seats, or Enter to return: ").strip().upper()
                if showtime_id:
                    show_seats(showtime_id)
            elif choice == "2":
                create_interactive()
            elif choice == "3":
                query = input("Search ID, customer, showtime or status; Enter for all: ").strip()
                show_bookings(query=query)
            elif choice == "4":
                update_interactive()
            elif choice == "5":
                cancel_interactive()
            elif choice == "6":
                day = input("Showtime date YYYY-MM-DD, or Enter for all: ").strip()
                booking_report(day)
            elif choice == "0":
                return
            else:
                print("Choose one of the listed options.")
        except (ValueError, OSError) as error:
            print("Could not complete the action: " + str(error))
