from flask import Flask, request, send_from_directory, render_template_string, session, redirect
import os
import datetime
import socket

app = Flask(__name__)
app.secret_key = os.urandom(24)
UPLOAD_FOLDER = "transfers"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ACCESS_LOG = []
SESSION_PASSWORD = input("Set a password for this session: ")

LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>WiFi Transfer - Login</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', sans-serif;
            background: #0f0f0f;
            color: #fff;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .card {
            background: #1a1a1a;
            border: 1px solid #2a2a2a;
            border-radius: 16px;
            padding: 40px;
            width: 100%;
            max-width: 380px;
        }
        h1 { font-size: 22px; margin-bottom: 8px; }
        p { color: #666; font-size: 14px; margin-bottom: 30px; }
        input {
            width: 100%;
            padding: 14px;
            background: #222;
            border: 1px solid #333;
            border-radius: 10px;
            color: #fff;
            font-size: 15px;
            margin-bottom: 16px;
            outline: none;
        }
        input:focus { border-color: #555; }
        button {
            width: 100%;
            padding: 14px;
            background: #fff;
            color: #000;
            border: none;
            border-radius: 10px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
        }
        .error {
            color: #ff4444;
            font-size: 13px;
            margin-bottom: 16px;
            text-align: center;
        }
    </style>
</head>
<body>
<div class="card">
    <h1>⚡ WiFi Transfer</h1>
    <p>Enter session password to continue</p>
    {% if error %}
    <div class="error">Wrong password. Try again.</div>
    {% endif %}
    <form method="POST" action="/login">
        <input type="password" name="password" placeholder="Password" autofocus>
        <button type="submit">Enter</button>
    </form>
</div>
</body>
</html>
"""

MAIN_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>WiFi Transfer</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', sans-serif;
            background: #0f0f0f;
            color: #ffffff;
            min-height: 100vh;
            padding: 40px 20px;
        }
        .container { max-width: 650px; margin: 0 auto; }
        h1 { font-size: 28px; font-weight: 700; margin-bottom: 8px; }
        .subtitle { color: #888; font-size: 14px; margin-bottom: 40px; }
        .card {
            background: #1a1a1a;
            border: 1px solid #2a2a2a;
            border-radius: 16px;
            padding: 30px;
            margin-bottom: 24px;
        }
        .card h2 {
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 20px;
            color: #aaa;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .drop-zone {
            border: 2px dashed #333;
            border-radius: 12px;
            padding: 40px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s;
            margin-bottom: 16px;
        }
        .drop-zone:hover, .drop-zone.dragover { border-color: #555; background: #222; }
        .drop-zone p { color: #666; font-size: 14px; margin-top: 8px; }
        .drop-zone .icon { font-size: 40px; }
        #file-list { margin-bottom: 16px; font-size: 13px; color: #888; }
        .file-item {
            padding: 8px 12px;
            background: #222;
            border-radius: 8px;
            margin-bottom: 6px;
            display: flex;
            justify-content: space-between;
        }
        button {
            width: 100%;
            padding: 14px;
            background: #ffffff;
            color: #000000;
            border: none;
            border-radius: 10px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
        }
        button:disabled { opacity: 0.4; cursor: not-allowed; }
        .progress-bar {
            width: 100%;
            height: 6px;
            background: #2a2a2a;
            border-radius: 3px;
            margin-top: 16px;
            display: none;
        }
        .progress-fill {
            height: 100%;
            background: #fff;
            border-radius: 3px;
            width: 0%;
            transition: width 0.3s;
        }
        .status { text-align: center; font-size: 13px; color: #888; margin-top: 10px; }
        .files-list { list-style: none; }
        .files-list li {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 0;
            border-bottom: 1px solid #222;
        }
        .files-list li:last-child { border-bottom: none; }
        .files-list a { color: #fff; text-decoration: none; font-size: 14px; flex: 1; }
        .download-btn {
            width: auto;
            padding: 6px 14px;
            font-size: 12px;
            background: #2a2a2a;
            color: #fff;
            border-radius: 6px;
            margin-left: 10px;
        }
        .empty { color: #555; font-size: 14px; text-align: center; padding: 20px 0; }
        .log-entry {
            padding: 10px 12px;
            background: #222;
            border-radius: 8px;
            margin-bottom: 8px;
            font-size: 12px;
            color: #888;
        }
        .log-entry span { color: #fff; }
        .logout {
            width: auto;
            padding: 8px 16px;
            font-size: 13px;
            background: #2a2a2a;
            color: #fff;
            border-radius: 8px;
            float: right;
            margin-top: -45px;
        }
    </style>
</head>
<body>
<div class="container">
    <h1>⚡ WiFi Transfer</h1>
    <p class="subtitle">Fast local file sharing — no internet needed</p>
    <a href="/logout"><button class="logout">Logout</button></a>

    <div class="card">
        <h2>Send Files</h2>
        <div class="drop-zone" id="dropZone">
            <div class="icon">📁</div>
            <p>Drop files here or click to select</p>
        </div>
        <div id="file-list"></div>
        <button id="uploadBtn" disabled>Upload Files</button>
        <div class="progress-bar" id="progressBar">
            <div class="progress-fill" id="progressFill"></div>
        </div>
        <div class="status" id="status"></div>
    </div>

    <div class="card">
        <h2>Files</h2>
        {% if files %}
        <ul class="files-list">
            {% for file in files %}
            <li>
                <a href="/download/{{ file }}">{{ file }}</a>
                <a href="/download/{{ file }}" class="download-btn" download>↓</a>
            </li>
            {% endfor %}
        </ul>
        {% else %}
        <p class="empty">No files yet.</p>
        {% endif %}
    </div>

    <div class="card">
        <h2>Connected Devices</h2>
        {% if logs %}
        {% for log in logs %}
        <div class="log-entry">
            🖥️ <span>{{ log.ip }}</span> — {{ log.device }} — {{ log.time }}
        </div>
        {% endfor %}
        {% else %}
        <p class="empty">No connections logged yet.</p>
        {% endif %}
    </div>
</div>

<input type="file" id="fileInput" multiple style="display:none">
<script>
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const fileList = document.getElementById('file-list');
    const uploadBtn = document.getElementById('uploadBtn');
    const progressBar = document.getElementById('progressBar');
    const progressFill = document.getElementById('progressFill');
    const status = document.getElementById('status');
    let selectedFiles = [];

    dropZone.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', () => handleFiles(fileInput.files));
    dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.classList.add('dragover'); });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        handleFiles(e.dataTransfer.files);
    });

    function handleFiles(files) {
        selectedFiles = Array.from(files);
        fileList.innerHTML = selectedFiles.map(f =>
            `<div class="file-item"><span>${f.name}</span><span>${(f.size/1024/1024).toFixed(2)} MB</span></div>`
        ).join('');
        uploadBtn.disabled = false;
    }

    uploadBtn.addEventListener('click', async () => {
        if (!selectedFiles.length) return;
        const formData = new FormData();
        selectedFiles.forEach(f => formData.append('files', f));
        progressBar.style.display = 'block';
        uploadBtn.disabled = true;
        status.textContent = 'Uploading...';
        const xhr = new XMLHttpRequest();
        xhr.upload.addEventListener('progress', (e) => {
            if (e.lengthComputable) {
                const pct = (e.loaded / e.total * 100).toFixed(0);
                progressFill.style.width = pct + '%';
                status.textContent = `Uploading... ${pct}%`;
            }
        });
        xhr.addEventListener('load', () => {
            status.textContent = 'Done!';
            setTimeout(() => location.reload(), 1000);
        });
        xhr.open('POST', '/upload');
        xhr.send(formData);
    });
</script>
</body>
</html>
"""

def log_device(request):
    ip = request.remote_addr
    device = request.headers.get('User-Agent', 'Unknown')[:60]
    time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {"ip": ip, "device": device, "time": time}
    if not any(l['ip'] == ip for l in ACCESS_LOG):
        ACCESS_LOG.append(entry)

@app.route("/")
def index():
    if not session.get("authenticated"):
        return redirect("/login")
    log_device(request)
    files = os.listdir(UPLOAD_FOLDER)
    return render_template_string(MAIN_HTML, files=files, logs=ACCESS_LOG)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == SESSION_PASSWORD:
            session["authenticated"] = True
            return redirect("/")
        return render_template_string(LOGIN_HTML, error=True)
    return render_template_string(LOGIN_HTML, error=False)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/upload", methods=["POST"])
def upload():
    if not session.get("authenticated"):
        return redirect("/login")
    files = request.files.getlist("files")
    for file in files:
        file.save(os.path.join(UPLOAD_FOLDER, file.filename))
    return "OK"

@app.route("/download/<filename>")
def download(filename):
    if not session.get("authenticated"):
        return redirect("/login")
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

if __name__ == "__main__":
    hostname = socket.gethostname()
    ip = socket.gethostbyname(hostname)
    print(f"\nServer running at http://{ip}:5000")
    print("Share this address with devices on same WiFi\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
