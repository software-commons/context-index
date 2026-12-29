"""Package a clean candidate tree and separately installed reader for offline review."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def package(standard, baseline, wheel, output):
    from validate import STANDARD, POLICY, ENGINE
    if git(ROOT, "status", "--porcelain"):
        raise ValueError("Require a clean checkout")
    content = {}
    with zipfile.ZipFile(io.BytesIO(git(ROOT, "archive", "--format=zip", "HEAD"))) as archive:
        for entry in archive.infolist():
            if not entry.is_dir():
                content[entry.filename] = archive.read(entry)
    for repo, pin, files in [
        (standard, STANDARD, ["knowledge/v1/schema.json", "knowledge/v1/receipt.schema.json", "LICENSE"]),
        (baseline, POLICY, ["evidence/v1/contracts.schema.json", "evidence/v1/policy.json", "LICENSE"]),
    ]:
        for name in files:
            content[f"contracts/{pin}/{name}"] = git(repo, "show", f"{pin}:{name}")
    if wheel.name != "software_commons_engine-1.1.1-py3-none-any.whl":
        raise ValueError("Expected the reviewed reader wheel")
    content["reader/" + wheel.name] = wheel.read_bytes()
    content["BUILD.txt"] = (
        "Context Index 1.0.0 candidate with rules 1.1.0 only. Read docs/release.md before use.\n"
        f"Git tree {git(ROOT, 'rev-parse', 'HEAD^{tree}').decode().strip()}\n"
        f"Reader source software-commons/commons-engine at {ENGINE}\n"
        "Unmodified shared schemas under contracts/ from software-commons/.github at the named commits.\n"
    ).encode()
    for name in ["verify_kit.py", "replay_cases.py"]:
        content[name] = content["tools/" + name]
    content["SHA256SUMS"] = "".join(
        f"{sha256(content[name]).hexdigest()}  {name}\n" for name in sorted(content)).encode()
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in sorted(content.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 29, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(sha256(output.read_bytes()).hexdigest(), len(content))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ["standard", "baseline", "wheel", "output"]:
        parser.add_argument(arg, type=Path)
    package(**vars(parser.parse_args()))
