"""Smoke-test all builds and compare them with the public, anonymous profiles."""
import hashlib
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OFF = {"MLB": "", "SystemSerialNumber": "", "SystemUUID": "", "ROM": bytes(6)}
EXAMPLES = {
    "installer": "EFI/OC/config.example.plist",
    "wifi": "profiles/wifi.example.plist",
    "recovery": "profiles/recovery.example.plist",
}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def check_profile(name, example):
    template = plistlib.loads((ROOT / example).read_bytes())
    generic = template["PlatformInfo"]["Generic"]
    require(all(generic[k] == v for k, v in OFF.items()), f"Identidade no exemplo {example}")
    subprocess.run([sys.executable, "build.py", "--profile", name], cwd=ROOT, check=True)
    usb = ROOT / "out" / name / "USB"
    oc = usb / "EFI/OC"
    live = plistlib.loads((oc / "config.plist").read_bytes())
    private = live["PlatformInfo"]["Generic"]
    identity = plistlib.loads((ROOT / "out/smbios.plist").read_bytes())
    for key, blank in OFF.items():
        require(private[key] == identity[key] != blank, f"Identidade inválida em {name}")
        private[key] = blank
    require(live == template, f"O perfil {name} diverge do exemplo")
    for entry in live["Kernel"]["Add"]:
        kext = oc / "Kexts" / entry["BundlePath"]
        for key in ("PlistPath", "ExecutablePath"):
            if entry[key]:
                require((kext / entry[key]).is_file(), f"{name}: {entry[key]} ausente")
    for section, key, subdir in [("ACPI", "Add", "ACPI"), ("UEFI", "Drivers", "Drivers")]:
        for entry in live[section][key]:
            require((oc / subdir / entry["Path"]).is_file(), f"{name}: falta {entry['Path']}")
    for entry in ("wifi", "ItlwmCLI", "ItlwmCLI-LICENSE.txt"):
        require((usb / entry).is_file() == (name != "recovery"), f"{name}: {entry}")
    require((usb / "verificar").is_file(), "Falta o verificador APFS")
    for sample in (ROOT / "EFI").rglob("*"):
        if not sample.is_file() or sample.suffix == ".aml" or sample.name == "config.example.plist":
            continue
        require(sample.read_bytes() == (usb / sample.relative_to(ROOT)).read_bytes(),
                f"{name}: divergência em {sample.name}")
    print(f"OK: {name}")


def check_diskutil():
    # Only a simulated diskutil can be invoked. No real volume is touched.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copyfile(ROOT / "scripts/verificar.sh", root / "verificar")
        mock = root / "diskutil"
        mock.write_text("""#!/bin/sh
case "$1" in
  list) printf '%s\\n' "$ROWS" ;;
  verifyVolume) echo "$2" >> "$CALLS"; test "$2" != "$FAIL" ;;
  *) echo unexpected >> "$CALLS"; exit 9 ;;
esac
""")
        mock.chmod(0o700)
        system = "4: APFS Volume MACOS89 12.6 GB disk10s4"
        data = "1: APFS Volume MACOS89 - Data 340.9 MB disk10s1"
        calls = root / "calls"
        both = ["disk10s1", "disk10s4"]
        for rows, fail, wanted in [
            ([data, system], "", both),
            ([data, system], "disk10s1", both),
            ([system], "", []),
            ([system, data, data], "", []),
            ([system, data.replace("disk10", "disk2")], "", []),
            ([system.replace("MACOS89", "MACOS890"), data], "", []),
        ]:
            calls.write_text("")
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"],
                       ROWS="\n".join(rows), FAIL=fail, CALLS=str(calls))
            result = subprocess.run(["sh", root / "verificar"], env=env, capture_output=True)
            require(calls.read_text().splitlines() == wanted, "Seleção inesperada de volume")
            require((result.returncode == 0) == (bool(wanted) and not fail), "Estado incorreto")
    print("OK: seleção de volumes simulada em seis cenários")


def main():
    for f in (ROOT / "scripts").glob("*.sh"):
        subprocess.run(["sh", "-n", f], check=True)
    for guide in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
        for target in re.findall(r"\]\(([^)]+)\)", guide.read_text()):
            if not target.startswith(("https://", "#")):
                require((guide.parent / target.split("#")[0]).exists(), f"Link quebrado: {target}")
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, filename = line.split("  ", 1)
        require(hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == digest, filename)
    check_diskutil()
    for name, example in EXAMPLES.items():
        check_profile(name, example)


if __name__ == "__main__":
    main()
