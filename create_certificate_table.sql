-- SQL Script to create courses_certificate table
-- Run this in SQLite if migrations don't work

CREATE TABLE IF NOT EXISTS courses_certificate (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    enrollment_id INTEGER NOT NULL UNIQUE,
    certificate_number VARCHAR(50) NOT NULL UNIQUE,
    issued_at DATETIME NOT NULL,
    FOREIGN KEY (student_id) REFERENCES auth_user(id),
    FOREIGN KEY (course_id) REFERENCES courses_course(id),
    FOREIGN KEY (enrollment_id) REFERENCES courses_enrollment(id)
);

-- Create indexes
CREATE INDEX IF NOT EXISTS courses_cer_student_course_idx 
    ON courses_certificate(student_id, course_id);

CREATE INDEX IF NOT EXISTS courses_cer_issued_at_idx 
    ON courses_certificate(issued_at);

-- Add unique constraint
CREATE UNIQUE INDEX IF NOT EXISTS courses_certificate_student_course_unique 
    ON courses_certificate(student_id, course_id);
