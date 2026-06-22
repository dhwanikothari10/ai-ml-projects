-- Synthetic hiring-pipeline database. Lets you demo natural-language
-- queries that actually require joins (candidates <-> applications <->
-- job postings <-> companies), not just a single flat table.

CREATE TABLE companies (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    industry TEXT NOT NULL,
    location TEXT NOT NULL,
    size TEXT NOT NULL  -- 'startup', 'mid-size', 'enterprise'
);

CREATE TABLE job_postings (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    title TEXT NOT NULL,
    location TEXT NOT NULL,
    min_salary_lpa REAL NOT NULL,   -- lakhs per annum
    max_salary_lpa REAL NOT NULL,
    skills_required TEXT NOT NULL,  -- comma-separated
    remote INTEGER NOT NULL,        -- 0 or 1
    posted_date TEXT NOT NULL       -- ISO date
);

CREATE TABLE candidates (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    current_role TEXT NOT NULL,
    experience_years REAL NOT NULL,
    current_salary_lpa REAL NOT NULL,
    location TEXT NOT NULL,
    skills TEXT NOT NULL
);

CREATE TABLE applications (
    id INTEGER PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id),
    job_posting_id INTEGER NOT NULL REFERENCES job_postings(id),
    applied_date TEXT NOT NULL,     -- ISO date
    status TEXT NOT NULL            -- 'applied', 'interviewing', 'offered', 'rejected', 'hired'
);
