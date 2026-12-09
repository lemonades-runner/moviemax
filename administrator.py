from datetime import timedelta

import common


def validate_text(value, label):
    value = value.strip()
    if value == "" or "\n" in value or "\r" in value:
        raise ValueError(label + " must be nonempty and on one line.")
    return value


def add_movie(title, duration, genre):
    title = validate_text(title, "Title")
    genre = validate_text(genre, "Genre")
    duration = common.positive_integer(duration, "Duration")
    movies = common.read_table("movies.csv")
    movie_id = common.new_id(movies, "M")
    movies.append([movie_id, title, str(duration), genre])
    common.write_table("movies.csv", movies)
    return movie_id


def update_movie(movie_id, title, duration, genre):
    title = validate_text(title, "Title")
    genre = validate_text(genre, "Genre")
    duration = common.positive_integer(duration, "Duration")
    movies = common.read_table("movies.csv")
    movie = common.find_row(movies, movie_id)
    if movie is None:
        raise ValueError("Movie not found.")

    if int(movie[2]) != duration:
        for show in common.read_table("showtimes.csv"):
            if show[1] == movie_id:
                raise ValueError("Duration cannot change while showtimes use this movie.")
    movie[1] = title
    movie[2] = str(duration)
    movie[3] = genre
    common.write_table("movies.csv", movies)


def delete_movie(movie_id):
    movies = common.read_table("movies.csv")
    movie = common.find_row(movies, movie_id)
    if movie is None:
        raise ValueError("Movie not found.")
    for show in common.read_table("showtimes.csv"):
        if show[1] == movie_id:
            raise ValueError("Movie is used by a showtime. Remove eligible showtimes first.")
    movies.remove(movie)
    common.write_table("movies.csv", movies)


def add_hall(name, capacity):
    name = validate_text(name, "Hall name")
    capacity = common.positive_integer(capacity, "Capacity")
    halls = common.read_table("halls.csv")
    hall_id = common.new_id(halls, "H")
    halls.append([hall_id, name, str(capacity)])
    common.write_table("halls.csv", halls)
    return hall_id


def update_hall(hall_id, name, capacity):
    name = validate_text(name, "Hall name")
    capacity = common.positive_integer(capacity, "Capacity")
    halls = common.read_table("halls.csv")
    hall = common.find_row(halls, hall_id)
    if hall is None:
        raise ValueError("Hall not found.")
    if int(hall[2]) != capacity:
        for show in common.read_table("showtimes.csv"):
            if show[2] == hall_id:
                raise ValueError("Capacity cannot change while showtimes use this hall.")
    hall[1] = name
    hall[2] = str(capacity)
    common.write_table("halls.csv", halls)


def delete_hall(hall_id):
    halls = common.read_table("halls.csv")
    hall = common.find_row(halls, hall_id)
    if hall is None:
        raise ValueError("Hall not found.")
    for show in common.read_table("showtimes.csv"):
        if show[2] == hall_id:
            raise ValueError("Hall is used by a showtime and cannot be deleted.")
    halls.remove(hall)
    common.write_table("halls.csv", halls)


def validate_showtime(movie_id, hall_id, start_time, exclude_id=""):
    movie = common.require_row("movies.csv", movie_id, "Movie")
    common.require_row("halls.csv", hall_id, "Hall")
    start = common.parse_datetime(start_time)
    if not common.is_future(start_time):
        raise ValueError("Showtime must start in the future.")

    try:
        end = start + timedelta(minutes=int(movie[2]))
    except OverflowError:
        raise ValueError("Movie end time is outside the supported date range.")
    movies = common.read_table("movies.csv")
    for other in common.read_table("showtimes.csv"):
        if other[0] == exclude_id or other[2] != hall_id or other[4] == "cancelled":
            continue
        other_movie = common.find_row(movies, other[1])
        if other_movie is None:
            raise ValueError("An existing showtime refers to a missing movie.")
        other_start = common.parse_datetime(other[3])
        try:
            other_end = other_start + timedelta(minutes=int(other_movie[2]))
        except OverflowError:
            raise ValueError("An existing movie end time is outside the supported date range.")
        if start < other_end and end > other_start:
            raise ValueError("Hall time overlaps with showtime " + other[0] + ".")


def add_showtime(movie_id, hall_id, start_time):
    validate_showtime(movie_id, hall_id, start_time)
    shows = common.read_table("showtimes.csv")
    showtime_id = common.new_id(shows, "S")
    shows.append([showtime_id, movie_id, hall_id, start_time, "scheduled"])
    common.write_table("showtimes.csv", shows)
    return showtime_id


