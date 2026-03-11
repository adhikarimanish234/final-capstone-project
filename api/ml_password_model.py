import re
import joblib
from pathlib import Path

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

MODEL_PATH = Path(__file__).parent / "password_strength_model.pkl"


def extract_features(password: str):
    length = len(password)
    upper = sum(1 for c in password if c.isupper())
    lower = sum(1 for c in password if c.islower())
    digits = sum(1 for c in password if c.isdigit())
    symbols = sum(1 for c in password if not c.isalnum())
    repeated = 1 if re.search(r"(.)\1\1", password) else 0
    has_common = 1 if "password" in password.lower() else 0

    return [length, upper, lower, digits, symbols, repeated, has_common]


def build_training_data():
    passwords = [
        "12345", "password", "abc123", "qwerty", "111111",
        "Password1", "Hello123", "MyPass2024", "Admin123",
        "Strong@123", "MySecure#2026", "Vault!Pass88", "XyZ@9281",
        "weakpass", "pass", "abcd", "Qwerty12", "NiceDay22",
        "Ultra$Strong99", "Secure#Vault123", "P@ssw0rd", "AAA111",
        "simple123", "Complex!Pass456", "Super#Secure2026"
    ]

    labels = [
        "Weak", "Weak", "Weak", "Weak", "Weak",
        "Medium", "Medium", "Medium", "Medium",
        "Strong", "Strong", "Strong", "Strong",
        "Weak", "Weak", "Weak", "Medium", "Medium",
        "Strong", "Strong", "Medium", "Weak",
        "Weak", "Strong", "Strong"
    ]

    X = [extract_features(p) for p in passwords]
    y = labels
    return X, y


def train_model():
    X, y = build_training_data()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    joblib.dump(model, MODEL_PATH)
    return acc


def load_model():
    if not MODEL_PATH.exists():
        train_model()
    return joblib.load(MODEL_PATH)


def predict_password_strength_ml(password: str):
    model = load_model()
    features = [extract_features(password)]
    prediction = model.predict(features)[0]

    probabilities = model.predict_proba(features)[0]
    classes = model.classes_

    confidence = {
        cls: round(float(prob), 3)
        for cls, prob in zip(classes, probabilities)
    }

    return {
        "password": password,
        "predicted_strength": prediction,
        "confidence": confidence
    }


if __name__ == "__main__":
    accuracy = train_model()
    print(f"Model trained successfully. Accuracy: {accuracy:.2f}")