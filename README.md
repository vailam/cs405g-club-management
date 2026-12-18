# After-School Club Management System

A relational database and desktop application for managing school clubs, student memberships, faculty advisors, meetings, and field trips across academic years. Developed as a group project for CS 405G (Databases) at the University of Kentucky, Fall 2026.

## Database design

The MySQL database consists of seven relations:

| Relation | Purpose |
| --- | --- |
| `Club` | Club identities and unique club names |
| `Faculty` | Faculty member records |
| `Student` | Student records |
| `Classroom` | Classroom records and room numbers |
| `ClubYear` | Club offerings and faculty advisors for each academic year |
| `Membership` | Many-to-many relationship between students and club-year records |
| `Activity` | Meetings and field trips associated with a club-year |

The schema was designed through ER modeling and relational schema normalization. Separating `Club` from `ClubYear` preserves historical information when a club changes advisors or membership across academic years. The composite key `(clubID, academicYear)` identifies each club-year; `Membership` adds the student ID to that key, allowing students to join multiple clubs without duplicate memberships within a club-year. Activities reference the corresponding club-year, and each has its own activity ID.

## Implementation

- **MySQL:** Schema definition, sample data, example queries, primary and foreign keys, uniqueness constraints, check constraints, and scheduling triggers.
- **Python / Tkinter:** Desktop interface for entering and viewing club information and scheduling activities.
- **MySQL Connector/Python:** Database connectivity, parameterized queries, transaction commits and rollbacks, and error handling.

The database requires a faculty advisor for each club-year. Meetings require classrooms, while field trips may omit them. The `checkActivityInsert` and `checkActivityUpdate` triggers reject overlapping activities for the same club or classroom on the same date. Two activities overlap when the new start time is before the existing end time and the new end time is after the existing start time. Back-to-back activities are permitted. The constraints also prevent invalid activity types, invalid time intervals, and duplicate memberships.

The application supports creating clubs, assigning advisors, adding student memberships, viewing club and student information, listing advisors by academic year, and scheduling activities.

## Repository contents

- `database.sql` — Database schema, triggers, demonstration data, sample queries, and optional constraint tests.
- `405GpythonGUI_Final.py` — Desktop application (to be added by Ben Stumpf).
- `README.md` — Project documentation and setup instructions.

## Running the project

### 1. Set up the database

Use a MySQL server with enforced CHECK constraints and trigger support, and an account with permission to create tables and triggers. The original deployment used the University of Kentucky CS MySQL server (`mysql.cs.uky.edu`).

**Warning:** Running the SQL script drops and recreates all seven project tables. Use a dedicated project database, not a database containing important data.

In MySQL Workbench, connect to the server, select a dedicated existing schema, open `database.sql`, and execute the entire script. Alternatively, from a terminal in the repository directory:

```sh
mysql -h mysql.cs.uky.edu -u YOUR_MYSQL_USER -p
```

At the MySQL prompt:

```sql
USE YOUR_DATABASE_NAME;
source database.sql
SHOW TABLES;
SHOW TRIGGERS;
```

Replace the placeholders with the appropriate account and database names. If running the client on a remote machine, ensure the SQL file is available on that machine. Leave the optional invalid constraint tests commented out during setup.

### 2. Run the application

Once the Python file is present, use Python 3.10 or newer with Tkinter and a graphical desktop environment:

```powershell
py -m pip install mysql-connector-python
py .\405GpythonGUI_Final.py
```

Enter your MySQL username, database name, and password when prompted. The original application uses the UK server by default. For a local or alternative MySQL server, change the `DB_HOST` setting in the Python file to the appropriate host and make sure the database is accessible.

### 3. Try the sample data

- View Science Club in academic year 2026 to see its advisor, members, and activities.
- View student 1001's activities on 2026-11-24.
- Try scheduling a Science Club meeting on 2026-12-01 from 15:45 to 16:15. The database should reject it because the club already has an activity during that interval.

The sample SQL inserts three clubs, three faculty members, five students, three classrooms, four club-year records, nine memberships, and eight activities.

## Team contributions

- **Owen Overman** — Designed and normalized the relational database schema and implemented the SQL database, including integrity constraints, scheduling triggers, sample data, and queries. Debugged and revised the Python application, integrated the system, conducted testing, and coordinated final project development and presentation preparation.

- **Ben Stumpf** — Developed the Python desktop application using Tkinter, translating the relational database into an interactive graphical interface. Contributed to interface design, menu navigation, user input forms, database interactions, and application functionality for managing clubs, student memberships, faculty advisors, and activity scheduling. Helped test and troubleshoot the application.

- **Aiden Archer** — Contributed to Python application development and the group project.

This is an academic project and is not intended as a production student information system. The scheduling logic checks club and classroom conflicts, not individual student or faculty scheduling conflicts.

The implementation uses Python's Tkinter library and MySQL Connector/Python. ChatGPT (OpenAI) was used to assist with preparation of the README.
