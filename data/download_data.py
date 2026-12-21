import json
import time
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor, as_completed

# Base URL for the StatsBomb open-data repository.
BASE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
# Directory where the downloaded StatsBomb data will be stored.
OUTPUT = Path("statsbomb_2015_16")

# Maps each league name to its StatsBomb competition ID.
LEAGUES = {"Premier League": 2,"Bundesliga": 9, "La Liga": 11,"Serie A": 12, "Ligue 1": 7,}

# StatsBomb season ID for the 2015/2016 season.
SEASON_ID = 27


# Download one URL, validate the response as JSON, and save it to disk.
def download(url, destination):
    # Create the destination folder if it and its parents do not exist yet.
    destination.parent.mkdir(parents=True, exist_ok=True)

    for attempt in range(3):
        try:
            # Open the URL with a 60-second timeout and keep the connection while reading.
            with urlopen(url, timeout=60) as response:
                # Read the complete response body as bytes.
                data = response.read()
            # Verify that the response contains valid JSON.
            json.loads(data)
            # Save the original response bytes to the destination file.
            destination.write_bytes(data)
            return True

        except Exception as error:
            # If this is the final attempt, print an error and report failure.
            if attempt == 2:
                print(f"FAILED: {url} — {error}")
                return False
            # Wait longer after each failed attempt: 2, then 4 seconds.
            time.sleep(2 * (attempt + 1))


# List of event and lineup URL/destination pairs to download.
jobs = []
# Stores the number of matches found for each league.
match_counts = {}

# Download the match list for each league in the LEAGUES mapping.
for league_name, competition_id in LEAGUES.items():
    # Build the URL for this league and season.
    matches_url = f"{BASE_URL}/matches/{competition_id}/{SEASON_ID}.json"
    # Build the local path where this match list will be saved.
    matches_file = OUTPUT / "matches" / str(competition_id) / f"{SEASON_ID}.json"

    # Stop processing this league if its match list cannot be downloaded.
    if not download(matches_url, matches_file):
        print(f"Could not download match list: {league_name}")
        continue

    # Read and parse the saved match list as UTF-8 JSON.
    matches = json.loads(matches_file.read_text(encoding="utf-8"))
    # Remember how many matches belong to this league.
    match_counts[league_name] = len(matches)

    # Add event and lineup download jobs for every match.
    for match in matches:
        # Read the unique match ID from each match record.
        match_id = match["match_id"]

        # Create one job for the event file and one job for the lineup file.
        for folder in ("events", "lineups"):
            # Build the remote URL for this data type and match.
            url = f"{BASE_URL}/{folder}/{match_id}.json"
            # Build the corresponding local destination path.
            destination = OUTPUT / folder / f"{match_id}.json"
            # Queue the URL/destination pair for concurrent downloading.
            jobs.append((url, destination))

# Print a heading for the per-league match counts.
print("\nAvailable matches:")
# Print each league name and the number of matches found.
for league, count in match_counts.items():
    print(f"  {league}: {count}")

# Report how many event and lineup files will be downloaded.
print(f"\nDownloading {len(jobs)} files...")

# Initialize the counter for downloads that failed after all retries.
failed = 0

# Create a thread pool that processes up to five downloads at a time.
with ThreadPoolExecutor(max_workers=5) as executor:
    # Submit every download job and map each future back to its URL.
    futures = {
        executor.submit(download, url, path): url
        for url, path in jobs
    }

    # Process completed downloads in completion order and count failures.
    for completed, future in enumerate(as_completed(futures), start=1):
        # Each future result is True on success and False on final failure.
        if not future.result():
            failed += 1

        # Print progress every 100 files or at the final file.
        if completed % 100 == 0 or completed == len(jobs):
            print(f"  {completed}/{len(jobs)} files processed")

# Calculate the total size of every file under the output directory.
total_bytes = sum(
    file.stat().st_size for file in OUTPUT.rglob("*") if file.is_file()
)

# Resolve and print the absolute location of the output directory.
print(f"\nSaved to: {OUTPUT.resolve()}")
# Convert the byte count to megabytes and print it.
print(f"Size on disk: {total_bytes / (1024 ** 2):.1f} MB")
# Print the number of files that could not be downloaded.
print(f"Failed files: {failed}")