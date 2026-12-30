"""Add the AX201 Wi-Fi driver and temporary command-line client to the USB tree."""
from pathlib import Path
import plistlib
import shutil
import zipfile


def add_wifi(dest, config, download, write):
    def release(repo, tag, name, digest):
        url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
        return zipfile.ZipFile(download(name, url, digest))

    entries = config["Kernel"]["Add"]
    if any("itlwm" in k["BundlePath"].lower() for k in entries):
        raise ValueError("A EFI de origem já contém um driver itlwm")

    oc = dest / "EFI/OC"
    driver = oc / "Kexts/itlwm.kext/Contents"
    # The original 2024 release has no GitHub digest. Pin the first download.
    with release("OpenIntelWireless/itlwm", "v2.3.0", "itlwm_v2.3.0_stable.kext.zip",
                 "31ed2e5b4bca92645bfab0a397a1f50212c72a04ea15591c061fe74233e4f82b") as z:
        info = plistlib.loads(z.read("itlwm.kext/Contents/Info.plist"))
        # Avoid associating automatically with any of the sample networks.
        info["IOKitPersonalities"]["itlwm"]["WiFiConfig"] = {}
        write(driver / "Info.plist", plistlib.dumps(info, sort_keys=False))
        write(driver / "MacOS/itlwm", z.read("itlwm.kext/Contents/MacOS/itlwm"))

    with release("Calebh101/ItlwmCLI", "v1.0.0B", "ItlwmCLI-macOS-x86_64-1.0.0B-Release.zip",
                 "da477cb995fbc3a99e800aaa115c5408d7927725689f92e8ede3600b53272b8d") as z:
        write(dest / "ItlwmCLI", z.read("ItlwmCLI"))
        write(dest / "ItlwmCLI-LICENSE.txt", z.read("LICENSE.txt"))
    shutil.copyfile(Path(__file__).resolve().parent / "scripts/wifi.sh", dest / "wifi")

    entries.append(dict(Arch="x86_64", BundlePath="itlwm.kext", Comment="Intel AX201",
                        Enabled=True, ExecutablePath="Contents/MacOS/itlwm",
                        MinKernel="", MaxKernel="", PlistPath="Contents/Info.plist"))
