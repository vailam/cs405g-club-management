#---------------------------------------------------------------------------
#Class: 405G-001
#Assignment: 405G Database Final Project
#Group Members: Ben Stumpf, Owen Overman, Aiden Archer
#---------------------------------------------------------------------------
# Final integration changes are marked FIX or ADDED below.
import tkinter as tk
import tkinter.messagebox as messagebox
from tkinter import simpledialog, scrolledtext
from datetime import datetime
from functools import wraps

import mysql.connector

# FIX: Ask for credentials when the program starts instead of storing passwords
# in the source code. The course database is normally the user's LinkBlue ID.
DB_HOST = "mysql.cs.uky.edu"
dbConnection = None
dbCursor = None
window = None


def connect_to_database():
    global dbConnection, dbCursor
    user = simpledialog.askstring("Database login", "LinkBlue / MySQL username:", parent=window)
    if not user or not user.strip():
        return False
    user = user.strip()
    database = simpledialog.askstring("Database login", "Database name:",
                                      initialvalue=user, parent=window)
    if not database or not database.strip():
        return False
    password = simpledialog.askstring("Database login", "MySQL password:",
                                       show="*", parent=window)
    if password is None:
        return False
    try:
        dbConnection = mysql.connector.connect(
            host=DB_HOST, user=user, password=password,
            database=database.strip(), connection_timeout=10
        )
        dbCursor = dbConnection.cursor(buffered=True)
        return True
    except mysql.connector.Error as e:
        messagebox.showerror("Database connection failed", str(e), parent=window)
        close_database()
        return False


def close_database():
    # FIX: Release both resources when the app exits, even after a failed login.
    global dbConnection, dbCursor
    if dbCursor is not None:
        try:
            dbCursor.close()
        except mysql.connector.Error:
            pass
        dbCursor = None
    if dbConnection is not None:
        try:
            dbConnection.close()
        except mysql.connector.Error:
            pass
        dbConnection = None


# FIX: Consistent validation and transaction/error handling for all operations.
def database_action(title, results=False):
    def decorate(function):
        @wraps(function)
        def wrapper(*args):
            try:
                result = function(*args)
                dbConnection.commit()
            except (ValueError, mysql.connector.Error) as e:
                try:
                    dbConnection.rollback()
                except mysql.connector.Error:
                    pass
                if isinstance(e, ValueError):
                    error_title = "Invalid input"
                elif getattr(e, "sqlstate", None) == "45000" or getattr(e, "errno", None) == 1644:
                    error_title = "Scheduling conflict"
                else:
                    error_title = "Database error"
                messagebox.showerror(error_title, str(e), parent=window)
                return
            if results:
                show_results(title, result)
            else:
                messagebox.showinfo(title, result, parent=window)
        return wrapper
    return decorate


def required(value, label, max_length=None):
    value = value.strip()
    if not value:
        raise ValueError(f"Please enter {label}.")
    if max_length is not None and len(value) > max_length:
        raise ValueError(f"{label} must be at most {max_length} characters.")
    return value


def positive_int(value, label, maximum=2147483647):
    try:
        number = int(value.strip())
    except ValueError:
        raise ValueError(f"{label} must be a positive whole number.") from None
    if not 1 <= number <= maximum:
        raise ValueError(f"{label} must be between 1 and {maximum}.")
    return number


def valid_date(value):
    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m-%d").date()
        if parsed.isoformat() != value.strip() or parsed.year < 1000:
            raise ValueError
        return parsed.isoformat()
    except ValueError:
        raise ValueError("Enter a valid date in YYYY-MM-DD format.") from None


def valid_time(value):
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            parsed = datetime.strptime(value.strip(), fmt)
            return parsed.strftime("%H:%M:%S")
        except ValueError:
            pass
    raise ValueError("Enter a valid time in HH:MM or HH:MM:SS format.")


def get_club_id(club_name):
    # FIX: A missing club must not cause fetchone()[0] to crash.
    club_name = required(club_name, "Club Name", 100)
    dbCursor.execute("SELECT clubID FROM Club WHERE clubName = %s", (club_name,))
    row = dbCursor.fetchone()
    if row is None:
        raise ValueError(f"Club '{club_name}' does not exist.")
    return row[0]


