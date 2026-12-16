import os
import requests
from google.oauth2.credentials import Credentials
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from datetime import datetime
from zoneinfo import ZoneInfo

# 1. API Configuration Constants
MY_TZ = ZoneInfo('US/Central')
SCOPES = ['https://www.googleapis.com/auth/googlehealth.health_metrics_and_measurements.readonly']
# FIXED: Set exact API ingestion endpoint
TRENDWEIGHT_API_URL = "https://trendweight.com/api/v1/measurements/manual"
TRENDWEIGHT_API_KEY = os.environ.get("TRENDWEIGHT_API_KEY")
TRENDWEIGHT_BATCH_LIMIT = 1000


def get_google_health_credentials():
    """Manages Google OAuth2 tokens,
    refreshing or requesting new ones as needed."""
    creds = None
    try:
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    except Exception:
        pass

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except RefreshError:
                creds = None

        if not creds or not creds.valid:
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secret.json', SCOPES)
            # Added prompt='consent' to force 
            # clean authorization if scopes shift
            creds = flow.run_local_server(port=0, prompt='consent')

        with open('token.json', 'w') as token_file:
            token_file.write(creds.to_json())

    return creds


def fetch_latest_measurements(creds):
    """Queries the Google Health API for the most recent weight samples."""

    # FIXED: Replaced the old root string with the absolute complete path
    google_health_weight_endpoint = "https://health.googleapis.com/v4/users/me/dataTypes/weight/dataPoints"
    google_health_bodyfat_endpoint = "https://health.googleapis.com/v4/users/me/dataTypes/body-fat/dataPoints"

    headers = {
        "Authorization": f"Bearer {creds.token}",
        "Accept": "application/json"
    }

    query_parameters = {
        "pageSize": 5
    }

    print("\n--- Pipeline Diagnostics ---")
    print(f"Target URL String: {google_health_weight_endpoint}")

    weight_response = requests.get(
        url=google_health_weight_endpoint,
        headers=headers,
        params=query_parameters
    )

    bodyfat_response = requests.get(
        url=google_health_bodyfat_endpoint,
        headers=headers,
        params=query_parameters
    )

    weight_response.raise_for_status()
    bodyfat_response.raise_for_status()

    weight_data_points = weight_response.json().get('dataPoints', [])
    bodyfat_data_points = bodyfat_response.json().get('dataPoints', [])
    return weight_data_points, bodyfat_data_points


def push_to_trendweight(weight_entries, bodyfat_entries=None):
    """Formats and sends the weight timeline into TrendWeight."""
    headers = {
        "Authorization": f"Bearer {TRENDWEIGHT_API_KEY}",
        "Content-Type": "application/json"
    }
    weights = {}
    bodyfats = {}
    timestamps = set()

    for entry in weight_entries:
        # Structure the payload format based on TrendWeight API requirements
        weight = entry['weight']['weightGrams'] / 1000
        timestamp = datetime.fromisoformat(
            entry['weight']['sampleTime']['physicalTime'])
        local_time = timestamp.astimezone(MY_TZ)
        timestring = local_time.strftime('%Y-%m-%d')
        timestamps.add(timestring)
        weights[timestring] = weight

    if bodyfat_entries:
        for entry in bodyfat_entries:
            bodyfat = entry['bodyFat']['percentage'] / 100
            timestamp = datetime.fromisoformat(
                entry['bodyFat']['sampleTime']['physicalTime'])
            local_time = timestamp.astimezone(MY_TZ)
            timestring = local_time.strftime('%Y-%m-%d')
            bodyfats[timestring] = bodyfat

    entries = []
    for ts in sorted(timestamps):
        weight = weights[ts]
        if not (0 < weight < 700):
            print(f"Skipping invalid weight ({weight} kg) for {ts}.")
            continue

        fat_ratio = bodyfats.get(ts)
        if fat_ratio is not None and not (0 < fat_ratio < 1):
            print(
                f"Ignoring out-of-range body fat ({fat_ratio * 100:g}%) for {ts}.")
            fat_ratio = None

        entries.append({
            "date": ts,
            "weight": weight,
            "fatRatio": fat_ratio,
        })

    failed_response = None
    for i in range(0, len(entries), TRENDWEIGHT_BATCH_LIMIT):
        batch = entries[i:i + TRENDWEIGHT_BATCH_LIMIT]
        res = requests.post(TRENDWEIGHT_API_URL,
                            headers=headers, json=batch, timeout=30)
        if res.status_code in (200, 201):
            for entry in batch:
                fat_str = (
                    f" and body fat {round(entry['fatRatio'] * 100, 2):g}%"
                    if entry['fatRatio'] is not None
                    else ""
                )
                print(
                    f"Successfully synced {entry['weight']} kg{fat_str} into TrendWeight from {entry['date']}.")
        else:
            failed_response = res
            batch_range = f"{batch[0]['date']}..{batch[-1]['date']}"
            try:
                error_body = res.json()
            except ValueError:
                error_body = None

            if isinstance(error_body, dict):
                print(
                    f"Batch update failed ({res.status_code}) for {batch_range}: {error_body.get('error', error_body)}")
                for item_err in error_body.get("errors") or []:
                    idx = item_err.get("index")
                    date_str = (
                        batch[idx]["date"]
                        if isinstance(idx, int) and 0 <= idx < len(batch)
                        else f"index {idx}"
                    )
                    print(f"  - {date_str}: {item_err.get('error')}")
            else:
                print(
                    f"Batch update failed ({res.status_code}) for {batch_range}: {res.text[:500]}")

            if res.status_code in (401, 403):
                break

    if failed_response is not None:
        failed_response.raise_for_status()


if __name__ == "__main__":
    google_creds = get_google_health_credentials()
    recent_weights, recent_bodyfat = fetch_latest_measurements(google_creds)

    if recent_weights:
        push_to_trendweight(recent_weights, recent_bodyfat)
    else:
        print("No recent weight logs discovered in Google Health.")
