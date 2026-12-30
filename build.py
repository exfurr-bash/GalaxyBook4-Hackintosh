"""Build a private OpenCore test directory for NP750XGJ-KG3BR on Linux x86_64."""
import argparse
import hashlib
import os
from pathlib import Path
import plistlib
import secrets
import shutil
import subprocess
import tempfile
import uuid
import zipfile

from wifi import add_wifi

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
CACHE = OUT / "cache"
MODEL = "MacBookPro16,2"
APPLE = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
# GitHub release asset hashes except VoodooPS2, pinned at first download.
PACKAGES = {
    "OpenCorePkg": ("1.0.8", "OpenCore-1.0.8-DEBUG.zip",
                    "3f5f42b85703cf2c08e8dcd9245a52fb4326c9f4ef335c75b49f516cbbe131c6"),
    "Lilu": ("1.7.2", "Lilu-1.7.2-RELEASE.zip",
             "53967d7dcfaab01023a33df2e969a89522f13d6654a6a56ac4711b62dabf3ab8"),
    "VirtualSMC": ("1.3.8", "VirtualSMC-1.3.8-RELEASE.zip",
                   "2e29a8aaf91b4eb0bcdf5913ed17e70f5cf76531122acd4132eff7813a54de8b"),
    "NVMeFix": ("1.1.3", "NVMeFix-1.1.3-RELEASE.zip",
                "e1d5657ab7ac31f69771708f7b80bf218ab9aa0b8e4c4fe6ff943983037e3dfb"),
    "VoodooPS2": ("2.3.7", "VoodooPS2Controller-2.3.7-RELEASE.zip",
                  "d5483298736ba4b3b82c7203d9a46968c668fb7af732b8b22c2096deb0acf83f"),
    "RTL8111_driver_for_OS_X": ("v.3.0.2", "RealtekRTL8111-V3.0.2.zip",
                                "56058f31fb471768e83fabffab50c4b22ca635b5177e5805a26efee753b9e19b"),
}


