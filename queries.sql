-- Top 10 skills by number of postings
SELECT s.name, COUNT(*) AS postings
FROM job_skills js
JOIN skills s ON s.id = js.skill_id
GROUP BY s.name
ORDER BY postings DESC
LIMIT 10;

-- Average advertised salary midpoint by skill (only postings that list a salary)
SELECT s.name,
       COUNT(*) AS postings_with_salary,
       ROUND(AVG((j.salary_min + j.salary_max) / 2.0)) AS avg_salary
FROM jobs j
JOIN job_skills js ON js.job_id = j.id
JOIN skills s ON s.id = js.skill_id
WHERE j.salary_min IS NOT NULL
GROUP BY s.name
HAVING COUNT(*) >= 3
ORDER BY avg_salary DESC;

-- Week-over-week change in postings per skill
WITH weekly AS (
    SELECT s.name, DATE_TRUNC('week', j.posted_at) AS week, COUNT(*) AS postings
    FROM jobs j
    JOIN job_skills js ON js.job_id = j.id
    JOIN skills s ON s.id = js.skill_id
    GROUP BY s.name, week
)
SELECT name, week, postings,
       postings - LAG(postings) OVER (PARTITION BY name ORDER BY week) AS change_vs_last_week
FROM weekly
ORDER BY name, week;

-- Companies posting the most junior roles
SELECT company, COUNT(*) AS junior_postings
FROM jobs
WHERE title ILIKE '%junior%' OR title ILIKE '%entry%' OR title ILIKE '%intern%'
GROUP BY company
ORDER BY junior_postings DESC
LIMIT 10;