def check_club_year(club_id, year):
    dbCursor.execute("SELECT facultyID FROM ClubYear WHERE clubID = %s AND academicYear = %s",
                     (club_id, year))
    if dbCursor.fetchone() is None:
        raise ValueError("This club has no advisor assigned for that school year. Assign one first.")


# FIX: Display query results as readable, scrollable text, not raw Python tuples.
def show_results(title, text):
    result_window = tk.Toplevel(window)
    result_window.title(title)
    result_window.geometry("720x440")
    result_window.transient(window)
    output = scrolledtext.ScrolledText(result_window, wrap="word", padx=12, pady=12)
    output.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
    output.insert("1.0", text)
    output.configure(state="disabled")
    tk.Button(result_window, text="Close", command=result_window.destroy).pack(pady=(0, 12))


# Function to show a specific frame
def show_frame(frame: tk.Frame, title: str | None = None) -> None:
    frame.tkraise()
    if title:
        window.title(title)


# Function to insert a Student into a Club
@database_action("Success")
def insert_data(student_id, club_name, school_year):
    student_id = positive_int(student_id, "Student ID")
    year = positive_int(school_year, "School Year", 9999)
    club_id = get_club_id(club_name)
    check_club_year(club_id, year)
    dbCursor.execute("SELECT studentID FROM Student WHERE studentID = %s", (student_id,))
    if dbCursor.fetchone() is None:
        raise ValueError(f"Student ID {student_id} does not exist.")
    sql = "INSERT INTO Membership (studentID, clubID, academicYear) VALUES (%s, %s, %s)"
    dbCursor.execute(sql, (student_id, club_id, year))
    return f"Student {student_id} joined {club_name.strip()} for {year}."


# Function to assign a Faculty member to a Club
@database_action("Success")
def assign_faculty(faculty_id, club_name, school_year):
    faculty_id = positive_int(faculty_id, "Faculty ID")
    year = positive_int(school_year, "School Year", 9999)
    club_id = get_club_id(club_name)
    dbCursor.execute("SELECT facultyID FROM Faculty WHERE facultyID = %s", (faculty_id,))
    if dbCursor.fetchone() is None:
        raise ValueError(f"Faculty ID {faculty_id} does not exist.")
    # Preserve Aiden's insert-or-update behavior for the selected club-year.
    sql = ("INSERT INTO ClubYear (clubID, academicYear, facultyID) VALUES (%s, %s, %s) "
           "ON DUPLICATE KEY UPDATE facultyID = VALUES(facultyID)")
    dbCursor.execute(sql, (club_id, year, faculty_id))
    return f"Faculty advisor assigned to {club_name.strip()} for {year}."


# Function to create a new Club
@database_action("Success")
def create_club(club_name):
    club_name = required(club_name, "Club Name", 100)
    dbCursor.execute("INSERT INTO Club (clubName) VALUES (%s)", (club_name,))
    return f"Created {club_name}. Assign an advisor for a school year before adding members or activities."


# Function to view Club Information
@database_action("Club Information", results=True)
def view_club_info(club_name, school_year):
    year = positive_int(school_year, "School Year", 9999)
    club_id = get_club_id(club_name)
    check_club_year(club_id, year)

    # FIX: Include the advisor, student IDs and complete scheduled activity details.
    sql = ("SELECT Faculty.name FROM ClubYear "
           "INNER JOIN Faculty ON ClubYear.facultyID = Faculty.facultyID "
           "WHERE ClubYear.clubID = %s AND ClubYear.academicYear = %s")
    dbCursor.execute(sql, (club_id, year))
    advisor = dbCursor.fetchone()[0]
    sql = ("SELECT Student.studentID, Student.name FROM Membership "
           "INNER JOIN Student ON Membership.studentID = Student.studentID "
           "WHERE Membership.clubID = %s AND Membership.academicYear = %s "
           "ORDER BY Student.name, Student.studentID")
    dbCursor.execute(sql, (club_id, year))
    students = dbCursor.fetchall()
    sql = ("SELECT Activity.activityType, Activity.date, Activity.startTime, Activity.endTime, "
           "Activity.description, Classroom.roomNumber FROM Activity "
           "LEFT JOIN Classroom ON Activity.classroomID = Classroom.classroomID "
           "WHERE Activity.clubID = %s AND Activity.academicYear = %s "
           "ORDER BY Activity.date, Activity.startTime, Activity.activityID")
    dbCursor.execute(sql, (club_id, year))
    activities = dbCursor.fetchall()
    members = "\n".join(f"{sid}: {name}" for sid, name in students) or "No members."
    events = "\n\n".join(f"{day} | {start}–{end} | {kind}\n{description} | Room: {room or 'N/A'}"
                           for kind, day, start, end, description, room in activities) or "No activities."
    return f"{club_name.strip()} — {year}\nAdvisor: {advisor}\n\nMembers:\n{members}\n\nActivities:\n{events}"


