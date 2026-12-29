"""Compare extracted files with the inventory after external archive verification."""
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parent
inventory = root / "SHA256SUMS"
files = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
         for p in root.rglob("*") if p.is_file() and p != inventory}
if any(p.is_symlink() for p in root.rglob("*")) or inventory.read_bytes() != "".join(
        f"{files[name]}  {name}\n" for name in sorted(files)).encode():
    raise SystemExit("Unexpected, missing or altered files")
print(f"{len(files)} files intact. Publication approval is separate.")
