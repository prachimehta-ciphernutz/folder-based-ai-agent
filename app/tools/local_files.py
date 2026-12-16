from pathlib import Path

IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".DS_Store",
}

def list_files(folder_path: str) -> list:
    """
    Scan a folder and return all files and directories.
    """
    root = Path(folder_path).expanduser().resolve()

    if not root.exists():
        raise FileNotFoundError(f"Folder not found: {root}")

    if not root.is_dir():
        raise NotADirectoryError(f"Not a folder: {root}")

    results = []

    for path in root.rglob("*"):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue

        if path.is_file() or path.is_dir():
            results.append({
                "name": path.name,
                "path": str(path),
                "type": "directory" if path.is_dir() else "file",
                "extension": path.suffix if path.is_file() else None
            })

    return results

def get_file_info(file_path: str) -> dict:
    """
    Return basic information about a file.
    """
    path = Path(file_path).expanduser().resolve()

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise ValueError(f"Not a file: {path}")

    return {
        "name": path.name,
        "path": str(path),
        "extension": path.suffix,
        "size_bytes": path.stat().st_size,
        "size_kb": round(path.stat().st_size / 1024, 2)
    }

SUPPORTED_EXTENSIONS = {
    ".py", ".md", ".txt", ".json",
    ".yaml", ".yml", ".toml", ".csv",
    ".html", ".css", ".js", ".ts",
    ".sql", ".env.example"
}

MAX_FILE_SIZE = 1_000_000       # 1 MB

def read_file(file_path: str) -> dict:
    """
    Read supported text files.
    """

    path = Path(file_path).expanduser().resolve()

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {path.suffix}")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File is too large to read.")

    content = path.read_text(encoding="utf-8")

    return {
        "name": path.name,
        "path": str(path),
        "content": content,
        "characters": len(content)
    }

def search_files(folder_path: str, keyword: str) -> list:
    """
    Search for a keyword inside supported files.
    """

    if not keyword.strip():
        raise ValueError("Search keyword cannot be empty.")

    files = list_files(folder_path)
    results = []

    for item in files:
        if item["type"] != "file":
            continue

        if item["extension"] not in SUPPORTED_EXTENSIONS:
            continue

        try:
            file_data = read_file(item["path"])
            content = file_data["content"]

            matching_lines = []

            for line_number, line in enumerate(
                content.splitlines(), start=1
            ):
                if keyword.lower() in line.lower():
                    matching_lines.append({
                        "line_number": line_number,
                        "text": line.strip()
                    })

            if matching_lines:
                results.append({
                    "file": item["name"],
                    "path": item["path"],
                    "matches": matching_lines
                })

        except (OSError, UnicodeError, ValueError):
            continue

    return results