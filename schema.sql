CREATE TABLE IF NOT EXISTS jobs (
    id          BIGINT PRIMARY KEY,
    title       TEXT NOT NULL,
    company     TEXT NOT NULL,
    location    TEXT,
    category    TEXT,
    salary_min  INTEGER,
    salary_max  INTEGER,
    url         TEXT,
    posted_at   TIMESTAMPTZ,
    fetched_on  DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS skills (
    id    SERIAL PRIMARY KEY,
    name  TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS job_skills (
    job_id    BIGINT REFERENCES jobs(id) ON DELETE CASCADE,
    skill_id  INTEGER REFERENCES skills(id),
    PRIMARY KEY (job_id, skill_id)
);

CREATE INDEX IF NOT EXISTS jobs_posted_at_idx ON jobs (posted_at);
CREATE INDEX IF NOT EXISTS job_skills_skill_idx ON job_skills (skill_id);
