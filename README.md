# MovieMax Cinema

A Python console application for managing a cinema. It uses CSV files for
storage and the Python standard library, with no external dependencies.

## Run

From the project directory, run:

```bash
python3 main.py
```

Choose a role from the main menu:

- **Cinema Administrator:** manage movies, halls and showtimes.
- **Ticketing Officer:** manage bookings and seat availability.
- **Finance Officer:** record payments, process refunds and generate financial reports.
- **Cinema Staff:** update session statuses, maintain notes and report occupancy.
- **Customer:** browse movies, manage bookings and view booking history.

Choose `0` to exit.

## Data and reports

- `data/` contains the included demonstration dataset and stores application data.
- `reports/` contains sample text reports and receives newly generated reports.

To refresh the demonstration data with showtimes relative to today, close the
application and run:

```bash
python3 demo_data.py
```

Enter `RESET` when prompted. This replaces the CSV dataset after saving a copy
under `backups/`.
