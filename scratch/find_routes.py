import re

with open("c:/vs_code/ang/app.py", "r", encoding="utf-8") as f:
    content = f.read()

lines = content.splitlines()
for i, line in enumerate(lines, 1):
    if "@app.route" in line:
        print(f"Line {i:4d}: {line}")
        # print next few lines until def
        for j in range(1, 5):
            if i + j - 1 < len(lines):
                next_line = lines[i + j - 1]
                if "def " in next_line:
                    print(f"          {next_line}")
                    break
