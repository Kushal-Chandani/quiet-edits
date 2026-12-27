"""Check the source lists, then check every downloaded file against its hash.

Run:  python -m quiet_edits.verify
"""

import sys

from quiet_edits.sources import (
    DATA, RAW, files_to_check, find_problems, load_lists, sha256_of,
)


def check_files(files, folder):
    """Return {file name: "OK", "MISSING" or "CHANGED"}."""
    results = {}
    for name, row in files.items():
        path = folder / name
        if not path.exists():
            results[name] = "MISSING"
        elif sha256_of(path) == row["sha256"]:
            results[name] = "OK"
        else:
            results[name] = "CHANGED"
    return results


def main(data=DATA, raw=RAW):
    try:
        lists = load_lists(data)
    except (OSError, ValueError) as error:
        print(f"LIST PROBLEM  {error}")
        return 1

    problems = find_problems(lists)
    for problem in problems:
        print(f"LIST PROBLEM  {problem}")

    results = check_files(files_to_check(lists), raw)
    for name, result in results.items():
        print(f"{result:<8} {name}")

    good = sum(result == "OK" for result in results.values())
    print(f"\n{good} of {len(results)} files match. {len(problems)} list problems.")
    if "MISSING" in results.values():
        print("To download missing files, run: python -m quiet_edits.fetch")
    return 0 if good == len(results) and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
