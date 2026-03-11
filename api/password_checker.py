import re


def check_password_strength(password: str):
    score = 0
    feedback = []

    if len(password) >= 8:
        score += 2
    else:
        feedback.append("Use at least 8 characters.")

    if len(password) >= 12:
        score += 1

    if re.search(r"[A-Z]", password):
        score += 1
    else:
        feedback.append("Add at least one uppercase letter.")

    if re.search(r"[a-z]", password):
        score += 1
    else:
        feedback.append("Add at least one lowercase letter.")

    if re.search(r"\d", password):
        score += 1
    else:
        feedback.append("Add at least one number.")

    if re.search(r"[!@#$%^&*()_\-+=\[{\]};:'\",<.>/?\\|`~]", password):
        score += 2
    else:
        feedback.append("Add at least one special character.")

    if re.search(r"(.)\1\1", password):
        score -= 1
        feedback.append("Avoid repeated characters.")

    if "password" in password.lower():
        score -= 2
        feedback.append("Do not use the word 'password'.")

    if score <= 2:
        strength = "Very Weak"
    elif score <= 4:
        strength = "Weak"
    elif score <= 6:
        strength = "Medium"
    elif score <= 7:
        strength = "Strong"
    else:
        strength = "Very Strong"

    return {
        "password": password,
        "score": max(score, 0),
        "strength": strength,
        "feedback": feedback
    }