def download(name, url, digest):
    path = CACHE / name
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=CACHE) as f:
            subprocess.run(["curl", "-q", "-fsSL", "--proto", "=https", "--retry", "2", url],
                           stdout=f, check=True)
            if hashlib.sha256(Path(f.name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"SHA-256 inválido: {name}")
            shutil.copyfile(f.name, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"SHA-256 inválido: {name}")
    return path


def package(repo):
    tag, name, digest = PACKAGES[repo]
    owner = "Mieze" if repo.startswith("RTL") else "acidanthera"
    url = f"https://github.com/{owner}/{repo}/releases/download/{tag}/{name}"
    return zipfile.ZipFile(download(name, url, digest))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def identity():
    path = OUT / "smbios.plist"
    if not path.exists():
        result = subprocess.check_output([OUT / "macserial.linux", "-m", MODEL, "-n", "1"],
                                         text=True)
        serial, mlb = (s.strip() for s in result.split("|"))
        if len(serial) != 12 or len(mlb) != 17:
            raise ValueError("Saída inesperada de macserial")
        data = dict(SystemProductName=MODEL, SystemSerialNumber=serial, MLB=mlb,
                    SystemUUID=str(uuid.uuid4()).upper(), ROM=b"\x02" + secrets.token_bytes(5))
        with path.open("xb") as f:
            plistlib.dump(data, f)
    data = plistlib.loads(path.read_bytes())
    if data["SystemProductName"] != MODEL:
        raise ValueError("SMBIOS diferente do modelo do mapa USB")
    return data


def defer_hs10():
    # Samsung P11CFP declares HS10 conditionally, then opens it unconditionally.
    # ACPICA 20160930 rejects the DSDT before the port is created. Nest the
    # second Scope under the adjacent _SB scope, so the shorter relative path
    # leaves room for If (One) and a two-byte PkgLength. No AML body changes.
    methods = bytes.fromhex("140d4b505453014753534d0a3500 140d4b57414b014753534d0a3600")
    path = b"PC00XHCIRHUBHS10"
    bluetooth = bytes.fromhex("084254535412100200120c090a120101010101000000"
                              "140b4254534308a442545354")
    find = (b"\x10\x21_SB_" + methods + b"\x10\x39\x2f\x05_SB_" + path + bluetooth)
    replace = (b"\x10\x4b\x05_SB_" + methods + b"\xa0\x38\x01\x10\x35\x2f\x04"
               + path + bluetooth)
    if len(find) != 92 or len(replace) != len(find):
        raise ValueError("Tamanho incorreto do ajuste de HS10")
    return dict(Base="", BaseSkip=0, Comment="Samsung - defer HS10 Bluetooth scope",
                Count=1, Enabled=True, Find=find, Limit=0, Mask=b"", OemTableId=b"LH43STAR",
                Replace=replace, ReplaceMask=b"", Skip=0, TableLength=519170,
                TableSignature=b"DSDT")


def tables(oc):
    entries = []
    for name in ("EC-USBX", "PLUG-ALT", "RTC", "PNLF"):
        base = "SSDT-" + name
        dsl = ROOT / "ACPI" / (base + ".dsl")
        subprocess.run(["iasl", "-ve", "-p", oc / "ACPI" / base, dsl], check=True)
        aml = (oc / "ACPI" / (base + ".aml")).read_bytes()
        if aml[:4] != b"SSDT" or sum(aml) % 256 or int.from_bytes(aml[4:8], "little") != len(aml):
            raise ValueError(base)
        entries.append(dict(Enabled=True, Path=base + ".aml", Comment=name))
    return entries


def usb_map(oc):
    # USB3/4 (00:14.0): 12 HS/USR slots precede SS01..04. Leave TXHC alone.
    ports = {}
    for n in (2, 3, 4, 5, 6, 7, 8, 10, 13, 15):
        name = f"HS{n:02}" if n <= 10 else f"SS{n-12:02}"
        kind = 255 if n in (2, 3, 8, 10) else 9 if n in (5, 6) else 3
        num = n.to_bytes(4, "little")
        ports[name] = {"port": num, "UsbConnector": kind,
                       "usb-port-number": num, "usb-port-type": kind}
    personality = dict(
        CFBundleIdentifier="com.apple.driver.AppleUSBHostMergeProperties",
        IOClass="AppleUSBHostMergeProperties", IOProviderClass="AppleUSBXHCIPCI",
        IOParentMatch={"IOPropertyMatch": {"pcidebug": "0:20:0"}}, model=MODEL,
        IOProviderMergeProperties={"ports": ports, "kUSBMuxEnabled": True,
                                   "port-count": (15).to_bytes(4, "little")})
    info = dict(CFBundleIdentifier="local.samsung.GalaxyUSB", CFBundleName="GalaxyUSB",
                CFBundlePackageType="KEXT", CFBundleVersion="1.0", OSBundleRequired="Root",
                CFBundleInfoDictionaryVersion="6.0", CFBundleShortVersionString="1.0",
                IOKitPersonalities={"Galaxy-XHCI": personality})
    write(oc / "Kexts/GalaxyUSB.kext/Contents/Info.plist", plistlib.dumps(info))


def extensions(oc):
    bundles = []
    for repo, src in [
        ("Lilu", "Lilu.kext"),
        ("VirtualSMC", "Kexts/VirtualSMC.kext"),
        ("NVMeFix", "NVMeFix.kext"),
        ("RTL8111_driver_for_OS_X", "RealtekRTL8111-V3.0.2/Release/RealtekRTL8111.kext"),
        ("VoodooPS2", "VoodooPS2Controller.kext"),
    ]:
        bundle = Path(src).name
        with package(repo) as archive:
            for member in archive.namelist():
                if member.startswith(src + "/") and not member.endswith("/"):
                    rel = Path(member).relative_to(src)
                    if "PlugIns" in rel.parts and "VoodooPS2Keyboard.kext" not in rel.parts:
                        continue
                    write(oc / "Kexts" / bundle / rel, archive.read(member))
        bundles.append(bundle)
    usb_map(oc)
    bundles += ["VoodooPS2Controller.kext/Contents/PlugIns/VoodooPS2Keyboard.kext",
                "GalaxyUSB.kext"]
    entries = []
    loaded = set()
    for bundle in bundles:
        root = oc / "Kexts" / bundle
        info = plistlib.loads((root / "Contents/Info.plist").read_bytes())
        executable = ""
        if "CFBundleExecutable" in info:
            executable = "Contents/MacOS/" + info["CFBundleExecutable"]
            if not (root / executable).is_file():
                raise ValueError(bundle)
        for dep in info.get("OSBundleLibraries", {}):
            if not dep.startswith("com.apple.") and dep not in loaded:
                raise ValueError(f"{bundle} precisa de {dep}")
        loaded.add(info["CFBundleIdentifier"])
        entries.append(dict(Arch="x86_64", BundlePath=bundle, Comment="", Enabled=True,
                            ExecutablePath=executable, MinKernel="", MaxKernel="",
                            PlistPath="Contents/Info.plist"))
    return entries


def build(efi, profile):
    oc = efi / "OC"
    (oc / "ACPI").mkdir(parents=True)
    # OpenHfsPlus stalled on the Tahoe recovery kernel collection in testing.
    drivers = ["OpenRuntime.efi", "HfsPlus.efi"]
    hfs = download("HfsPlus.efi",
                   "https://raw.githubusercontent.com/acidanthera/OcBinaryData/"
                   "c2a98980d30e39a571a2843ab26aa8d2b9188094/Drivers/HfsPlus.efi",
                   "a55b5fff36578864ba6792c4c6369c71f6f35b61dd5a853ddf8583cd36c31d8f")
    write(oc / "Drivers/HfsPlus.efi", hfs.read_bytes())
    with package("OpenCorePkg") as archive:
        for file in ["BOOT/BOOTx64.efi", "OC/OpenCore.efi", "OC/Drivers/OpenRuntime.efi"]:
            write(efi / file, archive.read("X64/EFI/" + file))
        for tool in ["ocvalidate", "macserial", "macrecovery"]:
            file = tool + (".py" if tool == "macrecovery" else ".linux")
            write(OUT / file, archive.read(f"Utilities/{tool}/{file}"))
            (OUT / file).chmod(0o700)
        c = plistlib.loads(archive.read("Docs/Sample.plist"))
        for key in list(c):
            if key.startswith("#"):
                del c[key]
        # Remove all sample entries before adding the actual files.
        for section in c.values():
            for value in section.values():
                if isinstance(value, list):
                    value.clear()
        c["ACPI"]["Add"] = tables(oc)
        c["ACPI"]["Patch"] = [defer_hs10()]
    # Keep Samsung's six runtime MMIO mappings for the EXITBS diagnostic.
    c["Booter"]["Quirks"].update(DevirtualiseMmio=False, EnableWriteUnprotector=False,
                                ProtectUefiServices=True, RebuildAppleMemoryMap=True,
                                SyncRuntimePermissions=True, SetupVirtualMap=True)
    c["DeviceProperties"] = {"Add": {}, "Delete": {}}
    c["Kernel"]["Add"] = extensions(oc)
    # ProvideCurrentCpuInfo patches cores/package to 128 on this hybrid CPU.
    # Leaf 1 EBX[23:16] is 64 on the i5-1335U. Match the patched limit while
    # preserving the remaining EBX fields and the existing Comet Lake EAX.
    c["Kernel"]["Emulate"].update(Cpuid1Data=bytes.fromhex("55060a00 00008000") + bytes(8),
                                  Cpuid1Mask=bytes.fromhex("ffffffff 0000ff00") + bytes(8))
    c["Kernel"]["Quirks"].update(AppleXcpmCfgLock=True, DisableIoMapper=True,
                                 ProvideCurrentCpuInfo=True, PanicNoKextDump=True)
    c["Misc"]["Boot"].update(HideAuxiliary=False, Timeout=0)
    c["Misc"]["Debug"].update(AppleDebug=True, ApplePanic=True, DisableWatchDog=True,
                              DisplayLevel=0x80000042, Target=67)
    c["Misc"]["Security"].update(Vault="Optional", ScanPolicy=0, DmgLoading="Signed",
                                  SecureBootModel="Default", ExposeSensitiveData=2)
    c["NVRAM"]["Add"] = {APPLE: {"boot-args": "-v keepsyms=1 debug=0x100",
                                 "csr-active-config": bytes(4), "run-efi-updater": "No",
                                 "prev-lang:kbd": b"en:252"}}
    c["NVRAM"]["Delete"] = {APPLE: ["boot-args"]}
    c["NVRAM"]["WriteFlash"] = False
    c["PlatformInfo"]["Generic"].update(identity())
    c["UEFI"]["Drivers"] = [dict(Arguments="", Comment="", Enabled=True,
                                 HideVerbose=False, LoadEarly=False, Path=d) for d in drivers]
    # Avoid forcing an extra XHCI handoff in the ExitBootServices callback.
    c["UEFI"]["Quirks"]["ReleaseUsbOwnership"] = False
    if profile in ("wifi", "installer"):
        add_wifi(efi.parent, c, download, write)
    if profile == "installer":
        c["Misc"]["Boot"]["PollAppleHotKeys"] = True
        c["Misc"]["Debug"]["Target"] = 3
        c["NVRAM"]["Add"][APPLE]["boot-args"] += " maxmem=7168"
    shutil.copyfile(ROOT / "scripts/verificar.sh", efi.parent / "verificar")
    config = oc / "config.plist"
    write(config, plistlib.dumps(c, sort_keys=False))
    subprocess.run([OUT / "ocvalidate.linux", config], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("installer", "wifi", "recovery"),
                        default="installer", help="perfil de teste (padrão: installer)")
    args = parser.parse_args()
    os.umask(0o077)
    CACHE.mkdir(parents=True, exist_ok=True)
    target = OUT / args.profile / "USB"
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        stage = Path(tmp) / "USB"
        build(stage / "EFI", args.profile)
        if target.exists():
            # Do not read, replace or remove a separately downloaded recovery image.
            def contents(folder):
                return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
                        if p.relative_to(folder).parts[0] != "com.apple.recovery.boot"
                        and p.is_file()}
            if contents(stage) != contents(target):
                raise SystemExit(f"Saída diferente já existe. Faça backup e mova a pasta: {target}")
        else:
            target.parent.mkdir(exist_ok=True)
            stage.rename(target)
    print(f"Perfil {args.profile} validado. Saída privada em {target}")
    print("A imagem de recuperação da Apple é obtida separadamente.")


if __name__ == "__main__":
    main()
