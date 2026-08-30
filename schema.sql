-- SPAS database schema. Safe to re-run: each CREATE TABLE is guarded so
-- running this script again will not error if the tables already exist.
-- Run this in SSMS against Student_Performance_DB (create the database
-- first with: CREATE DATABASE Student_Performance_DB;)

USE Student_Performance_DB;
GO

IF OBJECT_ID('dbo.Faculty', 'U') IS NULL
CREATE TABLE Faculty (
    faculty_id INT PRIMARY KEY IDENTITY(1,1),
    name VARCHAR(100) NOT NULL,
    department VARCHAR(100)
);
GO

IF OBJECT_ID('dbo.Students', 'U') IS NULL
CREATE TABLE Students (
    student_id INT PRIMARY KEY IDENTITY(1,1),
    name VARCHAR(100) NOT NULL,
    roll_number VARCHAR(50) UNIQUE NOT NULL,
    course VARCHAR(100),
    semester INT,
    faculty_id INT NULL FOREIGN KEY REFERENCES Faculty(faculty_id)
);
GO

IF OBJECT_ID('dbo.Subjects', 'U') IS NULL
CREATE TABLE Subjects (
    subject_id INT PRIMARY KEY IDENTITY(1,1),
    subject_name VARCHAR(100) NOT NULL,
    faculty_id INT FOREIGN KEY REFERENCES Faculty(faculty_id)
);
GO

IF OBJECT_ID('dbo.Attendance', 'U') IS NULL
CREATE TABLE Attendance (
    attendance_id INT PRIMARY KEY IDENTITY(1,1),
    student_id INT FOREIGN KEY REFERENCES Students(student_id),
    subject_id INT FOREIGN KEY REFERENCES Subjects(subject_id),
    att_date DATE NOT NULL,
    status VARCHAR(10) CHECK (status IN ('Present', 'Absent', 'Leave'))
);
GO

IF OBJECT_ID('dbo.Marks', 'U') IS NULL
CREATE TABLE Marks (
    marks_id INT PRIMARY KEY IDENTITY(1,1),
    student_id INT FOREIGN KEY REFERENCES Students(student_id),
    subject_id INT FOREIGN KEY REFERENCES Subjects(subject_id),
    exam_type VARCHAR(50) CHECK (exam_type IN ('Internal', 'Assignment', 'Final')),
    score FLOAT
);
GO

IF OBJECT_ID('dbo.Departments', 'U') IS NULL
CREATE TABLE Departments (department_id INT PRIMARY KEY IDENTITY(1,1), department_name VARCHAR(150) UNIQUE NOT NULL);
GO
IF OBJECT_ID('dbo.Users', 'U') IS NULL
CREATE TABLE Users (user_id INT PRIMARY KEY IDENTITY(1,1), username VARCHAR(100) UNIQUE NOT NULL, password_hash VARCHAR(255) NOT NULL, role VARCHAR(20) NOT NULL CHECK (role IN ('Admin','Faculty','Student')), display_name VARCHAR(150), created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME());
GO

-- MongoDB (create via mongosh, not this file):
--   use Student_Performance_DB
--   db.createCollection("Feedback")   -- {student_roll, subject, message, date}
--   db.createCollection("Logs")       -- {action, user_role, roll_number/faculty_name, timestamp}
