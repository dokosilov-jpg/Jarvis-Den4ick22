# -*- coding: utf-8 -*-
"""URL-анализатор: проверка домена, Unicode-подмен, сходства с брендами и онлайн-репутации."""
from __future__ import annotations
import difflib
import ipaddress
import json
import os
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "cutt.ly", "rb.gy", "shorturl.at"}
# Официальные домены задаются явно: поддомены признаются официальными только по границе точки.
OFFICIAL_DOMAINS = {
    "youtube.com": "YouTube", "youtu.be": "YouTube", "google.com": "Google",
    "google.ru": "Google", "gmail.com": "Gmail", "microsoft.com": "Microsoft",
    "live.com": "Microsoft", "office.com": "Microsoft", "apple.com": "Apple",
    "icloud.com": "Apple", "paypal.com": "PayPal", "amazon.com": "Amazon",
    "amazon.co.uk": "Amazon", "github.com": "GitHub", "gitlab.com": "GitLab",
    "discord.com": "Discord", "steampowered.com": "Steam", "store.steampowered.com": "Steam",
    "spotify.com": "Spotify", "netflix.com": "Netflix", "wikipedia.org": "Wikipedia",
    "vk.com": "VK", "yandex.ru": "Яндекс", "ya.ru": "Яндекс", "tinkoff.ru": "Т-Банк",
    "sberbank.ru": "Сбербанк", "gosuslugi.ru": "Госуслуги",
}
# Частые визуальные двойники латиницы в кириллице/греческом алфавите.
CONFUSABLES = str.maketrans({
    "а":"a", "е":"e", "о":"o", "р":"p", "с":"c", "у":"y", "х":"x",
    "і":"i", "ј":"j", "к":"k", "м":"m", "т":"t", "в":"b", "н":"h",
    "Α":"a", "Β":"b", "Ε":"e", "Ι":"i", "Κ":"k", "Μ":"m", "Ν":"n",
    "Ο":"o", "Ρ":"p", "Τ":"t", "Χ":"x", "Υ":"y",
})


def _registrable_approx(host: str) -> str:
    """Упрощённое выделение домена второго уровня; не заменяет Public Suffix List."""
    labels = host.lower().strip(".").split(".")
    if len(labels) <= 2:
        return host.lower().strip(".")
    two_level = {"co.uk", "com.au", "co.jp", "com.br", "co.nz", "com.ru"}
    suffix2 = ".".join(labels[-2:])
    return ".".join(labels[-3:]) if suffix2 in two_level else ".".join(labels[-2:])


def _official_match(host: str):
    for domain, brand in OFFICIAL_DOMAINS.items():
        if host == domain or host.endswith("." + domain):
            return domain, brand
    return None, None


def _brand_lookalike(host: str):
    base = _registrable_approx(host)
    skeleton = base.translate(CONFUSABLES)
    candidates = []
    base_label = skeleton.split(".")[0]
    for domain, brand in OFFICIAL_DOMAINS.items():
        if domain == base:
            continue
        official_label = domain.split(".")[0]
        d = difflib.SequenceMatcher(None, base_label, official_label).ratio()
        # Сходство именно имени бренда, а не всего домена вместе с TLD.
        # Префикс бренда с добавленным словом/дефисом тоже является типичным typosquatting.
        prefix_spoof = base_label.startswith(official_label + "-") or base_label.startswith(official_label + "_")
        if d >= 0.86 or prefix_spoof or (base_label.replace("-", "") == official_label):
            candidates.append((max(d, 0.85 if prefix_spoof else d), domain, brand))
    return max(candidates, default=None)


