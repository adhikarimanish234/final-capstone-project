import os
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from auth import (
    create_auth_token,
    generate_salt,
    master_password_exists,
    pbkdf2_hash_password,
    validate_auth_token,
    verify_password,
    logout_token,
)
from crypto_utils import decrypt_text, encrypt_text
from database import (
    delete_password,
    get_master_user,
    get_password,
    init_db,
    list_passwords,
    set_master_user,
    upsert_password,
)
from password_checker import check_password_strength
from password_generator import generate_password
from ml_password_model import predict_password_strength_ml

load_dotenv()

app = Flask(__name__)
CORS(app)

TOKEN_TTL_HOURS = int(os.getenv("TOKEN_TTL_HOURS", "12"))


def get_bearer_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return ""


def require_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        token = get_bearer_token()
        if not validate_auth_token(token):
            return jsonify({"error": "Unauthorized"}), 401
        return func(*args, **kwargs)
    return wrapper


# ---------- Website Pages ----------

@app.route("/")
def index_page():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")


@app.route("/vault-page")
def vault_page():
    return render_template("vault.html")


# ---------- API Routes ----------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"})


@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify({
        "project": "Final Capstone Password Manager",
        "status": "API running",
        "master_password_set": master_password_exists()
    })


@app.route("/set-master", methods=["POST"])
def set_master():
    data = request.get_json(force=True)
    master_password = data.get("master_password", "").strip()

    if not master_password:
        return jsonify({"error": "Master password is required"}), 400

    if master_password_exists():
        return jsonify({"error": "Master password already set"}), 400

    password_salt = generate_salt()
    encryption_salt = generate_salt()
    password_hash = pbkdf2_hash_password(master_password, password_salt)

    try:
        set_master_user(password_hash, password_salt, encryption_salt)
        return jsonify({"message": "Master password set successfully"})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(force=True)
    master_password = data.get("master_password", "").strip()

    user = get_master_user()
    if not user:
        return jsonify({"error": "Master password not initialized"}), 400

    if not verify_password(master_password, user["password_hash"], user["password_salt"]):
        return jsonify({"error": "Invalid master password"}), 401

    token, expires_at = create_auth_token(TOKEN_TTL_HOURS)

    return jsonify({
        "message": "Login successful",
        "token": token,
        "expires_at": expires_at
    })


@app.route("/logout", methods=["POST"])
@require_auth
def logout():
    token = get_bearer_token()
    logout_token(token)
    return jsonify({"message": "Logged out successfully"})


@app.route("/check-strength", methods=["POST"])
def strength():
    data = request.get_json(force=True)
    password = data.get("password", "")
    return jsonify(check_password_strength(password))


@app.route("/ml-check-strength", methods=["POST"])
def ml_strength():
    data = request.get_json(force=True)
    password = data.get("password", "")
    return jsonify(predict_password_strength_ml(password))


@app.route("/generate-password", methods=["POST"])
def generate():
    data = request.get_json(silent=True) or {}

    length = int(data.get("length", 16))
    use_upper = bool(data.get("use_upper", True))
    use_lower = bool(data.get("use_lower", True))
    use_digits = bool(data.get("use_digits", True))
    use_symbols = bool(data.get("use_symbols", True))

    try:
        password = generate_password(length, use_upper, use_lower, use_digits, use_symbols)
        return jsonify({"generated_password": password})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/save", methods=["POST"])
@require_auth
def save_password():
    data = request.get_json(force=True)

    website = data.get("website", "").strip().lower()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    notes = data.get("notes", "")
    master_password = data.get("master_password", "").strip()

    if not all([website, username, password, master_password]):
        return jsonify({
            "error": "website, username, password, and master_password are required"
        }), 400

    user = get_master_user()
    if not user:
        return jsonify({"error": "Master password not initialized"}), 400

    if not verify_password(master_password, user["password_hash"], user["password_salt"]):
        return jsonify({"error": "Invalid master password"}), 401

    encrypted = encrypt_text(password, master_password)
    upsert_password(website, username, encrypted, notes)

    return jsonify({"message": "Password saved successfully"})


@app.route("/get", methods=["GET"])
@require_auth
def get_saved_password():
    website = request.args.get("website", "").strip().lower()
    master_password = request.args.get("master_password", "").strip()

    if not website or not master_password:
        return jsonify({"error": "website and master_password are required"}), 400

    user = get_master_user()
    if not user:
        return jsonify({"error": "Master password not initialized"}), 400

    if not verify_password(master_password, user["password_hash"], user["password_salt"]):
        return jsonify({"error": "Invalid master password"}), 401

    rows = get_password(website)
    results = []

    for row in rows:
        try:
            plain_password = decrypt_text(row["password_encrypted"], master_password)
        except Exception:
            plain_password = "[Decryption Failed]"

        results.append({
            "website": row["website"],
            "username": row["username"],
            "password": plain_password,
            "notes": row["notes"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        })

    return jsonify({"items": results})


@app.route("/list", methods=["GET"])
@require_auth
def list_saved():
    rows = list_passwords()
    items = [
        {
            "id": row["id"],
            "website": row["website"],
            "username": row["username"],
            "notes": row["notes"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
        for row in rows
    ]
    return jsonify({"items": items})


@app.route("/delete", methods=["DELETE"])
@require_auth
def remove_saved_password():
    data = request.get_json(force=True)
    website = data.get("website", "").strip().lower()
    username = data.get("username", "").strip()

    if not website or not username:
        return jsonify({"error": "website and username are required"}), 400

    deleted = delete_password(website, username)

    if deleted == 0:
        return jsonify({"error": "No matching record found"}), 404

    return jsonify({"message": "Password deleted successfully"})


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5051, debug=False)