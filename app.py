import os, io, sqlite3, hashlib, hmac
from urllib.parse import urlencode
import streamlit as st
import qrcode
from streamlit_autorefresh import st_autorefresh

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("QUEUEFLOW_DB_PATH", os.path.join(APP_DIR, "queue.db"))
SERVICES = ["General Enquiry", "Payment", "Customer Support"]

def setting(name, default=""):
    try:
        return st.secrets.get(name, os.environ.get(name, default))
    except Exception:
        return os.environ.get(name, default)

PUBLIC_BASE_URL = setting("PUBLIC_BASE_URL", "https://2kzmz5j4euq7nmixwgd7h2.streamlit.app").rstrip("/")
ADMIN_USERNAME = setting("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = setting("ADMIN_PASSWORD", "1234")

st.set_page_config(page_title="QueueFlow | Smart Queue", page_icon="🟣", layout="wide")

def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token INTEGER UNIQUE,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            service TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Waiting',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")

def all_customers():
    with db() as con:
        return con.execute("SELECT * FROM customers ORDER BY id DESC").fetchall()

def get_customer(token):
    with db() as con:
        return con.execute("SELECT * FROM customers WHERE token=?", (int(token),)).fetchone()

def get_waiting():
    with db() as con:
        return con.execute("SELECT * FROM customers WHERE status='Waiting' ORDER BY id").fetchall()

def get_serving():
    with db() as con:
        return con.execute("SELECT * FROM customers WHERE status='Serving' ORDER BY id LIMIT 1").fetchone()

def get_stats():
    with db() as con:
        r = con.execute("""SELECT COUNT(*) total,
            SUM(status='Waiting') waiting, SUM(status='Serving') serving,
            SUM(status='Completed') completed FROM customers""").fetchone()
    return {k: (r[k] or 0) for k in ("total","waiting","serving","completed")}

def public_url(page, **params):
    if not PUBLIC_BASE_URL:
        return ""
    return f"{PUBLIC_BASE_URL}/?{urlencode({'page': page, **params})}"

def qr_bytes(url):
    img = qrcode.make(url)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()

def go(page, **params):
    st.query_params.clear()
    st.query_params["page"] = page
    for k, v in params.items():
        st.query_params[k] = str(v)
    st.rerun()

def css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@600;700;800&display=swap');
    .stApp {background:#f5f6fb;color:#17243a;font-family:'DM Sans',sans-serif}
    [data-testid="stHeader"]{background:rgba(245,246,251,.9)}
    .block-container{max-width:1180px;padding-top:1.4rem;padding-bottom:3rem}
    .brand{font:800 1.45rem Manrope;color:#17243a;margin-bottom:1.4rem}
    .brand span{color:#6955df}
    .eyebrow{color:#6b5ce7;font-size:.75rem;font-weight:800;letter-spacing:.18em}
    .hero,.panel,.stat{background:white;border:1px solid #e8eaf1;border-radius:20px;padding:1.5rem;box-shadow:0 5px 24px rgba(27,39,70,.035)}
    .hero h1{font:800 clamp(2.4rem,6vw,4.2rem) Manrope;line-height:1.08;margin:.6rem 0}
    .hero h1 span{color:#6b5ce7}
    .muted{color:#7b8495}
    .stat strong{font:800 2rem Manrope;display:block;margin-top:.4rem}
    .stButton>button{border-radius:12px;border:0;background:linear-gradient(100deg,#7356e8,#477de7);color:white;font-weight:700;min-height:2.8rem}
    .stButton>button:hover{color:white;border:0;filter:brightness(.96)}
    .token{font:800 3.4rem Manrope;color:#6955df;text-align:center}
    div[data-testid="stMetric"]{background:white;border:1px solid #e8eaf1;border-radius:16px;padding:1rem}
    </style>
    """, unsafe_allow_html=True)

def header():
    st.markdown('<div class="brand">◉ Queue<span>Flow</span></div>', unsafe_allow_html=True)
    c1,c2,c3,c4 = st.columns(4)
    with c1:
        if st.button("Home", use_container_width=True): go("home")
    with c2:
        if st.button("Get Token", use_container_width=True): go("customer")
    with c3:
        if st.button("Live Queue", use_container_width=True): go("display")
    with c4:
        if st.button("Admin Portal", use_container_width=True): go("admin")
    st.divider()

def page_home():
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">✦ SMART QUEUE MANAGEMENT</div>
      <h1>Less waiting.<br><span>More living.</span></h1>
      <p class="muted">A smarter way to manage queues. Scan a QR code, book your token online and follow your turn in real time.</p>
      <p>✦ Fast booking　 ·　 Live status　 ·　 Easy service</p>
    </div>""", unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        if st.button("Get your token →", use_container_width=True): go("customer")
    with b:
        if st.button("View live queue", use_container_width=True): go("display")

    # Entrance QR is also displayed on the home page for easy customer access.
    st.divider()
    st.markdown(
        '<div class="eyebrow">QUICK CUSTOMER ACCESS</div>'
        '<h2>Scan to get your token</h2>'
        '<p class="muted">Scan this QR code with your phone camera to open customer registration.</p>',
        unsafe_allow_html=True
    )
    entrance_url = public_url("customer")
    if entrance_url:
        qr_col, info_col = st.columns([1, 2], vertical_alignment="center")
        with qr_col:
            st.image(
                qr_bytes(entrance_url),
                width=240,
                caption="QueueFlow customer registration"
            )
        with info_col:
            st.write("Open the registration page directly or scan the QR code.")
            st.code(entrance_url)
            st.download_button(
                "Download entrance QR code",
                data=qr_bytes(entrance_url),
                file_name="QueueFlow-Home-Entrance-QR.png",
                mime="image/png",
                use_container_width=True
            )
    else:
        st.info(
            "To display the entrance QR code, set PUBLIC_BASE_URL to your "
            "deployed Streamlit app URL in Streamlit Cloud → Manage app → Settings → Secrets."
        )

def page_customer():
    st.markdown('<div class="panel"><div class="eyebrow">CUSTOMER REGISTRATION</div><h2>Get your queue token</h2><p class="muted">Enter your details below. Your token will be generated instantly.</p></div>', unsafe_allow_html=True)
    with st.form("registration", clear_on_submit=True):
        name=st.text_input("Full name", max_chars=80)
        phone=st.text_input("Mobile number", max_chars=10, placeholder="10-digit mobile number")
        service=st.selectbox("Select a service", SERVICES)
        submitted=st.form_submit_button("Generate my token →", use_container_width=True)
    if submitted:
        name=name.strip(); phone=phone.strip()
        if not name or not phone.isdigit() or len(phone)!=10:
            st.error("Enter your name and a valid 10-digit mobile number.")
        else:
            with db() as con:
                cur=con.execute("INSERT INTO customers(name,phone,service) VALUES(?,?,?)",(name,phone,service))
                token=100+cur.lastrowid
                con.execute("UPDATE customers SET token=? WHERE id=?",(token,cur.lastrowid))
            go("token", token=token)

def page_token(token):
    customer=get_customer(token)
    if not customer:
        st.error("Token not found."); return
    st.success("Registration complete — your token is ready!")
    st.markdown(f'<div class="panel"><div class="eyebrow">YOUR TOKEN NUMBER</div><div class="token">#{customer["token"]}</div><h3 style="text-align:center">{customer["name"]}</h3><p style="text-align:center">Service: {customer["service"]} · Status: {customer["status"]}</p></div>', unsafe_allow_html=True)
    url=public_url("track",token=token)
    if url:
        st.image(qr_bytes(url), width=220, caption="Scan anytime to check your live queue status")
        st.code(url)
        st.download_button("Download personal tracking QR",qr_bytes(url),file_name=f"QueueFlow-Token-{token}.png",mime="image/png")
    else:
        st.warning("Set PUBLIC_BASE_URL in deployment secrets to enable QR codes for other phones.")
    if st.button("Track my token"): go("track",token=token)

def page_track(token):
    customer=get_customer(token)
    if not customer:
        st.error("Token not found."); return
    waiting=get_waiting()
    ahead=sum(1 for c in waiting if c["id"]<customer["id"])
    st_autorefresh(interval=8000,key=f"track_refresh_{token}")
    st.markdown('<div class="eyebrow">LIVE TOKEN TRACKING</div>',unsafe_allow_html=True)
    st.title(f"Token #{customer['token']}")
    st.subheader(customer["name"]+" · "+customer["service"])
    st.markdown(f'<div class="panel"><div class="eyebrow">CURRENT STATUS</div><h1>{customer["status"]}</h1></div>',unsafe_allow_html=True)
    if customer["status"]=="Waiting": st.info(f"{ahead} customer(s) ahead of you.")
    elif customer["status"]=="Serving": st.success("It's your turn. Please proceed.")
    else: st.success("Your service is complete.")

def page_display():
    st_autorefresh(interval=5000,key="display_refresh")
    serving=get_serving(); waiting=get_waiting()
    st.markdown('<div class="eyebrow">QUEUEFLOW · LIVE DISPLAY</div>',unsafe_allow_html=True)
    st.title("Queue status")
    if serving:
        st.markdown(f'<div class="panel"><div class="eyebrow">NOW SERVING</div><div class="token">#{serving["token"]}</div><h2 style="text-align:center">{serving["name"]}</h2><p style="text-align:center">{serving["service"]}</p></div>',unsafe_allow_html=True)
    else: st.info("Waiting for next customer.")
    st.subheader(f"Waiting tokens ({len(waiting)})")
    if waiting:
        cols=st.columns(min(4,len(waiting)))
        for i,c in enumerate(waiting):
            with cols[i%len(cols)]:
                st.metric(c["name"],f"#{c['token']}",c["service"])
    else: st.success("No customers waiting. You're all caught up!")
def page_admin():
    if not st.session_state.get("admin_ok"):
        st.markdown('<div class="eyebrow">CONTROL CENTER</div><h2>Admin sign in</h2>',unsafe_allow_html=True)
        with st.form("admin_login"):
            username=st.text_input("Username")
            password=st.text_input("Password",type="password")
            ok=st.form_submit_button("Sign in",use_container_width=True)
        if ok:
            if hmac.compare_digest(username,ADMIN_USERNAME) and hmac.compare_digest(password,ADMIN_PASSWORD):
                st.session_state.admin_ok=True; st.rerun()
            else: st.error("Incorrect username or password.")
        return
    st_autorefresh(interval=5000,key="admin_refresh")
    st.markdown('<div class="eyebrow">OVERVIEW</div>',unsafe_allow_html=True)
    st.title("Queue dashboard")
    if st.button("Log out"):
        st.session_state.admin_ok=False; st.rerun()
    s=get_stats()
    metrics=st.columns(4)
    for col,label,key in zip(metrics,["Total customers","Waiting","Now serving","Completed"],["total","waiting","serving","completed"]):
        col.metric(label,s[key])
    serving=get_serving()
    st.markdown('<div class="eyebrow">QUEUE CONTROL</div>',unsafe_allow_html=True)
    if serving:
        st.info(f"Now serving: #{serving['token']} — {serving['name']} ({serving['service']})")
        if st.button("✓ Complete customer",use_container_width=True):
            # Commit the database update before rerunning the Streamlit page.
            with db() as con:
                con.execute(
                    "UPDATE customers SET status='Completed' WHERE id=?",
                    (serving["id"],)
                )
            st.success("Customer completed.")
            st.rerun()
    else: st.info("No customer is being served right now.")
    if st.button("Call next token →",use_container_width=True):
        message = ""
        called = False

        # Use the same configured database as registration and the dashboard.
        # Exit the 'with' block first so SQLite commits before st.rerun().
        with db() as con:
            current = con.execute(
                "SELECT id FROM customers WHERE status='Serving' LIMIT 1"
            ).fetchone()

            if current:
                message = "Complete the current customer first."
            else:
                nxt = con.execute(
                    "SELECT id FROM customers WHERE status='Waiting' ORDER BY id LIMIT 1"
                ).fetchone()

                if nxt:
                    con.execute(
                        "UPDATE customers SET status='Serving' WHERE id=?",
                        (nxt["id"],)
                    )
                    message = "Next token called successfully."
                    called = True
                else:
                    message = "No customers are waiting."

        if called:
            st.success(message)
            st.rerun()
        else:
            st.warning(message)
    st.divider()
    st.markdown('<div class="eyebrow">CUSTOMER SELF-SERVICE</div><h3>Entrance QR code</h3>',unsafe_allow_html=True)
    entrance=public_url("customer")
    if entrance:
        st.image(qr_bytes(entrance),width=240)
        st.code(entrance)
        st.download_button("Download entrance QR ↓",qr_bytes(entrance),file_name="QueueFlow-Entrance-QR.png",mime="image/png")
    else:
        st.warning("Set PUBLIC_BASE_URL to your deployed app URL in Streamlit secrets before downloading the entrance QR.")
    st.divider()
    st.subheader("Recent registrations")
    rows=all_customers()
    if rows:
        st.dataframe([dict(r) for r in rows],use_container_width=True,hide_index=True)
    else: st.caption("No registrations yet.")

def main():
    init_db(); css(); header()
    page=st.query_params.get("page","home")
    if page=="customer": page_customer()
    elif page=="token": page_token(st.query_params.get("token","0"))
    elif page=="track": page_track(st.query_params.get("token","0"))
    elif page=="display": page_display()
    elif page=="admin": page_admin()
    else: page_home()

if __name__=="__main__":
    main()
