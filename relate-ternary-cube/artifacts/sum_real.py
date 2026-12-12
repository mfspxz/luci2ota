def run(text):
    text = text.strip()
    return sum(int(p) for p in text.split(",")) if text else 0
