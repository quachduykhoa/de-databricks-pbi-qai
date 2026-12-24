import os
import requests
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

# Bảng phân quyền giả lập ở phía Server (Không tin dữ liệu do trình duyệt gửi!)
USER_PERMISSIONS = {
    "manager_a": {"username": "manager.a@example.com", "roles": ["Dynamic_Shop_RLS"]},
    "manager_ab": {"username": "manager.ab@example.com", "roles": ["Dynamic_Shop_RLS"]},
}

def get_entra_token():
    url = f"https://login.microsoftonline.com/{os.getenv('TENANT_ID')}/oauth2/v2.0/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": os.getenv("CLIENT_ID"),
        "client_secret": os.getenv("CLIENT_SECRET"),
        "scope": "https://analysis.windows.net/powerbi/api/.default",
    }
    resp = requests.post(url, data=data, timeout=15)
    resp.raise_for_status()
    return resp.json()["access_token"]

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/embed-config")
def embed_config():
    user_key = request.args.get("user", "manager_a")
    if user_key not in USER_PERMISSIONS:
        return jsonify({"error": "Unauthorized user"}), 403

    identity = USER_PERMISSIONS[user_key]
    report_id = os.getenv("REPORT_ID", "demo-report-id")
    workspace_id = os.getenv("WORKSPACE_ID", "demo-ws-id")

    # Chế độ mô phỏng khi chưa có Capacity/Tenant trả phí
    if os.getenv("USE_MOCK_EMBED", "true").lower() == "true":
        return jsonify({
            "mode": "MOCK",
            "reportId": report_id,
            "embedUrl": "https://playground.powerbi.com/sampleReportEmbed",
            "embedToken": "MOCK_EMBED_TOKEN_SIGNED_BY_BACKEND",
            "appliedIdentity": identity,
        })

    # Chế độ chạy THẬT với Power BI REST API
    aad_token = get_entra_token()
    headers = {"Authorization": f"Bearer {aad_token}", "Content-Type": "application/json"}
    gen_url = f"https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}/reports/{report_id}/GenerateToken"
    payload = {
        "accessLevel": "View",
        "identities": [{
            "username": identity["username"],
            "roles": identity["roles"],
            "datasets": [os.getenv("DATASET_ID")],
        }],
    }
    r = requests.post(gen_url, headers=headers, json=payload, timeout=15)
    r.raise_for_status()
    return jsonify({
        "mode": "REAL",
        "reportId": report_id,
        "embedUrl": f"https://app.powerbi.com/reportEmbed?reportId={report_id}&groupId={workspace_id}",
        "embedToken": r.json()["token"],
        "appliedIdentity": identity,
    })

if __name__ == "__main__":
    app.run(port=5000, debug=True)
