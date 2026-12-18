-- CS 405G - Term Project Part III
-- After-School Club Database

-- -----------------------------------------------------------
-- 1. Drop the old tables, child tables first
-- -----------------------------------------------------------

drop table if exists Activity;
drop table if exists Membership;
drop table if exists ClubYear;
drop table if exists Classroom;
drop table if exists Student;
drop table if exists Faculty;
drop table if exists Club;

-- -----------------------------------------------------------
-- 2. Create the seven tables from Part II
-- -----------------------------------------------------------

create table Club (
    clubID int auto_increment primary key,
    clubName varchar(100) not null unique
);

create table Faculty (
    facultyID int primary key,
    name varchar(100) not null
);

create table Student (
    studentID int primary key,
    name varchar(100) not null
);

create table Classroom (
    classroomID int auto_increment primary key,
    roomNumber varchar(20) not null
);

-- One record per club per academic year, with one required advisor.
create table ClubYear (
    clubID int,
    academicYear int,
    facultyID int not null,
    primary key (clubID, academicYear),
    constraint fkClubYearClub foreign key (clubID)
        references Club(clubID),
    constraint fkClubYearFaculty foreign key (facultyID)
        references Faculty(facultyID)
);

-- A student cannot join the same club twice in the same year.
create table Membership (
    studentID int,
    clubID int,
    academicYear int,
    primary key (studentID, clubID, academicYear),
    constraint fkMembershipStudent foreign key (studentID)
        references Student(studentID),
    constraint fkMembershipClubYear foreign key (clubID, academicYear)
        references ClubYear(clubID, academicYear)
);

-- A meeting requires a classroom, while a field trip may not have one.
create table Activity (
    activityID int auto_increment primary key,
    activityType varchar(20) not null,
    date date not null,
    startTime time not null,
    endTime time not null,
    description varchar(255) not null,
    clubID int not null,
    academicYear int not null,
    classroomID int,
    constraint fkActivityClubYear foreign key (clubID, academicYear)
        references ClubYear(clubID, academicYear),
    constraint fkActivityClassroom foreign key (classroomID)
        references Classroom(classroomID),
    constraint ckActivityType check (activityType in ('meeting', 'field trip')),
    constraint ckActivityTime check (endTime > startTime),
    constraint ckMeetingRoom check (activityType = 'field trip' or classroomID is not null)
);

-- -----------------------------------------------------------
-- 3. Triggers to prevent overlapping activities
-- -----------------------------------------------------------
-- Two time intervals overlap when:
--     new start time < existing end time
--     AND new end time > existing start time.
-- Back-to-back activities are allowed.

-- Check new activities before they are inserted.
delimiter //
create trigger checkActivityInsert
before insert on Activity
for each row
begin
    declare clubCount int default 0;
    declare roomCount int default 0;

    select count(*) into clubCount
    from Activity
    where clubID = new.clubID
      and date = new.date
      and startTime < new.endTime
      and endTime > new.startTime;

    if (clubCount > 0) then
        SIGNAL SQLSTATE '45000'
        set MESSAGE_TEXT = 'Club already has an activity at that time';
    end if;

    if (new.classroomID is not null) then
        select count(*) into roomCount
        from Activity
        where classroomID = new.classroomID
          and date = new.date
          and startTime < new.endTime
          and endTime > new.startTime;

        if (roomCount > 0) then
            SIGNAL SQLSTATE '45000'
            set MESSAGE_TEXT = 'Classroom is already booked at that time';
        end if;
    end if;
end //
delimiter ;

-- Check activities before they are updated.
-- Do not count the activity being updated as a conflict with itself.
delimiter //
create trigger checkActivityUpdate
before update on Activity
for each row
begin
    declare clubCount int default 0;
    declare roomCount int default 0;

    select count(*) into clubCount
    from Activity
    where activityID <> old.activityID
      and clubID = new.clubID
      and date = new.date
      and startTime < new.endTime
      and endTime > new.startTime;

    if (clubCount > 0) then
        SIGNAL SQLSTATE '45000'
        set MESSAGE_TEXT = 'Club already has an activity at that time';
    end if;

    if (new.classroomID is not null) then
        select count(*) into roomCount
        from Activity
        where activityID <> old.activityID
          and classroomID = new.classroomID
          and date = new.date
          and startTime < new.endTime
          and endTime > new.startTime;

        if (roomCount > 0) then
            SIGNAL SQLSTATE '45000'
            set MESSAGE_TEXT = 'Classroom is already booked at that time';
        end if;
    end if;
end //
delimiter ;

-- -----------------------------------------------------------
-- 4. Insert sample data
-- -----------------------------------------------------------