def _online_dns_check(host: str, timeout: float = 4.0):
    """Проверяет существование DNS-имени через Google DNS-over-HTTPS; отправляется только hostname."""
    query = urllib.parse.urlencode({"name": host, "type": "A"})
    req = urllib.request.Request("https://dns.google/resolve?" + query,
                                 headers={"accept": "application/dns-json", "user-agent": "JarvisURLCheck/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = json.loads(response.read(65536).decode("utf-8"))
    status = data.get("Status")
    answers = data.get("Answer") or []
    return status == 0 and bool(answers), status, [a.get("data", "") for a in answers[:5]]


def _google_safe_browsing(url: str, timeout: float = 5.0):
    """Опциональная проверка полного URL через Google Safe Browsing v4. Нужен API key."""
    key = os.environ.get("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()
    if not key:
        return "NOT_CONFIGURED", "API-ключ Google Safe Browsing не настроен."
    endpoint = "https://safebrowsing.googleapis.com/v4/threatMatches:find?key=" + urllib.parse.quote(key)
    payload = {
        "client": {"clientId": "jarvis-desktop", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
            "platformTypes": ["WINDOWS"], "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    req = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "User-Agent": "JarvisURLCheck/1.0"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = json.loads(response.read(65536).decode("utf-8"))
    return ("MATCH" if data.get("matches") else "CLEAR"), ("Адрес найден в базе угроз Google Safe Browsing." if data.get("matches") else "Совпадений в Google Safe Browsing не найдено.")


def analyze_url(value, online=True):
    raw = (value or "").strip()
    result = {"risk": "НЕИЗВЕСТНО", "score": 0, "url": raw, "host": "", "findings": [], "online": []}
    if not raw:
        result["findings"].append("Ссылка не введена.")
        return result
    if len(raw) > 4096:
        result["findings"].append("Адрес слишком длинный для безопасного анализа.")
        return result
    if any(ord(c) < 32 for c in raw):
        result["findings"].append("В адресе присутствуют управляющие символы.")
        result["risk"], result["score"] = "ВЫСОКИЙ", 80
        return result
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw):
        raw = "https://" + raw
    try:
        p = urllib.parse.urlsplit(raw)
        if p.scheme.lower() not in ("http", "https"):
            raise ValueError("Разрешены только HTTP и HTTPS.")
        if not p.hostname:
            raise ValueError("Не удалось определить имя сайта.")
        if p.username is not None or p.password is not None:
            result["score"] += 35
            result["findings"].append("Перед именем хоста указаны данные пользователя (возможная маскировка адреса).")
        host_unicode = p.hostname.rstrip(".").lower()
        try:
            ipaddress.ip_address(host_unicode.strip("[]"))
            is_ip = True
        except ValueError:
            is_ip = False
        if is_ip:
            result["score"] += 25
            result["findings"].append("Вместо доменного имени указан IP-адрес.")
            ascii_host = host_unicode
        else:
            ascii_host = host_unicode.encode("idna").decode("ascii").lower()
        result.update({"url": raw, "host": host_unicode, "ascii_host": ascii_host})
        official_domain, brand = _official_match(ascii_host)
        # Unicode confusables: проверяем исходную Unicode-форму, а не только IDNA.
        skeleton = host_unicode.translate(CONFUSABLES)
        if skeleton != host_unicode:
            result["score"] += 55
            result["findings"].append("В домене найдены символы Unicode, визуально похожие на латинские буквы.")
        if "xn--" in ascii_host:
            result["score"] += 35
            result["findings"].append("Домен содержит Punycode (IDN); визуально похожие символы требуют проверки.")
        if official_domain:
            result["findings"].append(f"Официальный домен распознан: {brand} ({official_domain}).")
        else:
            look = _brand_lookalike(ascii_host)
            if look:
                ratio, candidate, candidate_brand = look
                result["score"] += 55 if ratio >= 0.90 else 35
                result["findings"].append(f"Домен похож на {candidate_brand} ({candidate}), но не совпадает с официальным доменом.")
            # Поддомен вида youtube.com.fake.example: корневой домен не совпадает.
            for domain, known_brand in OFFICIAL_DOMAINS.items():
                if ascii_host.startswith(domain + "."):
                    result["score"] += 60
                    result["findings"].append(f"{known_brand}: официальный домен находится НЕ в конце адреса; вероятна подмена.")
                    break
        if p.port and p.port not in (80, 443):
            result["score"] += 10
            result["findings"].append(f"Используется нестандартный порт: {p.port}.")
        if ascii_host in SHORTENERS:
            result["score"] += 15
            result["findings"].append("Сокращённая ссылка скрывает конечный адрес; это не доказывает вредоносность.")
        if p.scheme.lower() == "http":
            result["score"] += 5
            result["findings"].append("Используется HTTP без шифрования TLS.")
        if not result["findings"]:
            result["findings"].append("Явных признаков подмены домена не обнаружено.")
        if online and not is_ip:
            try:
                exists, dns_status, ips = _online_dns_check(ascii_host)
                result["online"].append(("DNS", "Домен разрешается в DNS." if exists else f"DNS не подтвердил домен (код {dns_status})."))
                if not exists:
                    result["score"] += 20
            except Exception as exc:
                result["online"].append(("DNS", f"Онлайн-проверка DNS недоступна: {exc.__class__.__name__}."))
            try:
                state, message = _google_safe_browsing(raw)
                result["online"].append(("Google Safe Browsing", message))
                if state == "MATCH":
                    result["score"] += 100
                    result["findings"].append("Google Safe Browsing сообщил о совпадении с угрозой.")
                elif state == "CLEAR":
                    result["findings"].append("Google Safe Browsing: совпадений в проверяемых категориях не найдено.")
            except Exception as exc:
                result["online"].append(("Google Safe Browsing", f"Проверка не выполнена: {exc.__class__.__name__}."))
        score = min(result["score"], 100)
        result["score"] = score
        if score >= 55:
            result["risk"] = "ВЫСОКИЙ"
        elif score >= 25:
            result["risk"] = "ПОДОЗРИТЕЛЬНО"
        elif official_domain and not any("Unicode" in x or "Punycode" in x for x in result["findings"]):
            result["risk"] = "НИЗКИЙ"
        else:
            result["risk"] = "НЕИЗВЕСТНО" if not online else "НИЗКИЙ"
        return result
    except Exception as exc:
        result["risk"] = "НЕИЗВЕСТНО"
        result["findings"].append(f"Не удалось корректно разобрать URL: {exc}")
        return result


def format_report(r):
    lines = [f"Адрес: {r.get('url') or '—'}", f"Домен: {r.get('host') or '—'}",
             f"Оценка: {r.get('risk')} ({r.get('score', 0)}/100)", "Локальный анализ:"]
    lines.extend("• " + x for x in r.get("findings", []))
    if r.get("online"):
        lines.append("Онлайн-проверки:")
        lines.extend(f"• {name}: {detail}" for name, detail in r["online"])
    lines.append("Важно: DNS лишь подтверждает существование домена, а не его легитимность. Safe Browsing требует API-ключа. Отсутствие совпадений не гарантирует безопасность.")
    return "\n".join(lines)
