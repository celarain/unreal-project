"""Read local UE5 installations without launching the editor or changing associations."""
import json
import os
from pathlib import Path
import re


def read(path):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Se esperaba un objeto JSON en {path}")
    return value


def roots(association):
    """Registry builds, Epic launcher and default folders. Do not select an arbitrary version."""
    if os.name == "nt" and association:
        import winreg
        keys = (
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Epic Games\Unreal Engine\Builds", association),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\EpicGames\Unreal Engine\{association}", "InstalledDirectory"),
        )
        for hive, key, field in keys:
            try:
                with winreg.OpenKey(hive, key) as handle:
                    yield Path(winreg.QueryValueEx(handle, field)[0])
            except OSError:
                pass
    if "ProgramData" in os.environ:
        launcher = Path(os.environ["ProgramData"])/"Epic/UnrealEngineLauncher/LauncherInstalled.dat"
        try:
            for entry in read(launcher).get("InstallationList", []):
                if entry["AppName"] == f"UE_{association}":
                    yield Path(entry["InstallLocation"])
        except (OSError, KeyError, TypeError, ValueError):
            pass
    if os.name == "nt" and re.fullmatch(r"5\.\d+", association):
        for drive in ("C:/", "D:/", "E:/"):
            for folder in ("Epic", "Epic Games", "Program Files/Epic Games"):
                yield Path(drive)/folder/f"UE_{association}"
    if "ProgramFiles" in os.environ and re.fullmatch(r"5\.\d+", association):
        yield Path(os.environ["ProgramFiles"])/"Epic Games"/f"UE_{association}"


def paths(root):
    batch = root/"Engine/Build/BatchFiles"
    return batch/"Build.bat", batch/"RunUAT.bat", root/"Engine/Binaries/Win64/UnrealEditor-Cmd.exe"


def discover(association="", explicit=None):
    if not isinstance(association, str) or not re.fullmatch(r"[\w.{}-]*", association):
        raise ValueError("EngineAssociation inválida")
    selected = explicit or os.environ.get("UE_ROOT")
    candidates = [Path(selected)] if selected else roots(association)
    errors = []
    for path in candidates:
        root = path.expanduser().resolve()
        try:
            version = read(root/"Engine/Build/Build.version")
            current = f"{version['MajorVersion']}.{version['MinorVersion']}"
            if not re.fullmatch(r"5\.\d+", current):
                raise ValueError(f"Se requiere UE5, encontrado {current}")
            if re.fullmatch(r"\d+\.\d+(?:\.\d+)?", association) and current != ".".join(association.split(".")[:2]):
                raise ValueError(f"UE {current} no coincide con EngineAssociation {association}")
            missing = [p.name for p in paths(root) if not p.is_file()]
            if missing:
                raise ValueError("Falta " + ", ".join(missing))
            return root, current
        except (KeyError, OSError, ValueError) as error:
            errors.append(f"{root} ({error})")
    detail = " / ".join(errors) or "sin instalación registrada"
    raise ValueError(f"UE {association or '5'} sin localizar. Indica --engine o UE_ROOT. {detail}")


def toolchain():
    """Only indicators, final compiler/SDK compatibility is checked by UBT."""
    if os.name != "nt":
        return ["Se necesita Windows para compilar Win64"]
    dirs = [Path(os.environ[k]) for k in ("ProgramFiles", "ProgramFiles(x86)") if k in os.environ]
    warnings = []
    if not (os.environ.get("VCToolsInstallDir") or any(
            next(folder.glob("Microsoft Visual Studio/*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe"), None)
            for folder in dirs)):
        warnings.append("MSVC x64 no detectado en ubicaciones habituales")
    if not (os.environ.get("WindowsSdkDir") or any(
            next(folder.glob("Windows Kits/10/Include/*/um/Windows.h"), None) for folder in dirs)):
        warnings.append("Windows SDK no detectado en ubicaciones habituales")
    return warnings