def ensure_no_show_history(showtime_id):
    """Keep all referenced records, even cancelled or refunded bookings."""
    for booking in common.read_table("bookings.csv"):
        if booking[2] == showtime_id:
            raise ValueError("This showtime has booking history and must be kept.")
    for note in common.read_table("session_notes.csv"):
        if note[1] == showtime_id:
            raise ValueError("This showtime has session notes and must be kept.")


def update_showtime(showtime_id, movie_id, hall_id, start_time):
    shows = common.read_table("showtimes.csv")
    show = common.find_row(shows, showtime_id)
    if show is None:
        raise ValueError("Showtime not found.")
    if show[4] != "scheduled":
        raise ValueError("Only a scheduled showtime can be rescheduled.")
    ensure_no_show_history(showtime_id)
    validate_showtime(movie_id, hall_id, start_time, showtime_id)
    show[1] = movie_id
    show[2] = hall_id
    show[3] = start_time
    common.write_table("showtimes.csv", shows)


def delete_showtime(showtime_id):
    shows = common.read_table("showtimes.csv")
    show = common.find_row(shows, showtime_id)
    if show is None:
        raise ValueError("Showtime not found.")
    if show[4] == "showing":
        raise ValueError("A showtime currently showing cannot be deleted.")
    ensure_no_show_history(showtime_id)
    shows.remove(show)
    common.write_table("showtimes.csv", shows)


def search_movies(query):
    matches = []
    query = query.strip().lower()
    for movie in common.read_table("movies.csv"):
        if query in movie[0].lower() or query in movie[1].lower():
            matches.append(movie)
    return matches


def search_halls(query):
    matches = []
    query = query.strip().lower()
    for hall in common.read_table("halls.csv"):
        if query in hall[0].lower() or query in hall[1].lower():
            matches.append(hall)
    return matches


def search_showtimes(query):
    matches = []
    query = query.strip().lower()
    movies = common.read_table("movies.csv")
    halls = common.read_table("halls.csv")
    for show in common.read_table("showtimes.csv"):
        movie = common.find_row(movies, show[1])
        hall = common.find_row(halls, show[2])
        if movie is None or hall is None:
            raise ValueError("Showtime refers to a missing movie or hall.")
        row = [show[0], movie[1], hall[1], show[3], show[4]]
        if query in " ".join(row).lower():
            matches.append(row)
    return matches


def overview_report():
    movies = common.read_table("movies.csv")
    halls = common.read_table("halls.csv")
    shows = common.read_table("showtimes.csv")
    bookings = common.read_table("bookings.csv")
    active_bookings = 0
    cancelled_bookings = 0
    for booking in bookings:
        if booking[6] == "active":
            active_bookings += 1
        else:
            cancelled_bookings += 1

    lines = ["MOVIEMAX CINEMA OVERVIEW", "Generated: " + common.now_text()]
    lines.append("Movies: " + str(len(movies)))
    lines.append("Halls: " + str(len(halls)))
    lines.append("Showtimes: " + str(len(shows)))
    lines.append("Active bookings: " + str(active_bookings))
    lines.append("Cancelled bookings: " + str(cancelled_bookings))
    for status in ["scheduled", "showing", "completed", "cancelled"]:
        count = 0
        for show in shows:
            if show[4] == status:
                count += 1
        lines.append(status.capitalize() + " showtimes: " + str(count))
    lines.append("")
    lines.append("Seat occupancy counts seats in active bookings, whether paid or unpaid.")
    for show in shows:
        movie = common.find_row(movies, show[1])
        hall = common.find_row(halls, show[2])
        if movie is None or hall is None:
            raise ValueError("Showtime refers to a missing movie or hall.")
        occupied = len(common.occupied_seats(show[0]))
        capacity = int(hall[2])
        percentage = occupied * 100 / capacity
        lines.append(show[0] + " | " + movie[1] + " | " + hall[1] + " | " + show[3])
        lines.append("  " + show[4] + ": " + str(occupied) + "/" + str(capacity)
                     + " seats (" + format(percentage, ".1f") + "%)")
    return common.save_report("cinema_overview.txt", lines)


