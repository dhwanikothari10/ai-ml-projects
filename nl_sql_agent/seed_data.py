"""Creates job_hiring.db and fills it with synthetic but realistic-looking
hiring data, so the app works out of the box without needing a real data
source. Run once: python seed_data.py
"""

import sqlite3
import random
import os
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "job_hiring.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

random.seed(42)  # reproducible data across runs

COMPANIES = [
    ("NimbusTech", "Software", "Bangalore", "mid-size"),
    ("Veridian Analytics", "Data & AI", "Pune", "startup"),
    ("Solace Systems", "Fintech", "Mumbai", "mid-size"),
    ("Orbit Cloud", "Cloud Infrastructure", "Hyderabad", "enterprise"),
    ("Quanta Robotics", "Robotics", "Bangalore", "startup"),
    ("Brightline AI", "AI & ML", "Ahmedabad", "startup"),
    ("Stratos Retail", "E-commerce", "Delhi", "enterprise"),
    ("Pinewood Health", "Healthtech", "Pune", "mid-size"),
    ("Vector Labs", "AI & ML", "Bangalore", "startup"),
    ("Granite Bank", "Fintech", "Mumbai", "enterprise"),
    ("Lumen Logistics", "Logistics", "Chennai", "mid-size"),
    ("Crestline Media", "Media & Entertainment", "Mumbai", "mid-size"),
]

ROLES = [
    ("Python Developer", ["Python", "Django", "REST APIs", "PostgreSQL"]),
    ("AI/ML Engineer", ["Python", "PyTorch", "LangChain", "RAG"]),
    ("Data Scientist", ["Python", "SQL", "Pandas", "Statistics"]),
    ("Backend Developer", ["Python", "FastAPI", "MongoDB", "Docker"]),
    ("Generative AI Engineer", ["Python", "LangGraph", "LLMs", "Prompt Engineering"]),
    ("Data Analyst", ["SQL", "Excel", "Power BI", "Python"]),
    ("DevOps Engineer", ["Docker", "Kubernetes", "AWS", "CI/CD"]),
    ("Frontend Developer", ["JavaScript", "React", "CSS", "HTML"]),
]

LOCATIONS = ["Bangalore", "Pune", "Mumbai", "Hyderabad", "Ahmedabad", "Delhi", "Chennai", "Remote"]

FIRST_NAMES = ["Aarav", "Vivaan", "Aditya", "Krishna", "Ishaan", "Saanvi", "Ananya", "Diya",
               "Myra", "Aadhya", "Rohan", "Kabir", "Aryan", "Sara", "Priya", "Neha", "Karan",
               "Pooja", "Tanvi", "Arjun", "Meera", "Dhruv", "Riya", "Yash", "Sneha", "Manav"]
LAST_NAMES = ["Sharma", "Verma", "Patel", "Iyer", "Reddy", "Nair", "Gupta", "Mehta", "Joshi",
              "Kapoor", "Choudhary", "Pillai", "Rao", "Desai", "Malhotra"]


def random_date(start_days_ago=180, end_days_ago=0):
    days_ago = random.randint(end_days_ago, start_days_ago)
    return (date.today() - timedelta(days=days_ago)).isoformat()


def seed():
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    # companies
    conn.executemany(
        "INSERT INTO companies (name, industry, location, size) VALUES (?, ?, ?, ?)",
        COMPANIES,
    )
    company_ids = [row[0] for row in conn.execute("SELECT id FROM companies")]

    # job postings
    postings = []
    for _ in range(45):
        title, skills = random.choice(ROLES)
        base = random.uniform(6, 14)
        spread = random.uniform(2, 6)
        postings.append((
            random.choice(company_ids),
            title,
            random.choice(LOCATIONS),
            round(base, 1),
            round(base + spread, 1),
            ", ".join(skills),
            random.choice([0, 1]),
            random_date(180, 1),
        ))
    conn.executemany(
        """INSERT INTO job_postings
           (company_id, title, location, min_salary_lpa, max_salary_lpa, skills_required, remote, posted_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        postings,
    )
    posting_ids = [row[0] for row in conn.execute("SELECT id FROM job_postings")]

    # candidates
    candidates = []
    for _ in range(70):
        title, skills = random.choice(ROLES)
        years = round(random.uniform(0, 8), 1)
        salary = round(4 + years * random.uniform(1.2, 2.2), 1)
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        candidates.append((
            name, title, years, salary, random.choice(LOCATIONS), ", ".join(skills),
        ))
    conn.executemany(
        """INSERT INTO candidates
           (name, current_role, experience_years, current_salary_lpa, location, skills)
           VALUES (?, ?, ?, ?, ?, ?)""",
        candidates,
    )
    candidate_ids = [row[0] for row in conn.execute("SELECT id FROM candidates")]

    # applications
    statuses = ["applied", "applied", "interviewing", "interviewing", "offered", "rejected", "hired"]
    applications = []
    for _ in range(220):
        applications.append((
            random.choice(candidate_ids),
            random.choice(posting_ids),
            random_date(120, 0),
            random.choice(statuses),
        ))
    conn.executemany(
        """INSERT INTO applications (candidate_id, job_posting_id, applied_date, status)
           VALUES (?, ?, ?, ?)""",
        applications,
    )

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH}: {len(COMPANIES)} companies, {len(postings)} job postings, "
          f"{len(candidates)} candidates, {len(applications)} applications.")


if __name__ == "__main__":
    seed()
