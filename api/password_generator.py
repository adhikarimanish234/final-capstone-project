import random
import string


def generate_password(length=16, use_upper=True, use_lower=True, use_digits=True, use_symbols=True):

    pools = []
    guaranteed = []

    if use_upper:
        pools.append(string.ascii_uppercase)
        guaranteed.append(random.choice(string.ascii_uppercase))

    if use_lower:
        pools.append(string.ascii_lowercase)
        guaranteed.append(random.choice(string.ascii_lowercase))

    if use_digits:
        pools.append(string.digits)
        guaranteed.append(random.choice(string.digits))

    if use_symbols:
        symbols = "!@#$%^&*()_+-=[]{};:,.?/|"
        pools.append(symbols)
        guaranteed.append(random.choice(symbols))

    if not pools:
        raise ValueError("At least one character type must be selected")

    all_chars = "".join(pools)

    if length < len(guaranteed):
        raise ValueError("Password length too short")

    remaining = [random.choice(all_chars) for _ in range(length - len(guaranteed))]

    password_chars = guaranteed + remaining
    random.shuffle(password_chars)

    return "".join(password_chars)