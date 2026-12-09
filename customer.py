import common
import ticketing


def show_movies():
    common.show_table("movies.csv")
    print("\nUpcoming scheduled showtimes")
    common.display_showtimes(only_available=True)


def history_report(customer_id):
    customer = common.require_row("customers.csv", customer_id, "Customer")
    lines = ["MOVIEMAX CUSTOMER HISTORY", "Generated: " + common.now_text(),
             "Customer: " + customer_id + " - " + customer[1], ""]
    count = 0
    for booking in common.read_table("bookings.csv"):
        if booking[1] != customer_id:
            continue
        show = common.require_row("showtimes.csv", booking[2], "Showtime")
        movie = common.require_row("movies.csv", show[1], "Movie")
        lines.append(booking[0] + " | " + movie[1] + " | " + show[3])
        lines.append("  Seats: " + booking[3] + "; type: " + booking[4]
                     + "; total: " + common.money(booking[5]))
        lines.append("  Status: " + booking[6] + "; payment: " + ticketing.payment_label(booking))
        count += 1
    if count == 0:
        lines.append("No booking history.")
    return common.save_report("customer_" + customer_id + "_history.txt", lines)


def menu():
    print("\nCUSTOMER - Member 5")
    print("Demo identity selection; this application does not use passwords.")
    customer_id = common.select_customer()
    customer = common.require_row("customers.csv", customer_id, "Customer")
    while True:
        print("\nCUSTOMER: " + customer[1] + " (" + customer_id + ")")
        print("1. View movies and upcoming showtimes")
        print("2. Make a booking")
        print("3. View my bookings")
        print("4. Update my upcoming booking")
        print("5. Cancel my upcoming booking")
        print("6. Save my booking history report")
        print("0. Back")
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                show_movies()
            elif choice == "2":
                ticketing.create_interactive(customer_id)
            elif choice == "3":
                ticketing.show_bookings(customer_id)
            elif choice == "4":
                ticketing.update_interactive(customer_id)
            elif choice == "5":
                ticketing.cancel_interactive(customer_id)
            elif choice == "6":
                history_report(customer_id)
            elif choice == "0":
                return
            else:
                print("Choose one of the listed options.")
        except (ValueError, OSError) as error:
            print("Could not complete the action: " + str(error))
