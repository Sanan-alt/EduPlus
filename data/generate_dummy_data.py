"""Add 60 synthetic students plus attendance/marks without altering existing rows.

The ML model needs a reasonable number of students to produce a meaningful
train/test split. The 4 manually-inserted students from Phase 3 aren't
enough on their own, so this script tops the database up with realistic
data (with a fixed random seed, so results are reproducible for the viva).
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db_config import get_sql_connection  # noqa: E402

fake = Faker()
random.seed(42)
Faker.seed(42)


def main():
    c = get_sql_connection()
    try:
        cur = c.cursor()
        cur.execute("SELECT roll_number FROM Students")
        existing = {r.roll_number for r in cur.fetchall()}
        cur.execute("SELECT subject_id FROM Subjects ORDER BY subject_id")
        subjects = [r.subject_id for r in cur.fetchall()]
        if not subjects:
            raise RuntimeError("Create at least one Subject first.")

        added = 0
        start = date.today() - timedelta(days=90)
        for n in range(60):
            roll = f"SPAS-{1000 + n}"
            if roll in existing:
                continue
            profile = random.choices(["risk", "average", "good"], [25, 45, 30])[0]
            if profile == "risk":
                att, mark, sub = random.uniform(35, 65), random.uniform(30, 58), random.uniform(0.25, 0.60)
            elif profile == "good":
                att, mark, sub = random.uniform(80, 98), random.uniform(70, 98), random.uniform(0.80, 1)
            else:
                att, mark, sub = random.uniform(60, 84), random.uniform(50, 78), random.uniform(0.55, 0.85)

            cur.execute(
                """INSERT INTO Students(name,roll_number,course,semester)
                   OUTPUT INSERTED.student_id VALUES(?,?,?,?)""",
                fake.name(),
                roll,
                random.choice(["Computer Science", "Software Engineering"]),
                random.randint(1, 4),
            )
            sid = cur.fetchone()[0]
            added += 1

            for subject in subjects:
                for i in range(30):
                    cur.execute(
                        "INSERT INTO Attendance(student_id,subject_id,att_date,status) VALUES(?,?,?,?)",
                        sid,
                        subject,
                        start + timedelta(days=i * 3),
                        "Present" if random.random() < att / 100 else "Absent",
                    )
                for typ, spread in [("Internal", 8), ("Final", 7)]:
                    cur.execute(
                        "INSERT INTO Marks(student_id,subject_id,exam_type,score) VALUES(?,?,?,?)",
                        sid,
                        subject,
                        typ,
                        max(0, min(100, random.gauss(mark, spread))),
                    )
                for _ in range(5):
                    score = max(0, min(100, random.gauss(mark, 10))) if random.random() < sub else None
                    cur.execute(
                        "INSERT INTO Marks(student_id,subject_id,exam_type,score) VALUES(?,?,?,?)",
                        sid,
                        subject,
                        "Assignment",
                        score,
                    )
        c.commit()
        print("Added", added, "students and their training records.")
    finally:
        c.close()


if __name__ == "__main__":
    main()
