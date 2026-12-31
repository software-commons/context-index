"""Package a clean candidate tree and separately installed reader for offline review."""
import argparse
from base64 import urlsafe_b64encode
import csv
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]

# Hashes of all commons_engine/ blobs plus LICENSE and NOTICE from this commit.
# Compare generated metadata from the pinned build tools with LF line endings.
READER_COMMIT = "a86b40ced8a6c064b47033a14bcfcbd16f16a35f"
READER_WHEEL = "software_commons_engine-1.1.1-py3-none-any.whl"
INFO = "software_commons_engine-1.1.1.dist-info/"
SOURCES = {
    "commons_engine/__init__.py": "1dc159544c9fd2c2d884d25a77451679cc7a7df6459977d94c6fa520ced2840c",
    "commons_engine/__main__.py": "d0b578acd009855bdc598d8a452630dcabdd7ba981789f7088c9a9696d5f79ba",
    "commons_engine/algorithms.py": "d252f493b0522028bd84f792a736c11880dd1b23eee8fd11e3830bd6f196502e",
    "commons_engine/definitions.py": "10badb22e6fb94d851498c3bc929796be37e777442b09141dc3c1e6f46b3680c",
    "commons_engine/expressions.py": "c159db247c3c539eb19b58e5fb1af79ee75c487089b7324b35beaada6ce255a3",
    "commons_engine/package.py": "9525e74302078c798c71c7184a34d009d9c6ca082603c8b7da7d40bf639144e3",
    "commons_engine/runtime.py": "d0800cfee9a6c988cb32dc9bc9df1ca3217c21d5feb499b55ee04b2a189e2382",
    INFO + "licenses/LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    INFO + "licenses/NOTICE": "03786ed343445e650686ca47f53bec1acb34903ff4a317849789f53f9131bba4",
}
GENERATED = {
    INFO + "METADATA": "c155dc7d5c7ab31af3dc792740d6c182c02b0ea3d652c5c2d62c615139b91821",
    INFO + "WHEEL": "ff309ddcdd65ebd02bc724dbf2bcc4a0ff53a5b61792a44548d383e4ebb19d3b",
    INFO + "entry_points.txt": "cafcc0617b65f6e7f16327cf2fb7f8681fe8e593933b5c175672acaa157f2a81",
    INFO + "top_level.txt": "84d895cfc255bca7ba13c77d1d036d8697ed6230ae6c0bf87eade95e1b2baa88",
}


def read_wheel(wheel, commit):
    """Check the pinned build inputs and installed payload, keeping original ZIP bytes."""
    if commit != READER_COMMIT or wheel.name != READER_WHEEL:
        raise ValueError("Unexpected reader revision or wheel name")
    raw = wheel.read_bytes()
    record = INFO + "RECORD"
    expected = SOURCES | GENERATED
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if sorted(archive.namelist()) != sorted([*expected, record]):
            raise ValueError("Unexpected reader file inventory")
        rows = [[record, "", ""]]
        for name, pin in expected.items():
            data = archive.read(name)
            content = data.replace(b"\r\n", b"\n") if name in GENERATED else data
            if sha256(content).hexdigest() != pin:
                raise ValueError(f"Unexpected reader build file {name}")
            encoded = urlsafe_b64encode(sha256(data).digest()).rstrip(b"=").decode("ascii")
            rows.append([name, "sha256=" + encoded, str(len(data))])
        if sorted(csv.reader(io.StringIO(archive.read(record).decode("utf-8")))) != sorted(rows):
            raise ValueError("Reader RECORD differs from the supplied files")
    return raw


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
    content["reader/" + wheel.name] = read_wheel(wheel, ENGINE)
    content["BUILD.txt"] = (
        "ON HOLD. Context Index 1.0.0 RC3, rules 1.1.0. Historical replay only. Read docs/release.md.\n"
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