def movie_menu():
    while True:
        print("\nMOVIES: 1 View  2 Search  3 Add  4 Update  5 Delete  0 Back")
        choice = input("Choose: ").strip()
        try:
            if choice == "0":
                return
            elif choice == "1":
                common.show_table("movies.csv")
            elif choice == "2":
                rows = search_movies(common.ask_text("Movie ID or title: "))
                common.print_rows(["ID", "Title", "Minutes", "Genre"], rows)
            elif choice == "3":
                title = common.ask_text("Title: ")
                duration = common.ask_int("Duration in minutes: ")
                genre = common.ask_text("Genre: ")
                print("Added movie " + add_movie(title, duration, genre))
            elif choice == "4":
                movie_id = common.ask_text("Movie ID: ").upper()
                movie = common.require_row("movies.csv", movie_id, "Movie")
                print("Current: " + " | ".join(movie))
                title = common.ask_text("New title: ")
                duration = common.ask_int("New duration in minutes: ")
                genre = common.ask_text("New genre: ")
                update_movie(movie_id, title, duration, genre)
                print("Movie updated.")
            elif choice == "5":
                movie_id = common.ask_text("Movie ID: ").upper()
                if common.confirm("Delete " + movie_id + "?"):
                    delete_movie(movie_id)
                    print("Movie deleted.")
            else:
                print("Choose an option from 0 to 5.")
        except (ValueError, OSError) as error:
            print("Cannot complete this action: " + str(error))


def hall_menu():
    while True:
        print("\nHALLS: 1 View  2 Search  3 Add  4 Update  5 Delete  0 Back")
        choice = input("Choose: ").strip()
        try:
            if choice == "0":
                return
            elif choice == "1":
                common.show_table("halls.csv")
            elif choice == "2":
                rows = search_halls(common.ask_text("Hall ID or name: "))
                common.print_rows(["ID", "Name", "Capacity"], rows)
            elif choice == "3":
                name = common.ask_text("Hall name: ")
                capacity = common.ask_int("Number of seats: ")
                print("Added hall " + add_hall(name, capacity))
            elif choice == "4":
                hall_id = common.ask_text("Hall ID: ").upper()
                hall = common.require_row("halls.csv", hall_id, "Hall")
                print("Current: " + " | ".join(hall))
                name = common.ask_text("New hall name: ")
                capacity = common.ask_int("New number of seats: ")
                update_hall(hall_id, name, capacity)
                print("Hall updated.")
            elif choice == "5":
                hall_id = common.ask_text("Hall ID: ").upper()
                if common.confirm("Delete " + hall_id + "?"):
                    delete_hall(hall_id)
                    print("Hall deleted.")
            else:
                print("Choose an option from 0 to 5.")
        except (ValueError, OSError) as error:
            print("Cannot complete this action: " + str(error))


def showtime_menu():
    while True:
        print("\nSHOWTIMES: 1 View  2 Search  3 Add  4 Update  5 Delete  0 Back")
        choice = input("Choose: ").strip()
        try:
            if choice == "0":
                return
            elif choice == "1":
                common.display_showtimes()
            elif choice == "2":
                rows = search_showtimes(common.ask_text("ID, movie, hall, date or status: "))
                common.print_rows(["ID", "Movie", "Hall", "Start", "Status"], rows)
            elif choice == "3" or choice == "4":
                showtime_id = ""
                if choice == "4":
                    showtime_id = common.ask_text("Showtime ID: ").upper()
                    show = common.require_row("showtimes.csv", showtime_id, "Showtime")
                    print("Current: " + " | ".join(show))
                common.show_table("movies.csv")
                movie_id = common.ask_text("Movie ID: ").upper()
                common.show_table("halls.csv")
                hall_id = common.ask_text("Hall ID: ").upper()
                start = common.ask_datetime("Start (YYYY-MM-DD HH:MM): ")
                if choice == "3":
                    print("Added showtime " + add_showtime(movie_id, hall_id, start))
                else:
                    update_showtime(showtime_id, movie_id, hall_id, start)
                    print("Showtime updated.")
            elif choice == "5":
                showtime_id = common.ask_text("Showtime ID: ").upper()
                if common.confirm("Delete " + showtime_id + "?"):
                    delete_showtime(showtime_id)
                    print("Showtime deleted.")
            else:
                print("Choose an option from 0 to 5.")
        except (ValueError, OSError) as error:
            print("Cannot complete this action: " + str(error))


def menu():
    while True:
        print("\nCINEMA ADMINISTRATOR - Member 1")
        print("1 Movies\n2 Halls\n3 Showtimes\n4 View bookings\n5 View payments")
        print("6 Overall cinema report\n0 Back to role menu")
        choice = input("Choose: ").strip()
        try:
            if choice == "0":
                return
            elif choice == "1":
                movie_menu()
            elif choice == "2":
                hall_menu()
            elif choice == "3":
                showtime_menu()
            elif choice == "4":
                common.show_table("bookings.csv")
            elif choice == "5":
                common.show_table("payments.csv")
            elif choice == "6":
                overview_report()
            else:
                print("Choose an option from 0 to 6.")
        except (ValueError, OSError) as error:
            print("Cannot complete this action: " + str(error))
