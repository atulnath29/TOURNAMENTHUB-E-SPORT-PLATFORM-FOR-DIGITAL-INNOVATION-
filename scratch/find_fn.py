with open("c:/vs_code/ang/app.py", "r", encoding="utf-8") as f:
    for i, line in enumerate(f, 1):
        if "recalculate_leaderboard" in line:
            print(f"Line {i}: {line.strip()}")
