"""Fetch today's software-dev postings from the Remotive API and save the raw JSON."""
import datetime
import json
import pathlib

import requests

API_URL = "https://remotive.com/api/remote-jobs"
RAW_DIR = pathlib.Path(__file__).parent / "raw"


def fetch(category="software-dev"):
    resp = requests.get(API_URL, params={"category": category}, timeout=30)
    resp.raise_for_status()
    return resp.json()["jobs"]


def save(jobs, day=None):
    RAW_DIR.mkdir(exist_ok=True)
    path = RAW_DIR / f"{day or datetime.date.today().isoformat()}.json"
    path.write_text(json.dumps(jobs, indent=1))
    return path


if __name__ == "__main__":
    jobs = fetch()
    print(f"Saved {len(jobs)} jobs to {save(jobs)}")
