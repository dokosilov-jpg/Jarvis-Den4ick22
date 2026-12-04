# security_audit.py
"""Read-only аудит нескольких важных настроек Windows Security."""
import json
import subprocess
import winreg
import threading


def _powershell(script, timeout=20):
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-Command", script],
        capture_output=True, text=True, timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "PowerShell error").strip()[:500])
    return proc.stdout.strip()


def _registry_value(root, path, name):
    with winreg.OpenKey(root, path) as key:
        return winreg.QueryValueEx(key, name)[0]


def run_security_audit():
    """Возвращает список результатов. Ничего не меняет в настройках."""
    results = []

    # Microsoft Defender real-time protection
    try:
        raw = _powershell(
            "Get-MpComputerStatus | Select-Object AMServiceEnabled,AntivirusEnabled,"
            "RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | ConvertTo-Json -Compress"
        )
        data = json.loads(raw)
        for key, label in (
            ("AMServiceEnabled", "Служба Microsoft Defender"),
            ("AntivirusEnabled", "Антивирусная защита Defender"),
            ("RealTimeProtectionEnabled", "Защита в реальном времени"),
        ):
            val = data.get(key)
            results.append((label, "OK" if val is True else "ВНИМАНИЕ" if val is False else "НЕИЗВЕСТНО",
                            "Включено" if val is True else "Выключено" if val is False else str(val)))
        updated = data.get("AntivirusSignatureLastUpdated")
        results.append(("Базы Defender", "ИНФОРМАЦИЯ", str(updated or "Дата недоступна")))
    except Exception as exc:
        results.append(("Microsoft Defender", "НЕ ПРОВЕРЕНО", str(exc)))

    # Windows Firewall: each profile must be enabled
    try:
        raw = _powershell(
            "Get-NetFirewallProfile | Select-Object Name,Enabled | ConvertTo-Json -Compress"
        )
        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]
        for item in data:
            enabled = item.get("Enabled")
            results.append((f"Брандмауэр ({item.get('Name', 'профиль')})",
                            "OK" if enabled is True else "ВНИМАНИЕ" if enabled is False else "НЕИЗВЕСТНО",
                            "Включён" if enabled is True else "Выключен" if enabled is False else str(enabled)))
    except Exception as exc:
        results.append(("Брандмауэр Windows", "НЕ ПРОВЕРЕНО", str(exc)))

    # UAC
    try:
        value = _registry_value(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System",
            "EnableLUA"
        )
        results.append(("Контроль учётных записей (UAC)",
                        "OK" if value == 1 else "ВНИМАНИЕ",
                        "Включён" if value == 1 else "Отключён"))
    except Exception as exc:
        results.append(("Контроль учётных записей (UAC)", "НЕ ПРОВЕРЕНО", str(exc)))

    # Remote Desktop incoming connections
    try:
        value = _registry_value(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Terminal Server",
            "fDenyTSConnections"
        )
        results.append(("Входящие подключения удалённого рабочего стола",
                        "OK" if value == 1 else "ВНИМАНИЕ",
                        "Запрещены" if value == 1 else "Разрешены"))
    except Exception as exc:
        results.append(("Удалённый рабочий стол", "НЕ ПРОВЕРЕНО", str(exc)))

    # SMBv1
    try:
        raw = _powershell("(Get-SmbServerConfiguration -ErrorAction Stop).EnableSMB1Protocol")
        enabled = raw.strip().lower() == "true"
        results.append(("Серверный протокол SMBv1",
                        "ВНИМАНИЕ" if enabled else "OK",
                        "Включён — рекомендуется отключить, если он не нужен" if enabled
                        else "Отключён или недоступен"))
    except Exception as exc:
        results.append(("SMBv1", "НЕ ПРОВЕРЕНО", str(exc)))

    return results


def format_report(results):
    lines = ["Результаты локального аудита Windows (только чтение):"]
    for name, status, detail in results:
        lines.append(f"[{status}] {name}: {detail}")
    attention = sum(1 for _, status, _ in results if status == "ВНИМАНИЕ")
    unknown = sum(1 for _, status, _ in results if status == "НЕ ПРОВЕРЕНО")
    lines.append(f"Итог: замечаний — {attention}; непроверенных пунктов — {unknown}.")
    lines.append("Это базовая проверка конфигурации, не доказательство отсутствия вредоносного ПО.")
    return "\n".join(lines)
