"""Stage only explicit package payloads. Do not copy repository internals to Pages."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile
import zipfile

site = Path("_site")
site.mkdir(exist_ok=True)
for name in ("index.html", "README.md", "web/README.md", "kmp/README.md"):
    src = Path(name)
    if not src.exists() and name.startswith("kmp/"):
        continue
    (site/name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, site/name)
for pkg in Path("npm").glob("*.tgz"):
    checksum = Path(str(pkg)+".sha256")
    assert hashlib.sha256(pkg.read_bytes()).hexdigest() == checksum.read_text().split()[0]
    with tarfile.open(pkg) as t:
        names = t.getnames()
        assert "package/dist/index.js" in names and "package/dist/index.d.ts" in names
        for entry in t:
            assert entry.isfile()
            assert re.fullmatch(r"package/(package\.json|README\.md|publishing/README\.md|dist/[A-Za-z0-9_-]+\.(js|d\.ts))", entry.name), entry.name
    (site/"npm").mkdir(exist_ok=True)
    for p in (pkg,checksum):
        shutil.copyfile(p, site/p)
for bundle in sorted(Path("bundles").glob("*.zip")):
    sha = Path(str(bundle)+".sha256").read_text().split()[0]
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == sha
    with zipfile.ZipFile(bundle) as z:
        assert z.testzip() is None and sum(i.file_size for i in z.infolist()) < 100_000_000
        for entry in z.infolist():
            if entry.is_dir():
                continue
            rel = PurePosixPath(entry.filename)
            assert ".." not in rel.parts and not rel.is_absolute()
            assert (rel.parts[:3] == ("io","github","romancanoniero") and len(rel.parts)==6 and rel.parts[3].startswith("db-")) or (len(rel.parts)==2 and rel.parts[0]=="releases" and rel.suffix==".sha256")
            assert not any(x in entry.filename for x in ("-sources", "-javadoc", ".kt", ".java", ".ts", ".map"))
            dest = site / "maven" / rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            payload = z.read(entry)
            assert not dest.exists() or dest.read_bytes()==payload
            dest.write_bytes(payload)
for manifest in site.glob("maven/releases/*.sha256"):
    for line in manifest.read_text().splitlines():
        checksum, name = line.split()
        assert re.fullmatch(r"io/github/romancanoniero/db-[A-Za-z0-9._/-]+",name)
        assert ".." not in name.split("/")
        assert hashlib.sha256((site/"maven"/name).read_bytes()).hexdigest()==checksum
