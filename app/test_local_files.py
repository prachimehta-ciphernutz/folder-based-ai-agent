from config.settings import settings
from app.tools.local_files import (
    list_files,
    get_file_info,
    read_file,
    search_files,
)


SAMPLE_FOLDER = settings.workspace_dir / "sample_project"


def main() -> None:
    print("\n-------- FOLDER SCAN --------")
    print("Sample folder:", SAMPLE_FOLDER)
    files = list_files(str(SAMPLE_FOLDER))
    for item in files:
        print(item)

    print("\n-------- FILE INFORMATION --------")
    info = get_file_info(str(SAMPLE_FOLDER / "main.py"))
    print(info)

    print("\n-------- FILE CONTENT --------")
    content = read_file(str(SAMPLE_FOLDER / "README.md"))
    print(content["content"])

    print("\n-------- SEARCH RESULTS --------")
    results = search_files(str(SAMPLE_FOLDER), "FastAPI")
    for result in results:
        print(result)

    print("\nPhase 2 local tools: OK")


if __name__ == "__main__":
    main()