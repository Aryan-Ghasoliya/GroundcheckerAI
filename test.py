import os

EXCLUDE = {".venv", "__pycache__", "vector_db"}

for root, dirs, files in os.walk("."):

    dirs[:] = [d for d in dirs if d not in EXCLUDE]

    level = root.count(os.sep)

    print("    " * level + os.path.basename(root) + "/")

    for file in files:
        print("    " * (level + 1) + file)