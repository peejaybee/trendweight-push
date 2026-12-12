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

    for ts in timestamps:
        payload = {
            "weight": weights[ts],
            "fatRatio": bodyfats[ts] if ts in bodyfats else "null",
            "date": ts,
        }

        res = requests.put(f'{TRENDWEIGHT_API_URL}/{ts}',
                           headers=headers, json=payload)
        if res.status_code == 201 or res.status_code == 200:
            print(
                f"Successfully synced {payload['weight']} kg and body fat {payload['fatRatio'] * 100}% into TrendWeight from {ts}.")
        else:
            print(f"Failed entry: {res.text}")


if __name__ == "__main__":
    google_creds = get_google_health_credentials()
    recent_weights, recent_bodyfat = fetch_latest_measurements(google_creds)

    if recent_weights:
        push_to_trendweight(recent_weights, recent_bodyfat)
    else:
        print("No recent weight logs discovered in Google Health.")
