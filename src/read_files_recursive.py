import os
from typing import List

def read_files_recursively(root_dir: str, extensions: List[str] = [".ts", ".tsx", ".js", ".jsx", ".py"]) -> dict:
    file_contents = {}
    for root, _, files in os.walk(root_dir):
        for file in files:
            if any(file.endswith(ext) for ext in extensions):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        file_contents[filepath] = f.read()
                except Exception as e:
                    print(f"Failed to read {filepath}: {e}")
    return file_contents

if __name__ == "__main__":
    import json
    repo_path = input("Enter path to your repo: ")
    files = read_files_recursively(repo_path)
    with open("file_context.json", "w", encoding="utf-8") as f:
        json.dump(files, f, indent=2)
    print(f"Saved context of {len(files)} files to file_context.json")