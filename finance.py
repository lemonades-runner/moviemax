import common


def find_paid_payment(payments, booking_id, exclude_payment_id=""):
    for payment in payments:
        if payment[1] == booking_id and payment[3] == "paid":
            if payment[0] != exclude_payment_id:
                return payment
    return None


def check_payable_booking(booking_id):
    booking = common.require_row("bookings.csv", booking_id, "Booking")
    if booking[6] != "active":
        raise ValueError("A cancelled booking cannot receive a payment.")

    showtime = common.require_row("showtimes.csv", booking[2], "Showtime")
    if showtime[4] == "cancelled":
        raise ValueError("A cancelled showtime cannot receive a payment.")

    if int(booking[5]) <= 0:
        raise ValueError("The booking total must be greater than zero.")
    return booking


def record_payment(booking_id):
    booking_id = booking_id.strip().upper()
    booking = check_payable_booking(booking_id)
    payments = common.read_table("payments.csv")

    if find_paid_payment(payments, booking_id) is not None:
        raise ValueError("This booking already has a current paid payment.")

    payment_id = common.new_id(payments, "P")
    recorded_at = common.now_text()
    payments.append([
        payment_id,
        booking_id,
        booking[5],
        "paid",
        recorded_at,
        recorded_at,
    ])
    common.write_table("payments.csv", payments)
    return payment_id


def change_payment_status(payment_id, status):
    payment_id = payment_id.strip().upper()
    status = status.strip().lower()
    if status not in ["paid", "void", "refunded"]:
        raise ValueError("Payment status must be paid, void, or refunded.")

    payments = common.read_table("payments.csv")
    payment = common.find_row(payments, payment_id)
    if payment is None:
        raise ValueError("Payment not found: " + payment_id)
    if payment[3] == status:
        raise ValueError("This payment already has that status.")

    changed_at = common.now_text()
    if status == "paid":
        booking = check_payable_booking(payment[1])
        if find_paid_payment(payments, payment[1], payment_id) is not None:
            raise ValueError("Another current paid payment exists for this booking.")

        payment[2] = booking[5]
        payment[4] = changed_at
    else:
        if payment[3] != "paid":
            raise ValueError("Only a currently paid record can be voided or refunded.")

    payment[3] = status
    payment[5] = changed_at
    common.write_table("payments.csv", payments)


def validate_report_day(day):
    day = day.strip()
    if day != "":
        parsed = common.parse_datetime(day + " 00:00")
        if parsed.strftime("%Y-%m-%d") != day:
            raise ValueError("Enter a date in YYYY-MM-DD format.")
    return day


