import magic, hashlib, os
from pathlib import Path

MAX_MB = 10
ALLOWED_MIME = {"application/pdf"}

class FileValidationError(Exception):
    pass

def validate_upload(file_path: str) -> dict:
    path = Path(file_path)
    if path.suffix.lower() != ".pdf":
        raise FileValidationError(f"Only PDF files accepted (got {path.suffix})")
    size_mb = os.path.getsize(file_path) / (1024*1024)
    if size_mb > MAX_MB:
        raise FileValidationError(f"File too large ({size_mb:.1f} MB, max {MAX_MB} MB)")
    mime = magic.from_file(file_path, mime=True)
    if mime not in ALLOWED_MIME:
        raise FileValidationError(f"File content is '{mime}', not a valid PDF")
    sha = hashlib.sha256()
    with open(file_path,"rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha.update(chunk)
    return {"filename":path.name,"size_mb":round(size_mb,2),
            "mime":mime,"sha256":sha.hexdigest()}
