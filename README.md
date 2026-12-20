# QueueFlow — Streamlit Edition

## Features preserved
- Customer registration with 10-digit phone validation and service selection
- Automatic queue token generation
- Personal tracking QR code and live status
- Admin login and dashboard
- Call next customer / complete current customer
- Live queue display and auto-refresh
- Entrance QR code download

## Run locally
```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Create a GitHub repository and upload `app.py`, `requirements.txt`, and this README.
2. Visit https://share.streamlit.io/ and deploy `app.py`.
3. In the app's Settings → Secrets, add:
```toml
PUBLIC_BASE_URL = "https://YOUR-APP-NAME.streamlit.app"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "choose-a-strong-password"
```
4. Reboot the app. Open Admin Portal, sign in, and download the entrance QR.

## Important data-storage note
This starter uses SQLite (`queue.db`) to stay compatible with your original project. Streamlit Community Cloud's local filesystem is not guaranteed to be durable across restarts/redeployments. For a real queue with important customer records, migrate the database to a persistent hosted database such as Supabase/Postgres before production. Do not put private customer data in a public GitHub repository.

## Security
Set a strong `ADMIN_PASSWORD` in Streamlit secrets. The default local demo credentials are `admin` / `change-this-password`; change them before sharing the app. Use HTTPS (the Streamlit Cloud URL provides HTTPS).