def build_financial_report(day=""):
    day = validate_report_day(day)
    payments = common.read_table("payments.csv")
    bookings = common.read_table("bookings.csv")
    showtimes = common.read_table("showtimes.csv")
    movies = common.read_table("movies.csv")

    paid_total = 0
    paid_count = 0
    refunded_total = 0
    refunded_count = 0
    void_total = 0
    void_count = 0
    movie_sales = []

    for payment in payments:
        if day != "" and payment[4][:10] != day:
            continue

        amount = int(payment[2])
        if payment[3] == "refunded":
            refunded_total = refunded_total + amount
            refunded_count = refunded_count + 1
        elif payment[3] == "void":
            void_total = void_total + amount
            void_count = void_count + 1
        else:
            paid_total = paid_total + amount
            paid_count = paid_count + 1
            booking = common.find_row(bookings, payment[1])
            if booking is None:
                raise ValueError("Payment refers to a missing booking: " + payment[0])
            showtime = common.find_row(showtimes, booking[2])
            if showtime is None:
                raise ValueError("Booking refers to a missing showtime: " + booking[0])
            movie = common.find_row(movies, showtime[1])
            if movie is None:
                raise ValueError("Showtime refers to a missing movie: " + showtime[0])

            summary = None
            for row in movie_sales:
                if row[0] == movie[0]:
                    summary = row
                    break
            if summary is None:
                summary = [movie[0], movie[1], 0, 0, 0]
                movie_sales.append(summary)

            summary[2] = summary[2] + len(common.decode_seats(booking[3]))
            summary[3] = summary[3] + amount
            if booking[6] == "cancelled":
                summary[4] = summary[4] + amount

    lines = [
        "MOVIEMAX FINANCIAL SUMMARY",
        "Generated: " + common.now_text(),
    ]
    if day == "":
        lines.append("Payment date scope: all dates")
    else:
        lines.append("Payment date scope: " + day)

    lines.append("")
    lines.append("CURRENT PAYMENT STATUS TOTALS")
    lines.append("Paid records: " + str(paid_count))
    lines.append("Retained paid amount: " + common.money(paid_total))
    lines.append("Refunded records: " + str(refunded_count))
    lines.append("Amount on refunded records: " + common.money(refunded_total))
    lines.append("Void records: " + str(void_count))
    lines.append("Amount on void records: " + common.money(void_total))
    lines.append("")
    lines.append("MOVIE SALES FOR THE SELECTED PAYMENT DATE SCOPE")
    lines.append("Movie | Current paid tickets | Retained amount | Refund due")
    if len(movie_sales) == 0:
        lines.append("No current paid ticket sales in this date scope.")
    for row in movie_sales:
        lines.append(
            row[0] + " " + row[1] + " | " + str(row[2])
            + " | " + common.money(row[3]) + " | " + common.money(row[4])
        )

    lines.append("")
    lines.append("ALL-DATE UNPAID ACTIVE BOOKINGS")
    unpaid_total = 0
    unpaid_count = 0
    for booking in bookings:
        if booking[6] == "active":
            if find_paid_payment(payments, booking[0]) is None:
                unpaid_count = unpaid_count + 1
                unpaid_total = unpaid_total + int(booking[5])
                lines.append(booking[0] + " | " + common.money(int(booking[5])))
    if unpaid_count == 0:
        lines.append("None.")
    lines.append("Total unpaid active bookings: " + str(unpaid_count))
    lines.append("Total unpaid booking amount: " + common.money(unpaid_total))

    lines.append("")
    lines.append("ALL-DATE REFUNDS DUE ON CANCELLED BOOKINGS")
    refund_due_total = 0
    for booking in bookings:
        if booking[6] == "cancelled":
            payment = find_paid_payment(payments, booking[0])
            if payment is not None:
                amount = int(payment[2])
                refund_due_total = refund_due_total + amount
                lines.append(
                    payment[0] + " | " + booking[0] + " | REFUND DUE | "
                    + common.money(amount)
                )
    if refund_due_total == 0:
        lines.append("None.")
    lines.append("Total refund due: " + common.money(refund_due_total))
    lines.append("")
    lines.append("REPORT BASIS")
    lines.append("Revenue means amounts on records whose current status is paid.")
    lines.append("Paid tickets include cancelled bookings still awaiting a refund.")
    lines.append("The date filter uses paid_at, not the movie showtime date.")
    lines.append("Voided/refunded amounts are excluded from retained paid revenue.")
    lines.append("Unpaid bookings and refunds due are current balances across all dates.")
    lines.append("This is a current-status summary, not a dated cash-flow ledger.")
    return lines


def financial_report(day=""):
    day = validate_report_day(day)
    lines = build_financial_report(day)
    if day == "":
        filename = "financial_all_dates.txt"
    else:
        filename = "financial_" + day + ".txt"
    return common.save_report(filename, lines)


def menu():
    while True:
        print("\nFINANCE OFFICER - MEMBER 3")
        print("1. Record a full ticket payment")
        print("2. View all payment records")
        print("3. Update a payment status")
        print("4. Void an incorrect payment record")
        print("5. Daily ticket sales and financial report")
        print("6. Overall financial summary")
        print("0. Return to main menu")
        choice = common.ask_choice("Choose: ", ["0", "1", "2", "3", "4", "5", "6"])

        try:
            if choice == "0":
                return
            elif choice == "1":
                common.show_table("bookings.csv")
                booking_id = common.ask_text("Booking ID: ").upper()
                payment_id = record_payment(booking_id)
                print("Payment recorded: " + payment_id)
            elif choice == "2":
                common.show_table("payments.csv")
            elif choice == "3":
                common.show_table("payments.csv")
                payment_id = common.ask_text("Payment ID: ").upper()
                status = common.ask_choice("New status (paid/void/refunded): ", ["paid", "void", "refunded"])
                if common.confirm("Confirm this payment status change?"):
                    change_payment_status(payment_id, status)
                    print("Payment status updated.")
            elif choice == "4":
                common.show_table("payments.csv")
                payment_id = common.ask_text("Payment ID to void: ").upper()
                if common.confirm("Void this payment and keep its history?"):
                    change_payment_status(payment_id, "void")
                    print("Payment voided. The record has been retained.")
            elif choice == "5":
                day = common.ask_text("Payment date (YYYY-MM-DD): ")
                financial_report(day)
            elif choice == "6":
                financial_report()
        except (ValueError, OSError) as error:
            print("Unable to complete this action: " + str(error))