insert into Faculty values
    (1, 'Jordan Lee'),
    (2, 'Morgan Rivera'),
    (3, 'Taylor Brooks');

insert into Student values
    (1001, 'Alex Parker'),
    (1002, 'Jamie Chen'),
    (1003, 'Sam Patel'),
    (1004, 'Riley Morgan'),
    (1005, 'Casey Johnson');

insert into Club values
    (1, 'Science Club'),
    (2, 'Robotics Club'),
    (3, 'Art Club');

insert into Classroom values
    (1, '101'),
    (2, '102'),
    (3, '103');

-- Science Club has a different advisor in 2025 and 2026.
insert into ClubYear values
    (1, 2025, 1),
    (1, 2026, 2),
    (2, 2026, 1),
    (3, 2026, 3);

-- Student 1001 is in Science Club in both years, and joins Robotics in 2026.
insert into Membership values
    (1001, 1, 2025),
    (1001, 1, 2026),
    (1001, 2, 2026),
    (1002, 1, 2026),
    (1002, 3, 2026),
    (1003, 2, 2026),
    (1004, 2, 2026),
    (1004, 3, 2026),
    (1005, 3, 2026);

insert into Activity values
    (1, 'meeting', '2025-12-03', '15:30:00', '16:30:00',
     'Science experiments', 1, 2025, 1),
    (2, 'meeting', '2026-11-24', '15:30:00', '16:30:00',
     'Science fair planning', 1, 2026, 1),
    (3, 'meeting', '2026-11-24', '15:45:00', '16:45:00',
     'Build and test robots', 2, 2026, 2),
    (4, 'meeting', '2026-11-24', '15:30:00', '16:30:00',
     'Watercolor workshop', 3, 2026, 3),
    (5, 'meeting', '2026-11-24', '16:45:00', '17:45:00',
     'Robotics showcase preparation', 2, 2026, 1),
    (6, 'meeting', '2026-12-01', '15:30:00', '16:30:00',
     'Science project presentations', 1, 2026, 1),
    (7, 'field trip', '2026-12-05', '09:00:00', '12:00:00',
     'Science museum visit', 1, 2026, null),
    (8, 'field trip', '2026-12-05', '10:00:00', '12:00:00',
     'Art museum visit', 3, 2026, null);

-- -----------------------------------------------------------
-- 5. Example queries for the application
-- -----------------------------------------------------------

show tables;

-- View the students in Science Club in academic year 2026.
select Student.studentID, Student.name
from Membership join Student on Membership.studentID = Student.studentID
where Membership.clubID = 1 and Membership.academicYear = 2026
order by Student.name;

-- View each club and its faculty advisor for academic year 2026.
select Club.clubName, Faculty.name as advisorName
from ClubYear
join Club on ClubYear.clubID = Club.clubID
join Faculty on ClubYear.facultyID = Faculty.facultyID
where ClubYear.academicYear = 2026
order by Club.clubName;

-- View meetings and field trips student 1001 is expected to attend on 2026-11-24.
select Club.clubName, Activity.activityType, Activity.date,
       Activity.startTime, Activity.endTime, Activity.description,
       Activity.classroomID
from Membership
join Club on Membership.clubID = Club.clubID
join Activity on Membership.clubID = Activity.clubID
    and Membership.academicYear = Activity.academicYear
where Membership.studentID = 1001
    and Activity.date = '2026-11-24'
order by Activity.startTime;

-- View all activities for Science Club in academic year 2026.
select activityID, activityType, date, startTime, endTime,
       description, classroomID
from Activity
where clubID = 1 and academicYear = 2026
order by date, startTime;

-- -----------------------------------------------------------
-- 6. Optional constraint tests (uncomment one at a time)
-- -----------------------------------------------------------
-- These statements should be rejected by the database.
--
-- Overlap for the same club (Science Club at 15:30-16:30):
-- insert into Activity values
--     (9, 'meeting', '2026-11-24', '16:00:00', '17:00:00',
--      'Overlapping Science meeting', 1, 2026, 3);
--
-- Overlap for the same classroom (room 101 at 15:30-16:30):
-- insert into Activity values
--     (10, 'meeting', '2026-11-24', '16:00:00', '17:00:00',
--      'Overlapping Art meeting', 3, 2026, 1);
--
-- End time before start time:
-- insert into Activity values
--     (11, 'meeting', '2026-12-07', '16:00:00', '15:00:00',
--      'Invalid time', 1, 2026, 2);
--
-- Meeting with no classroom:
-- insert into Activity values
--     (12, 'meeting', '2026-12-07', '15:00:00', '16:00:00',
--      'Missing room', 1, 2026, null);
--
-- Duplicate membership:
-- insert into Membership values (1001, 1, 2026);
