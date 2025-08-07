import os
import re

def read_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f"\n\n# {path}\n" + f.read()
    except Exception as e:
        return f"# Could not read {path}: {e}"

def find_imports(content: str) -> list:
    imports = re.findall(r"(?:from\s+|import\s+)([\w./]+)", content)
    return list(set(imports))

def collect_context_files(path: str) -> str:
    base = os.path.dirname(path)
    content = read_file(path)

    # Find imports in same project folder (basic)
    imported = find_imports(content)
    for imp in imported:
        imp_path = imp.replace(".", "/")
        full_path_tsx = os.path.join(base, imp_path + ".tsx")
        full_path_ts = os.path.join(base, imp_path + ".ts")

        if os.path.exists(full_path_tsx):
            content += read_file(full_path_tsx)
        elif os.path.exists(full_path_ts):
            content += read_file(full_path_ts)

    return content
