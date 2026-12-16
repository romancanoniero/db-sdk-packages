"""Build a clean consumer from the installation guide, without a copy of either SDK."""
from pathlib import Path
import re
import sys

target = Path(sys.argv[1])
src = target / "src/commonMain/kotlin"
src.mkdir(parents=True)
readme = Path("kmp/README.md").read_text(encoding="utf-8")
blocks = re.findall(r"^```kotlin\n(.*?)^```$", readme, re.M | re.S)
settings, dependencies = blocks[:2]
assert "https://romancanoniero.github.io/db-sdk-packages/maven/" in settings
assert 'implementation("io.github.romancanoniero:db-database:' in dependencies
(target / "settings.gradle.kts").write_text(settings + '\nrootProject.name = "public-sdk-test"\n')
(target / "build.gradle.kts").write_text("""plugins {
    kotlin("multiplatform") version "2.3.0"
}
kotlin {
    jvm()
    js(IR) { nodejs() }
}
""" + dependencies)
examples = [block for block in blocks if block.startswith("import ")]
assert len(examples) >= 4
for i, example in enumerate(examples, 1):
    (src / f"Example{i}.kt").write_text(example)
print(f"Compiling {len(examples)} examples using the public Maven repository")
