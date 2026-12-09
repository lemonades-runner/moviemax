import common
import administrator
import ticketing
import finance
import staff
import customer


def main():
    try:
        common.ensure_files()
        common.check_integrity()
    except (ValueError, OSError, UnicodeError) as error:
        print("Cannot start safely: " + str(error))
        print("Restore valid CSV files. Do not delete your data to hide the error.")
        return
    print("MOVIEMAX CINEMA")
    while True:
        print("\nMAIN MENU")
        print("1. Cinema Administrator - Shiraz")
        print("2. Ticketing Officer - Rakan")
        print("3. Finance Officer - Djalil")
        print("4. Cinema Staff - Aleksei O")
        print("5. Customer - Aleksei P")
        print("0. Exit")
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                administrator.menu()
            elif choice == "2":
                ticketing.menu()
            elif choice == "3":
                finance.menu()
            elif choice == "4":
                staff.menu()
            elif choice == "5":
                customer.menu()
            elif choice == "0":
                print("Goodbye.")
                return
            else:
                print("Choose one of the listed roles.")
        except (ValueError, OSError, UnicodeError) as error:
            print("Could not open this role: " + str(error))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram closed. Completed CSV writes have been saved.")
