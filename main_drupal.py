import os
from datetime import datetime
import getpass
import re


current_path = os.getcwd()

# ---------- Configuration (defaults set for your paths) ----------
ROOT_PATH = r"C:\Users\Bndoni\Downloads\web103_finalproject-main\web103_finalproject-main"

OUTPUT_DIR = os.path.join(current_path, "output")
UNREADABLE_DIR = os.path.join(current_path, "unreadable_output")

repo_name = os.path.basename(ROOT_PATH)

# Directories to ignore by *name* (exact match)
IGNORE_DIR_NAMES = {
    ".git",
    "node_modules",
    ".venv",
    ".idea",
    ".vscode",
    "__pycache__",

    # Drupal heavy / third-party
    "vendor",
    "core",
    "libraries",
}

# Files to ignore by exact filename
IGNORE_FILE_NAMES = {
    ".gitignore",
    "desktop.ini",
}

# Files to ignore by extension
IGNORE_FILE_EXTENSIONS = {
    ".log", ".tmp", ".bak", ".swp",
    ".sql", ".sqlite",
    ".gz", ".zip", ".tar", ".7z",
    ".pem", ".key", ".crt", ".p12", 
    ".png", ".jpg", ".jpeg", ".gif", 
    ".bmp", ".tiff", ".svg", ".ttf", ".woff", ".woff2",
    ".mp3", ".wav", ".mp4", ".avi", ".mov", ".ods",".xlsx",
    ".pdf", ".eot", ".ico", ".theme"
}

# Ignore paths that contain these segments
IGNORE_PATH_CONTAINS = {
    "/sites/default/files/",
    "/modules/contrib/webform/tests/files/",
    "/sites/default/settings.php",
    "/sites/default/settings.local.php",
    "/sites/default/services.yml",
    "/sites/default/services.local.yml",
    "/sites/default/development.services.yml",
}

MAX_BYTES_PER_FILE = None

ENCODINGS_TO_TRY = [
    "utf-8", "utf-8-sig", "cp1252",
    "latin-1", "utf-16", "utf-16-le", "utf-16-be"
]
# -----------------------------------------------------------------


def redact_local_username(path: str) -> str:
    username = getpass.getuser()
    if not username:
        return path
    return re.sub(re.escape(username), "LOCALUSERPC", path, flags=re.IGNORECASE)


def normalize_path(path: str) -> str:
    return path.replace("\\", "/").lower()


def should_ignore(path: str, is_dir: bool = False) -> bool:
    name = os.path.basename(path)

    if is_dir and name in IGNORE_DIR_NAMES:
        return True

    npath = normalize_path(path)
    if any(seg in npath for seg in IGNORE_PATH_CONTAINS):
        return True

    if not is_dir:
        if name in IGNORE_FILE_NAMES:
            return True
        if os.path.splitext(name)[1].lower() in IGNORE_FILE_EXTENSIONS:
            return True

    return False


def iter_files(root_path: str, out_f):
    """
    Walk the tree.
    - If a directory is ignored, write its path to output and do not descend.
    - Yield only non-ignored files.
    """
    for dirpath, dirnames, filenames in os.walk(root_path):
        kept_dirs = []

        for d in dirnames:
            full_dir_path = os.path.join(dirpath, d)
            if should_ignore(full_dir_path, is_dir=True):
                file_path = redact_local_username(full_dir_path)
                out_f.write("\n" + "-" * 80 + "\n")
                out_f.write(f"IGNORED DIRECTORY: {file_path}\n")
                out_f.write("-" * 80 + "\n")
            else:
                kept_dirs.append(d)

        # Modify dirnames in-place to prevent os.walk from descending
        dirnames[:] = kept_dirs

        for fname in filenames:
            full_path = os.path.join(dirpath, fname)
            if should_ignore(full_path, is_dir=False):
                continue
            yield full_path


def read_text_file_best_effort(path: str, encodings, max_bytes=None):
    size = os.path.getsize(path)
    if max_bytes is not None and size > max_bytes:
        raise ValueError(f"File too large ({size} bytes) exceeds limit ({max_bytes} bytes)")

    with open(path, "rb") as f:
        data = f.read() if max_bytes is None else f.read(max_bytes)

    last_error = None
    for enc in encodings:
        try:
            return data.decode(enc, errors="strict"), enc, size
        except Exception as e:
            last_error = e

    raise last_error or UnicodeDecodeError("unknown", b"", 0, 1, "Unable to decode with provided encodings")


def main():
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    output_txt_path = os.path.join(OUTPUT_DIR, f"{repo_name}_{timestamp}.txt")
    error_report_path = os.path.join(UNREADABLE_DIR, f"{repo_name}_unreadable_files_{timestamp}.txt")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(UNREADABLE_DIR, exist_ok=True)

    total_files = dumped_files = errored_files = 0

    with open(output_txt_path, "w", encoding="utf-8", newline="\n") as out_f, \
         open(error_report_path, "w", encoding="utf-8", newline="\n") as err_f:

        for file_path in iter_files(ROOT_PATH, out_f):
            total_files += 1
            try:
                text, encoding_used, size = read_text_file_best_effort(
                    file_path, ENCODINGS_TO_TRY, MAX_BYTES_PER_FILE
                )
                safe_file_path = redact_local_username(file_path)

                out_f.write("\n" + "=" * 80 + "\n")
                out_f.write(f"FILE: {safe_file_path}\n")
                out_f.write("=" * 80 + "\n")
                out_f.write(text)

                if not text.endswith("\n"):
                    out_f.write("\n")

                dumped_files += 1

            except Exception as e:
                safe_file_path = redact_local_username(file_path)
                err_f.write(f"{safe_file_path}\t{e.__class__.__name__}: {e}\n")
                errored_files += 1

    print("Done.")
    print(f"Root scanned: {ROOT_PATH}")
    print(f"Output written to: {output_txt_path}")
    print(f"Unreadable files report: {error_report_path}")
    print(f"Total files processed: {total_files}")
    print(f"Files dumped: {dumped_files}")
    print(f"Files unreadable/skipped: {errored_files}")


if __name__ == "__main__":
    main()
