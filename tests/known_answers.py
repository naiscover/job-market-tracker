"""Answers for market_jobs.json, worked out by hand from the 20 postings.

Don't copy these from query output: they are what the queries get checked against.
"""

TOTAL_JOBS = 20

# Postings in the weeks starting Nov 2, 9, 16 and 23, 2026 (Mondays). Zeros matter.
WEEKLY_POSTINGS = {
    "Python": [1, 2, 2, 3],  # rising
    "SQL": [2, 2, 1, 2],
    "Java": [3, 2, 1, 0],    # falling to nothing
    "AWS": [1, 1, 2, 1],
    "React": [0, 1, 1, 2],
    "Go": [1, 0, 2, 0],      # has an empty week in the middle
    "Docker": [1, 0, 0, 1],
    "C#": [0, 0, 0, 1],
    "C++": [0, 0, 0, 1],
}

TOP_SKILLS = {"Python": 8, "SQL": 7, "Java": 6, "AWS": 5, "React": 4, "Go": 3, "Docker": 2, "C#": 1, "C++": 1}

# skill: (postings that list a salary, average midpoint). Needs at least 3, so Go and Docker (2 each) are left out.
SALARY_BY_SKILL = {
    "AWS": (4, 145000),
    "Java": (3, 120000),
    "Python": (5, 110000),
    "React": (3, 100000),
    "SQL": (5, 94000),
}

# search_jobs filters and the ids they should find, newest first.
SEARCHES = [
    ({"keyword": "junior"}, [2016, 2001]),
    ({"keyword": "O'Brien"}, [2017, 2004]),          # company names count, and the quote is harmless
    ({"keyword": "100%"}, [2019]),                   # % is a normal character, not a wildcard
    ({"keyword": "%"}, [2019]),
    ({"keyword": "_"}, []),
    ({"keyword": "'; DROP TABLE jobs; --"}, []),
    ({"location": "canada"}, [2019, 2016, 2011, 2010, 2007, 2006, 2004, 2001]),
    ({"skill": "python", "location": "Canada"}, [2016, 2011, 2007, 2006, 2001]),
    ({"posted_since": "2026-11-23"}, [2020, 2019, 2018, 2017, 2016]),
    ({"posted_since": "2026-11-16", "posted_before": "2026-11-23"}, [2015, 2014, 2013, 2012, 2011]),
    ({"posted_since": "2026-11-23", "posted_before": "2026-11-16"}, []),
    ({"skill": "Rust"}, []),
]