# ADDED: Required functionality 3(c): view all clubs and their advisors for a year.
@database_action("Clubs and Faculty Advisors", results=True)
def view_advisors(school_year):
    year = positive_int(school_year, "School Year", 9999)
    sql = ("SELECT Club.clubName, Faculty.name FROM ClubYear "
           "INNER JOIN Club ON ClubYear.clubID = Club.clubID "
           "INNER JOIN Faculty ON ClubYear.facultyID = Faculty.facultyID "
           "WHERE ClubYear.academicYear = %s ORDER BY Club.clubName")
    dbCursor.execute(sql, (year,))
    rows = dbCursor.fetchall()
    listing = "\n".join(f"{club}: {advisor}" for club, advisor in rows) or "No club-year records found."
    return f"Faculty advisors for {year}\n\n{listing}"


# Function to view Student Information
@database_action("Student Schedule", results=True)
def student_info(student_id, date):
    student_id = positive_int(student_id, "Student ID")
    date = valid_date(date) if date.strip() else None
    dbCursor.execute("SELECT name FROM Student WHERE studentID = %s", (student_id,))
    row = dbCursor.fetchone()
    if row is None:
        raise ValueError(f"Student ID {student_id} does not exist.")
    student_name = row[0]
    # Preserve the club/year join and optional date filter; show full details either way.
    sql = ("SELECT Club.clubName, Activity.activityType, Activity.date, Activity.startTime, "
           "Activity.endTime, Activity.description, Classroom.roomNumber "
           "FROM Membership "
           "INNER JOIN Club ON Membership.clubID = Club.clubID "
           "INNER JOIN Activity ON Membership.clubID = Activity.clubID "
           "AND Membership.academicYear = Activity.academicYear "
           "LEFT JOIN Classroom ON Activity.classroomID = Classroom.classroomID "
           "WHERE Membership.studentID = %s")
    val = (student_id,)
    if date is not None:
        sql += " AND Activity.date = %s"
        val = (student_id, date)
    sql += " ORDER BY Activity.date, Activity.startTime, Club.clubName"
    dbCursor.execute(sql, val)
    rows = dbCursor.fetchall()
    events = "\n\n".join(f"{day} | {start}–{end} | {club} ({kind})\n{description} | Room: {room or 'N/A'}"
                           for club, kind, day, start, end, description, room in rows) or "No activities found."
    return f"{student_name} (ID {student_id})\nSchedule: {date or 'All dates'}\n\n{events}"


# Function to schedule a Club Meeting or Activity
@database_action("Success")
def schedule_event(club_name, school_year, activity_type, date, start_time, end_time, description, classroom):
    year = positive_int(school_year, "School Year", 9999)
    activity_type = activity_type.strip()
    if activity_type not in ("meeting", "field trip"):
        raise ValueError("Choose meeting or field trip.")
    date = valid_date(date)
    start_time = valid_time(start_time)
    end_time = valid_time(end_time)
    if end_time <= start_time:
        raise ValueError("End time must be later than start time.")
    description = required(description, "Description", 255)
    classroom = classroom.strip()
    if activity_type == "meeting" and not classroom:
        raise ValueError("A classroom is required for meetings.")
    club_id = get_club_id(club_name)
    check_club_year(club_id, year)

    # FIX: A room typed incorrectly must be rejected, not silently stored as NULL.
    classroom_id = None
    if classroom:
        dbCursor.execute("SELECT classroomID FROM Classroom WHERE roomNumber = %s", (classroom,))
        rooms = dbCursor.fetchall()
        if not rooms:
            raise ValueError(f"Classroom '{classroom}' does not exist.")
        if len(rooms) != 1:
            raise ValueError(f"Classroom number '{classroom}' is ambiguous.")
        classroom_id = rooms[0][0]

    # Keep conflict enforcement in the existing SQL triggers. Their errors are
    # caught and displayed by database_action; a blank field-trip room is SQL NULL.
    sql = ("INSERT INTO Activity (activityType, date, startTime, endTime, description, clubID, academicYear, classroomID) "
           "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)")
    dbCursor.execute(sql, (activity_type, date, start_time, end_time, description, club_id, year, classroom_id))
    return f"Scheduled {activity_type} for {club_name.strip()} on {date}, {start_time}–{end_time}."


