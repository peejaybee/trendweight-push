## 🚀 Getting Started & Installation

Follow these steps to set up the local runtime environment, securely configure your API credentials, and run the pipeline script.

### Prerequisites
* **Python 3.10** or higher installed on your system.
* A completed Google Cloud Project with your `client_secret.json` downloaded (see the setup guide above).

### Step 1: Clone & Navigate to Project Root
Open your terminal or command prompt and change into your project workspace:
```bash
cd E:\Development\trendweight-sync
```

### Step 2: Create a Virtual Environment (Recommended)
Isolate your project dependencies by spinning up a clean virtual environment:

* **Windows:**
  ```bash
  python -m venv venv
  .\venv\Scripts\activate
  ```
* **macOS / Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### Step 3: Install Required Dependencies
Install the required libraries:
```bash
pip install -r requirements.txt
```

### Step 4: Securely Configure Environment Variables

- Create a .env file
- Copy the contents of .env_example into .env
- Edit .env and add your TRENDWEIGHT_API_KEY
- Add your client_secret.json to the project directory

## 🏃 Run the Synchronization Pipeline

Ensure your `client_secret.json` is sitting cleanly in the project directory, then execute the script:
```bash
python sync.py
```

* **First-Run Behavior:** A web page will automatically pop open. Log into your Google Account, click **Advanced**, click **Go to TrendWeight Sync (unsafe)**, and approve the data permissions.
* **Subsequent Runs:** The script will automatically read from the newly generated `token.json` file and execute invisibly in the background without prompting you again.
