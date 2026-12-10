import os
import socket
import datetime
import threading
import time
from flask import Flask, request, render_template_string, redirect, url_for
import pymysql

app = Flask(__name__)
PROCESS_STARTED = time.time()  # changes every time Kubernetes restarts the container

# RDS Database Configuration
DB_CONFIG = {
    'user': os.environ.get('DB_USER', 'admin'),
    'password': os.environ.get('DB_PASSWORD', ''),  # injected from the Kubernetes secret
    'host': os.environ.get('DB_HOST', ''),
    'database': os.environ.get('DB_NAME', 'DEProjectDB'),
    'connect_timeout': 5
}

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

def init_db():
    """Initializes the database schema if it doesn't already exist."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                event_type VARCHAR(64) NOT NULL,
                details VARCHAR(255) NOT NULL,
                source_ip VARCHAR(45) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        # Insert a seed record if table is empty
        cursor.execute("SELECT COUNT(*) FROM audit_logs;")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO audit_logs (event_type, details, source_ip)
                VALUES ('SYSTEM_INIT', 'Baseline Cryptographic Deployment Verified (KMS CMK)', '127.0.0.1');
            """)
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[DB INIT ERROR] {e}")

# Modern Enterprise Security Operations Dashboard
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Automated Cloud Security · Live App</title>
    <style>
        :root {
            --bg: #080c17; --surface: #0e1424; --surface-2: #131b2e;
            --line: rgba(148,163,184,0.14); --line-2: rgba(148,163,184,0.24);
            --text: #e8edf6; --muted: #8a97ac; --faint: #5b677c;
            --accent: #6aa8ff; --ok: #34d399; --bad: #f87171; --warn: #fbbf24;
            --mono: ui-monospace, "SF Mono", Menlo, monospace;
        }
        * { box-sizing: border-box; }
        body { margin: 0; background: var(--bg); color: var(--text);
               font: 15px/1.5 -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif; -webkit-font-smoothing: antialiased; }
        body::before { content: ""; position: fixed; inset: 0; z-index: -1; pointer-events: none;
            background: radial-gradient(900px 500px at 85% -10%, rgba(106,168,255,0.09), transparent 60%),
                        radial-gradient(700px 400px at -10% 110%, rgba(52,211,153,0.06), transparent 60%); }
        .wrap { max-width: 1180px; margin: 0 auto; padding: 28px 32px 64px; }
        svg.i { width: 18px; height: 18px; stroke: currentColor; fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; flex: none; }
        .mono { font-family: var(--mono); font-size: 0.86em; }

        header { display: flex; justify-content: space-between; align-items: center; gap: 24px; margin-bottom: 22px; }
        .brand { display: flex; align-items: center; gap: 14px; }
        .mark { width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center; color: var(--accent);
                background: linear-gradient(145deg, rgba(106,168,255,0.22), rgba(52,211,153,0.14)); border: 1px solid var(--line-2); }
        .mark svg { width: 22px; height: 22px; }
        h1 { margin: 0; font-size: 1.32rem; font-weight: 700; letter-spacing: -0.015em; }
        .sub { color: var(--muted); font-size: 0.86rem; margin-top: 2px; }
        .who { text-align: right; color: var(--muted); font-size: 0.84rem; line-height: 1.6; }
        .who b { color: var(--text); font-weight: 600; }

        .live { display: flex; justify-content: space-between; align-items: center; gap: 20px; background: var(--surface); border: 1px solid var(--line);
                border-radius: 16px; padding: 16px 20px; margin-bottom: 18px; }
        .live .l { display: flex; align-items: center; gap: 14px; min-width: 0; }
        .pulse { width: 10px; height: 10px; border-radius: 50%; background: var(--ok); flex: none; box-shadow: 0 0 0 0 rgba(52,211,153,0.6); animation: pulse 2s infinite; }
        @keyframes pulse { 70% { box-shadow: 0 0 0 9px rgba(52,211,153,0); } 100% { box-shadow: 0 0 0 0 rgba(52,211,153,0); } }
        .live .k { font-size: 0.74rem; font-weight: 600; color: var(--muted); }
        .live .pod { font-family: var(--mono); font-size: 1rem; font-weight: 600; }
        .live .r { display: flex; align-items: center; gap: 16px; color: var(--muted); font-size: 0.84rem; }
        .btn-crash { display: inline-flex; align-items: center; gap: 8px; background: rgba(248,113,113,0.12); color: #fecaca; border: 0; border-radius: 10px;
                     box-shadow: inset 0 0 0 1px rgba(248,113,113,0.45); padding: 10px 15px; font: inherit; font-weight: 650; font-size: 0.88rem; cursor: pointer; }
        .btn-crash:hover { background: rgba(248,113,113,0.2); }

        .notice { display: flex; gap: 14px; align-items: center; border-radius: 14px; padding: 14px 18px; margin-bottom: 18px; font-size: 0.9rem; }
        .notice .ic { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; flex: none; }
        .notice b { font-weight: 650; }
        .notice .d { color: var(--muted); font-size: 0.84rem; }
        .n-ok { background: rgba(52,211,153,0.07); border: 1px solid rgba(52,211,153,0.35); }
        .n-ok .ic { background: rgba(52,211,153,0.14); color: var(--ok); }
        .n-warn { background: rgba(251,191,36,0.07); border: 1px solid rgba(251,191,36,0.35); }
        .n-warn .ic { background: rgba(251,191,36,0.14); color: var(--warn); }

        .tiers { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 18px; }
        .tier { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 18px 20px; }
        .tier .top { display: flex; justify-content: space-between; align-items: center; }
        .tier .no { font-size: 0.72rem; font-weight: 700; letter-spacing: 0.07em; color: var(--faint); text-transform: uppercase; }
        .tag { display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px; border-radius: 999px; font-size: 0.72rem; font-weight: 700; color: var(--ok); background: rgba(52,211,153,0.1); }
        .tag::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
        .tier .t { display: flex; align-items: center; gap: 10px; font-size: 1.02rem; font-weight: 700; margin-top: 12px; }
        .tier .t .ic { width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center; background: var(--surface-2); border: 1px solid var(--line-2); color: var(--accent); }
        .tier ul { list-style: none; padding: 0; margin: 12px 0 0; display: grid; gap: 6px; }
        .tier li { display: flex; gap: 8px; color: var(--muted); font-size: 0.84rem; }
        .tier li::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: var(--faint); margin-top: 8px; flex: none; }

        .grid { display: grid; grid-template-columns: 360px 1fr; gap: 14px; }
        .card { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 22px; }
        .eyebrow { font-size: 0.72rem; font-weight: 700; letter-spacing: 0.08em; color: var(--accent); text-transform: uppercase; }
        h2 { margin: 3px 0 4px; font-size: 1.08rem; font-weight: 700; }
        .lead { margin: 0 0 16px; color: var(--muted); font-size: 0.86rem; }
        label { display: block; font-size: 0.76rem; font-weight: 600; color: var(--muted); margin: 0 0 6px; }
        select, input[type=text] { width: 100%; background: var(--surface-2); color: var(--text); border: 1px solid var(--line-2); border-radius: 10px;
                                   padding: 11px 12px; font: inherit; font-size: 0.9rem; margin-bottom: 14px; outline: none; }
        select:focus, input[type=text]:focus { border-color: var(--accent); box-shadow: 0 0 0 3px rgba(106,168,255,0.15); }
        .btn { width: 100%; display: inline-flex; justify-content: center; align-items: center; gap: 9px; background: var(--accent); color: #06122a; border: 0;
               border-radius: 10px; padding: 12px 16px; font: inherit; font-weight: 700; font-size: 0.92rem; cursor: pointer; }
        .btn:hover { background: #82b6ff; }
        .hint { color: var(--faint); font-size: 0.76rem; margin-top: 10px; }

        table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
        th { text-align: left; font-size: 0.7rem; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase; color: var(--faint); padding: 8px 10px; border-bottom: 1px solid var(--line); }
        td { padding: 11px 10px; border-bottom: 1px solid var(--line); vertical-align: middle; }
        tbody tr:last-child td { border-bottom: 0; }
        tbody tr:first-child td { animation: hl 2.4s ease; }
        @keyframes hl { from { background: rgba(106,168,255,0.12); } to { background: transparent; } }
        td.num, td.ts { font-family: var(--mono); font-size: 0.78rem; color: var(--faint); white-space: nowrap; }
        .ev { display: inline-block; font-family: var(--mono); font-size: 0.72rem; font-weight: 600; padding: 3px 8px; border-radius: 6px;
              background: rgba(106,168,255,0.1); color: #bcd5ff; white-space: nowrap; }
        .ev.CHAOS_EVENT { background: rgba(248,113,113,0.12); color: #fecaca; }
        .ev.SYSTEM_INIT { background: rgba(148,163,184,0.1); color: var(--muted); }
        .foot { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-top: 14px; padding-top: 14px; border-top: 1px solid var(--line); color: var(--faint); font-size: 0.78rem; }
        .foot b { color: var(--muted); font-weight: 600; }
        .err { background: rgba(248,113,113,0.08); border: 1px solid rgba(248,113,113,0.35); color: #fecaca; padding: 14px 16px; border-radius: 12px; font-size: 0.86rem; }
    </style>
</head>
<body>
<svg width="0" height="0" style="position:absolute">
    <symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/></symbol>
    <symbol id="i-box" viewBox="0 0 24 24"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/></symbol>
    <symbol id="i-db" viewBox="0 0 24 24"><ellipse cx="12" cy="5.5" rx="7" ry="2.5"/><path d="M5 5.5v13c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5v-13M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5"/></symbol>
    <symbol id="i-bolt" viewBox="0 0 24 24"><path d="M13 3L5 13h6l-1 8 8-10h-6z"/></symbol>
    <symbol id="i-lock" viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></symbol>
    <symbol id="i-heart" viewBox="0 0 24 24"><path d="M3 12h4l2-5 4 10 2-5h6"/></symbol>
    <symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
</svg>
<div class="wrap">
    <header>
        <div class="brand">
            <div class="mark"><svg class="i"><use href="#i-shield"/></svg></div>
            <div>
                <h1>Automated Cloud Security</h1>
                <div class="sub">Live application &middot; running on AWS {{ 'Amazon EKS' if runtime_label == 'EKS Pod' else 'EC2 Auto Scaling' }} &middot; us-east-1</div>
            </div>
        </div>
        <div class="who">
            <b>977-401 Digital Engineering Project II</b><br>
            Aye Min Khant (6630613023)
        </div>
    </header>

    <section class="live">
        <div class="l">
            <span class="pulse"></span>
            <div>
                <div class="k">This page was served by {{ runtime_label }}</div>
                <div class="pod">{{ hostname }}</div>
            </div>
        </div>
        <div class="r">
            <span>{{ fleet_label }} &middot; private subnets</span>
            <form action="/simulate-crash" method="POST" style="margin:0">
                <button type="submit" class="btn-crash" title="Crashes this pod on purpose to show Kubernetes self-healing"><svg class="i"><use href="#i-bolt"/></svg>Simulate crash</button>
            </form>
        </div>
    </section>

    {% if crashed %}
        {% if crash_state == 'restarted' %}
        <div class="notice n-ok">
            <div class="ic"><svg class="i"><use href="#i-heart"/></svg></div>
            <div><b>Back online &mdash; <span class="mono">{{ crashed }}</span> crashed and Kubernetes restarted it</b>
                <div class="d">This page was served by the <b>new</b> process inside the same pod, started {{ restart_seconds }} s after the crash. Kubernetes keeps the pod name and replaces the dead container. The crash is recorded in the audit log below.</div></div>
        </div>
        {% elif crash_state == 'dying' %}
        <div class="notice n-warn">
            <div class="ic"><svg class="i"><use href="#i-clock"/></svg></div>
            <div><b>Crash triggered on <span class="mono">{{ crashed }}</span></b>
                <div class="d">This pod is shutting down right now. Refresh in a few seconds.</div></div>
        </div>
        {% else %}
        <div class="notice n-ok">
            <div class="ic"><svg class="i"><use href="#i-heart"/></svg></div>
            <div><b>Still online &mdash; <span class="mono">{{ crashed }}</span> crashed, <span class="mono">{{ hostname }}</span> took over</b>
                <div class="d">The second copy of the app answered this request while Kubernetes restarts the crashed one. The crash is recorded in the audit log below.</div></div>
        </div>
        {% endif %}
    {% endif %}

    <section class="tiers">
        <div class="tier">
            <div class="top"><span class="no">Tier 1 &middot; Public edge</span><span class="tag">Firewall on</span></div>
            <div class="t"><span class="ic"><svg class="i"><use href="#i-shield"/></svg></span>Load balancer + AWS WAF</div>
            <ul>
                <li>Only public entry point, across 2 availability zones</li>
                <li>Blocks SQL injection and cross-site scripting</li>
                <li>Rate limit: 100 requests / 5 min per IP</li>
            </ul>
        </div>
        <div class="tier">
            <div class="top"><span class="no">Tier 2 &middot; Private app</span><span class="tag">{{ tier2_badge }}</span></div>
            <div class="t"><span class="ic"><svg class="i"><use href="#i-box"/></svg></span>{{ tier2_title }}</div>
            <ul>
                {% for line in tier2_points %}<li>{{ line }}</li>{% endfor %}
            </ul>
        </div>
        <div class="tier">
            <div class="top"><span class="no">Tier 3 &middot; Data</span><span class="tag">Encrypted</span></div>
            <div class="t"><span class="ic"><svg class="i"><use href="#i-db"/></svg></span>RDS MySQL 8.4</div>
            <ul>
                <li>Own subnets with no route to the internet</li>
                <li>AES-256 encryption with an AWS KMS key</li>
                <li>Key rotates automatically every year</li>
            </ul>
        </div>
    </section>

    <section class="grid">
        <div class="card">
            <div class="eyebrow">Write test</div>
            <h2>Add an audit event</h2>
            <p class="lead">Saves a row through the private network into the encrypted database.</p>
            <form action="/add-event" method="POST">
                <label for="event_type">Event type</label>
                <select name="event_type" id="event_type">
                    <option value="USER_LOGIN">User access check</option>
                    <option value="PERIMETER_CHECK">Firewall rule check</option>
                    <option value="DATA_PERSISTENCE">Encryption audit</option>
                    <option value="COMPLIANCE_SCAN">Compliance scan</option>
                </select>
                <label for="details">Details</label>
                <input type="text" name="details" id="details" placeholder="e.g. Final defense live demo" required>
                <button type="submit" class="btn"><svg class="i"><use href="#i-lock"/></svg>Save securely</button>
            </form>
            <div class="hint">Uses a parameterized query, so input is never executed as SQL.</div>
        </div>

        <div class="card">
            <div class="eyebrow">Tier 3 &middot; live data</div>
            <h2>Audit log</h2>
            <p class="lead">Latest 10 rows read from the encrypted RDS database.</p>
            {% if db_error %}
                <div class="err"><b>Database not reachable yet.</b> {{ db_error }}</div>
            {% else %}
            <table>
                <thead><tr><th>#</th><th>Event</th><th>Details</th><th>Source IP</th><th>Time (UTC)</th></tr></thead>
                <tbody>
                {% for row in records %}
                    <tr>
                        <td class="num">{{ row[0] }}</td>
                        <td><span class="ev {{ row[1] }}">{{ row[1] }}</span></td>
                        <td>{{ row[2] }}</td>
                        <td class="num">{{ 'system' if row[3] == '127.0.0.1' else row[3] }}</td>
                        <td class="ts">{{ row[4] }}</td>
                    </tr>
                {% endfor %}
                </tbody>
            </table>
            {% endif %}
            <div class="foot">
                <span>Database <b class="mono">{{ db_host }}</b></span>
                <span>Storage <b>AES-256 &middot; KMS customer-managed key</b></span>
            </div>
        </div>
    </section>
</div>
</body>
</html>
"""

@app.route('/')
def index():
    init_db()
    hostname = socket.gethostname()
    records = []
    db_error = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, event_type, details, source_ip, created_at FROM audit_logs ORDER BY id DESC LIMIT 10;")
        records = cursor.fetchall()
        conn.close()
    except Exception as e:
        db_error = str(e)

    is_eks = bool(os.environ.get('KUBERNETES_SERVICE_HOST'))
    crashed = request.args.get('crashed', '')[:80]
    crash_state, restart_seconds = '', None
    if crashed:
        try:
            crash_at = float(request.args.get('at', '0'))
        except ValueError:
            crash_at = 0.0
        if crashed != hostname:
            crash_state = 'other'
        elif crash_at and PROCESS_STARTED > crash_at:
            crash_state = 'restarted'
            restart_seconds = round(PROCESS_STARTED - crash_at, 1)
        else:
            crash_state = 'dying'
    return render_template_string(
        HTML_TEMPLATE,
        hostname=hostname,
        crashed=crashed,
        crash_state=crash_state,
        restart_seconds=restart_seconds,
        records=records,
        db_error=db_error,
        db_host=DB_CONFIG['host'],
        runtime_label='EKS Pod' if is_eks else 'Compute Node',
        fleet_label='2 replicas on Amazon EKS' if is_eks else 'Multi-AZ Auto Scaling group',
        tier2_badge='Self-healing' if is_eks else 'Isolated',
        tier2_title='Amazon EKS containers' if is_eks else 'Auto Scaling compute',
        tier2_points=(
            ['No public IP addresses', 'Non-root containers, zero-trust network policy', 'Crashed pods restart automatically']
            if is_eks else
            ['No public IP addresses', 'Private subnets in 2 availability zones', 'Unhealthy servers replaced automatically']
        ),
    )

@app.route('/add-event', methods=['POST'])
def add_event():
    event_type = request.form.get('event_type', 'GENERAL_EVENT')
    details = request.form.get('details', '')
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Secure Parameterized Query
        cursor.execute(
            "INSERT INTO audit_logs (event_type, details, source_ip) VALUES (%s, %s, %s);",
            (event_type, details, client_ip)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[INSERT ERROR] {e}")

    return redirect(url_for('index'))

@app.route('/simulate-crash', methods=['POST'])
def simulate_crash():
    hostname = socket.gethostname()
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO audit_logs (event_type, details, source_ip) VALUES (%s, %s, %s);",
            ('CHAOS_EVENT', f'Simulated crash on {hostname} (auto-healing triggered)', client_ip)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[CHAOS LOG ERROR] {e}")

    print(f"[CHAOS] Triggering intentional exit on {hostname} for self-healing verification...")
    threading.Timer(0.3, lambda: os._exit(1)).start()
    return redirect(url_for('index', crashed=hostname, at=round(time.time(), 2)))

@app.after_request
def no_cache(resp):
    # always show the live state, never a cached copy of the page
    resp.headers['Cache-Control'] = 'no-store'
    return resp

@app.route('/health')
def health():
    return "OK", 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