# FIX: Start the program only when this file is run directly.
def build_gui():
    #Stack the pages on top of each other so only the top page shows
    otherpage = tk.Frame(window, bg="white")
    otherpage.pack(fill=tk.BOTH, expand=True)
    otherpage.grid_rowconfigure(0, weight=1)
    otherpage.grid_columnconfigure(0, weight=1)

    pages: dict[str, tk.Frame] = {}
    for name in ("main", "insert", "assign", "create", "view", "viewStudent", "schedule", "advisors"):
        page = tk.Frame(otherpage, bg="white", padx=20, pady=20)
        page.grid(row=0, column=0, sticky="nsew")
        pages[name] = page


    #Main Page
    main_frame = tk.Frame(pages["main"], bg="white")
    main_frame.pack(fill=tk.BOTH, expand=True)

    main_frame.grid_columnconfigure(0, weight=1)

    #Create buttons to go to different pages
    insert_button = tk.Button(main_frame, text="Insert Student into Club", command=lambda: show_frame(pages["insert"])).grid(row=0, column=0, pady = 8, sticky = "ew")
    assign_button = tk.Button(main_frame, text="Assign Faculty Member", command=lambda: show_frame(pages["assign"])).grid(row=1, column=0, pady = 8, sticky = "ew")
    create_button = tk.Button(main_frame, text="Create Club", command=lambda: show_frame(pages["create"])).grid(row=2, column=0, pady = 8, sticky = "ew")
    view_button = tk.Button(main_frame, text="View Club Information", command=lambda: show_frame(pages["view"])).grid(row=3, column=0, pady = 8, sticky = "ew")
    viewStudent_button = tk.Button(main_frame, text="View Student Information", command=lambda: show_frame(pages["viewStudent"])).grid(row=4, column=0, pady = 8, sticky = "ew")
    schedule_button = tk.Button(main_frame, text="Schedule Club Meetings and Activities", command=lambda: show_frame(pages["schedule"])).grid(row=5, column=0, pady = 8, sticky = "ew")
    # ADDED: Access the required year-wide club/advisor listing.
    tk.Button(main_frame, text="View All Clubs and Advisors by Year", command=lambda: show_frame(pages["advisors"])).grid(row=6, column=0, pady=8, sticky="ew")
    exit_button = tk.Button(main_frame, text="Exit", command=window.quit).grid(row=7, column=0, pady=8, sticky="ew")

    #---------------------------------------------------------------------------
    #Insert Page
    #---------------------------------------------------------------------------
    insert_frame = tk.Frame(pages["insert"], bg="white")
    insert_frame.pack(fill=tk.BOTH, expand=True)
    insert_frame.grid_columnconfigure(0, weight=1)

    #Create Labels to get the Student ID from the User
    student_ID_label = tk.Label(insert_frame, text="Student ID:", bg="white")
    student_ID_label.grid(row=0, column=0, sticky="w", padx=5,pady=5)
    student_ID_entry = tk.Entry(insert_frame)
    student_ID_entry.grid(row=0, column=1, padx=5, pady=5)

    #Create Labels to get the Club Name from the User
    club_name_label = tk.Label(insert_frame, text="Club Name:", bg="white")
    club_name_label.grid(row=1, column=0, sticky="w", padx=5, pady=5)
    club_name_entry = tk.Entry(insert_frame)
    club_name_entry.grid(row=1, column=1, padx=5, pady=5)

    #Create Labels to get school year from the User
    school_year_label = tk.Label(insert_frame, text="School Year:", bg="white")
    school_year_label.grid(row=2, column=0, sticky="w", padx=5, pady=5)
    school_year_entry = tk.Entry(insert_frame)
    school_year_entry.grid(row=2, column=1, padx=5, pady=5)

    #Create a button to submit the data
    insert_submit_button = tk.Button(insert_frame, text="Insert", command=lambda: insert_data(student_ID_entry.get(), club_name_entry.get(), school_year_entry.get()))
    insert_submit_button.grid(row=3, column=0, columnspan=2, pady=10)

    #Back button to return to the main page
    insert_back_button = tk.Button(insert_frame, text="Back", command=lambda: show_frame(pages["main"]))
    insert_back_button.grid(row=4, column=0, columnspan=2, pady=10)
    #---------------------------------------------------------------------------
    #Assign Page
    #---------------------------------------------------------------------------
    assign_frame = tk.Frame(pages["assign"], bg="white")
    assign_frame.pack(fill=tk.BOTH, expand=True)
    assign_frame.grid_columnconfigure(0, weight=1)

    #Creating labels to get the Faculty ID from the User
    faculty_ID_label = tk.Label(assign_frame, text="Faculty ID:", bg="white")
    faculty_ID_label.grid(row=0, column=0, sticky="w", padx=5, pady=5)
    faculty_ID_entry = tk.Entry(assign_frame)
    faculty_ID_entry.grid(row=0, column=1, padx=5, pady=5)

    #Creating the label to get the Club Name from the User
    club_name_assign_label = tk.Label(assign_frame, text="Club Name:", bg="white")
    club_name_assign_label.grid(row=1, column=0, sticky="w", padx=5, pady=5)
    club_name_assign_entry = tk.Entry(assign_frame)
    club_name_assign_entry.grid(row=1, column=1, padx=5, pady=5)

    #Create a label to get the School Year from the User
    year_assign_label = tk.Label(assign_frame, text="School Year:", bg="white")
    year_assign_label.grid(row=2, column=0, sticky="w", padx=5, pady=5)
    year_assign_entry = tk.Entry(assign_frame)
    year_assign_entry.grid(row=2, column=1, padx=5, pady=5)

    #Create a button to submit the data
    assign_submit_button = tk.Button(assign_frame, text="Assign", command=lambda: assign_faculty(faculty_ID_entry.get(), club_name_assign_entry.get(), year_assign_entry.get()))
    assign_submit_button.grid(row=3, column=0, columnspan=2, pady=10)

    #Create a back button to return to the main page
    assign_back_button = tk.Button(assign_frame, text="Back", command=lambda: show_frame(pages["main"]))
    assign_back_button.grid(row=4, column=0, columnspan=2, pady=10)
    #---------------------------------------------------------------------------
    #Create Club Page
    #---------------------------------------------------------------------------
    create_frame = tk.Frame(pages["create"], bg="white")
    create_frame.pack(fill=tk.BOTH, expand=True)
    create_frame.grid_columnconfigure(0, weight=1)

    #Creating Labels to get the Club Name from the User
    club_create_label = tk.Label(create_frame, text="Club Name:", bg="white")
    club_create_label.grid(row=0, column=0, sticky="w", padx=5, pady=5)
    club_create_entry = tk.Entry(create_frame)
    club_create_entry.grid(row=0, column=1, padx=5, pady=5)


    #Create a button to submit the data
    create_submit_button = tk.Button(create_frame, text="Create Club", command=lambda: create_club(club_create_entry.get()))
    create_submit_button.grid(row=2, column=0, columnspan=2, pady=10)

    #Create a back button to return to the main page
    create_back_button = tk.Button(create_frame, text="Back", command=lambda: show_frame(pages["main"]))
    create_back_button.grid(row=3, column=0, columnspan=2, pady=10)
    #----------------------------------------------------------------------------
    #View Club Page
    #----------------------------------------------------------------------------
    view_frame = tk.Frame(pages["view"], bg="white")
    view_frame.pack(fill=tk.BOTH, expand=True)
    view_frame.grid_columnconfigure(0, weight=1)

    #Create a Label to Get the Club Name from User
    club_view_label = tk.Label(view_frame, text="Club Name:", bg="white")
    club_view_label.grid(row=0, column=0, sticky="w", padx=5, pady=5)
    club_view_entry = tk.Entry(view_frame)
    club_view_entry.grid(row=0, column=1, padx=5, pady=5)

    #Create a Label to Get the School Year from User
    view_year_label = tk.Label(view_frame, text="School Year:", bg="white")
    view_year_label.grid(row=1, column=0, sticky="w", padx=5, pady=5)
    view_year_entry = tk.Entry(view_frame)
    view_year_entry.grid(row=1, column=1, padx=5, pady=5)

    #Create a button to submit the Club Name and view the information
    view_submit_button = tk.Button(view_frame, text="View Club Information", command=lambda: view_club_info(club_view_entry.get(), view_year_entry.get()))
    view_submit_button.grid(row=2, column=0, columnspan=2, pady=10)

    #Create a back button to return to the main page
    view_back_button = tk.Button(view_frame, text="Back", command=lambda: show_frame(pages["main"]))
    view_back_button.grid(row=3, column=0, columnspan=2, pady=10)

    #----------------------------------------------------------------------------
    #View Student Page
    #----------------------------------------------------------------------------
    viewStudent_frame = tk.Frame(pages["viewStudent"], bg="white")
    viewStudent_frame.pack(fill=tk.BOTH, expand=True)
    viewStudent_frame.grid_columnconfigure(0, weight=1)

    #Create a Label to Get the Student ID from User
    student_ID_view_label = tk.Label(viewStudent_frame, text="Student ID:", bg="white")
    student_ID_view_label.grid(row=0, column=0, sticky="w", padx=5, pady=5)
    student_ID_view_entry = tk.Entry(viewStudent_frame)
    student_ID_view_entry.grid(row=0, column=1, padx=5, pady=5)

    #Create an optional date field for the student's activity schedule
    student_date_label = tk.Label(viewStudent_frame, text="Date (YYYY-MM-DD, optional):", bg="white")
    student_date_label.grid(row=1, column=0, sticky="w", padx=5, pady=5)
    student_date_entry = tk.Entry(viewStudent_frame)
    student_date_entry.grid(row=1, column=1, padx=5, pady=5)

    #Create a button to submit the Student ID and view the information
    viewStudent_submit_button = tk.Button(viewStudent_frame, text="View Student Information", command=lambda: student_info(student_ID_view_entry.get(), student_date_entry.get()))
    viewStudent_submit_button.grid(row=2, column=0, columnspan=2, pady=10)

    #Create a back button to return to the main page
    viewStudent_back_button = tk.Button(viewStudent_frame, text="Back", command=lambda: show_frame(pages["main"]))
    viewStudent_back_button.grid(row=3, column=0, columnspan=2, pady=10)
    #---------------------------------------------------------------------------
    #Schedule Page
    #---------------------------------------------------------------------------
    schedule_frame = tk.Frame(pages["schedule"], bg="white")
    schedule_frame.pack(fill=tk.BOTH, expand=True)
    schedule_frame.grid_columnconfigure(0, weight=1)

    #Create a Label to Get the Club Name from User
    club_name_schedule_label = tk.Label(schedule_frame, text="Club Name:", bg="white")
    club_name_schedule_label.grid(row=0, column=0, sticky="w", padx=5, pady=5)
    club_name_schedule_entry = tk.Entry(schedule_frame)
    club_name_schedule_entry.grid(row=0, column=1, padx=5, pady=5)

    #Create a Label to Get the School Year from User
    school_year_schedule_label = tk.Label(schedule_frame, text="School Year (e.g. 2026):", bg="white")
    school_year_schedule_label.grid(row=1, column=0, sticky="w", padx=5, pady=5)
    school_year_schedule_entry = tk.Entry(schedule_frame)
    school_year_schedule_entry.grid(row=1, column=1, padx=5, pady=5)

    #Select the activity type
    activity_type_label = tk.Label(schedule_frame, text="Activity Type:", bg="white")
    activity_type_label.grid(row=2, column=0, sticky="w", padx=5, pady=5)
    activity_type = tk.StringVar(value="meeting")
    activity_type_menu = tk.OptionMenu(schedule_frame, activity_type, "meeting", "field trip")
    activity_type_menu.grid(row=2, column=1, padx=5, pady=5, sticky="ew")

    #Create a Label to Get a Date from User
    date_label = tk.Label(schedule_frame, text="Date (YYYY-MM-DD):", bg="white")
    date_label.grid(row=3, column=0, sticky="w", padx=5, pady=5)
    date_entry = tk.Entry(schedule_frame)
    date_entry.grid(row=3, column=1, padx=5, pady=5)

    #Get the start and end times from User
    start_time_label = tk.Label(schedule_frame, text="Start Time (HH:MM or HH:MM:SS):", bg="white")
    start_time_label.grid(row=4, column=0, sticky="w", padx=5, pady=5)
    start_time_entry = tk.Entry(schedule_frame)
    start_time_entry.grid(row=4, column=1, padx=5, pady=5)

    end_time_label = tk.Label(schedule_frame, text="End Time (HH:MM or HH:MM:SS):", bg="white")
    end_time_label.grid(row=5, column=0, sticky="w", padx=5, pady=5)
    end_time_entry = tk.Entry(schedule_frame)
    end_time_entry.grid(row=5, column=1, padx=5, pady=5)

    #Description of the event
    description_label = tk.Label(schedule_frame, text="Description:", bg="white")
    description_label.grid(row=6, column=0, sticky="w", padx=5, pady=5)
    description_entry = tk.Entry(schedule_frame)
    description_entry.grid(row=6, column=1, padx=5, pady=5)

    #Classroom of the event (optional for field trips)
    classroom_label = tk.Label(schedule_frame, text="Classroom (room number):", bg="white")
    classroom_label.grid(row=7, column=0, sticky="w", padx=5, pady=5)
    classroom_entry = tk.Entry(schedule_frame)
    classroom_entry.grid(row=7, column=1, padx=5, pady=5)

    #Update classroom label when the activity type changes
    def update_classroom_label(*args):
        if activity_type.get() == "field trip":
            classroom_label.config(text="Classroom (optional):")
        else:
            classroom_label.config(text="Classroom (room number):")

    activity_type.trace_add("write", update_classroom_label)

    #Create a button to submit the data
    schedule_button = tk.Button(schedule_frame, text="Schedule Event", command=lambda: schedule_event(
        club_name_schedule_entry.get(), school_year_schedule_entry.get(), activity_type.get(),
        date_entry.get(), start_time_entry.get(), end_time_entry.get(),
        description_entry.get(), classroom_entry.get()))
    schedule_button.grid(row=8, column=0, columnspan=2, pady=10)

    #Create a back button to return to the main page
    schedule_back_button = tk.Button(schedule_frame, text="Back", command=lambda: show_frame(pages["main"]))
    schedule_back_button.grid(row=9, column=0, columnspan=2, pady=10)
    #---------------------------------------------------------------------------
    #---------------------------------------------------------------------------
    # ADDED: All clubs and faculty advisors for a specific year
    advisors_frame = tk.Frame(pages["advisors"], bg="white")
    advisors_frame.pack(fill=tk.BOTH, expand=True)
    advisors_frame.grid_columnconfigure(0, weight=1)
    tk.Label(advisors_frame, text="School Year (e.g. 2026):", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=5)
    advisors_year_entry = tk.Entry(advisors_frame)
    advisors_year_entry.grid(row=0, column=1, padx=5, pady=5)
    tk.Button(advisors_frame, text="View Clubs and Advisors", command=lambda: view_advisors(advisors_year_entry.get())).grid(row=1, column=0, columnspan=2, pady=10)
    tk.Button(advisors_frame, text="Back", command=lambda: show_frame(pages["main"])).grid(row=2, column=0, columnspan=2, pady=10)
    #---------------------------------------------------------------------------
    show_frame(pages["main"], "405G Database GUI")
    return pages


def main():
    global window
    window = tk.Tk()
    window.title("405G Database GUI")
    window.geometry("680x540")
    window.minsize(620, 500)
    window.configure(bg="white")
    window.withdraw()
    try:
        if not connect_to_database():
            return
        build_gui()
        window.deiconify()
        window.protocol("WM_DELETE_WINDOW", window.quit)
        window.mainloop()
    finally:
        close_database()
        window.destroy()


if __name__ == "__main__":
    main()
