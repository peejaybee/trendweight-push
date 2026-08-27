## ⚙️ Google Cloud Project Setup

To connect this script to your fitness data, you must register a project in the Google Cloud Console and generate OAuth 2.0 security credentials. Follow these steps exactly:

### Milestone 1: Create a Google Cloud Project
1. Open the [Google Cloud Console](https://google.com).
2. In the top-left navigation bar, click the project dropdown selection menu and click **New Project**.
3. Set your **Project Name** (e.g., `trendweight-sync`) and click **Create**.
4. Wait for the notification banner to confirm creation, then ensure your new project is selected in the top-left dropdown.

### Milestone 2: Enable the Google Health API
1. Using the top search bar in the console, search for **Google Health API**.
2. Click on the API from the marketplace results list.
3. Click the blue **Enable** button.

### Milestone 3: Configure the OAuth Consent Screen
Because this script accesses personal health metrics, Google requires you to configure user data visibility parameters:
1. In the left-hand sidebar, navigate to **APIs & Services** > **OAuth consent screen**.
2. Select **External** as the User Type and click **Create**.
3. Fill out the mandatory **App information** fields:
   * **App name:** `TrendWeight Sync`
   * **User support email:** Select your primary Google email address.
   * **Developer contact information:** Enter your email address again.
4. Click **Save and Continue**.
5. Advance past the **Scopes** page without modifying anything by clicking **Save and Continue** (scopes are handled programmatically in the script).
6. Under the **Test users** section, click **+ ADD USERS**.
7. Enter the **exact Google email address** tied to your Google Health/Fitbit profile. *Failure to do this will result in an account authorization block.*
8. Click **Save** and finish the workflow.

### Milestone 4: Generate OAuth 2.0 Credentials
1. In the left-hand sidebar, click on **APIs & Services** > **Credentials**.
2. Click **+ CREATE CREDENTIALS** at the top of the dashboard and select **OAuth client ID**.
3. Set the **Application type** dropdown menu to **Desktop app**.
4. In the **Name** field, label it `TrendWeight Desktop Sync`.
5. Click **Create**. A confirmation popup will display your client credentials.
6. Click **Download JSON** on the confirmation modal.
7. Rename the downloaded file to exactly `client_secret.json` and move it into the root directory of your project folder alongside `sync.py`.

---

⚠️ **Important First-Run Security Note:** The very first time you execute `sync.py`, a browser window will automatically launch asking you to grant data access. Because your application is in a local developer "Testing" status, Google will display a warning screen stating *"Google hasn't verified this app"*. Click **Advanced** at the bottom of the screen, followed by **Go to TrendWeight Sync (unsafe)** to safely cache your local user token (`token.json`).
