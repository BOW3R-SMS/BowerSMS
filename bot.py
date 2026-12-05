"""
bot.py — SMSBower MAX bot (single file, TG numbers only).
========================================================
Everything in ONE file: SMSBower client + Telegram checker +
JSON store + handlers + webhook server. Only bot.py +
requirements.txt + countries.json are needed to run it.

v7 (2026-12-05): Prefixes combo screen rebuilt. The /admin ->
Prefixes screen now shows BOTH systems on one screen (bad-prefix
instant return + keep-only) with their lists, counts and ON/OFF
status, all on inline buttons: Add Bad, Add Keep-Only, Test a
Number, per-prefix X remove, Clear Bad / Clear Keep-Only. The add
flow is smart: a prefix that doesn't start with any country dial
code (e.g. "322" instead of "57322") can never match a number, so
the bot warns and offers the fixed versions built from the admin's
added countries' dial codes (countries.json now carries "dial" for
all 202 countries). Test a Number tells the admin exactly what the
bot would do with any number (keep / return + why) before buying.
Root causes of "prefix doesn't work" found by a real-dispatch test
(test_prefix_dispatch.py feeds real Updates through a Dispatcher):
the v3 buttons themselves were fine — the usual causes are (1) a
prefix typed without the country code at the front, and (2) a
redeploy wiping data.json, which also wipes the prefix lists.
The combo screen now says both plainly.

v6 (2026-12-05): countries.json now carries ALL 202 countries
(built from SMSBower's own public page smsbower.app/countries,
whose embedded data has each country's "activate_org_code" — the
same number getNumber takes; spot-checked against the API doc:
Bangladesh 60, India 22, Bermuda 1003, Colombia 33). Name
clean-ups: "Viet nam"->Vietnam, "Lao People`s"->Laos, "Cote
d`Ivoire Ivory Coast"->Ivory Coast, "Korea"->South Korea,
"United States (virtual)"->USA Virtual (short US, not the site's
made-up "UV"); Gibraltar short GI, Niue NU. Russia (code 0) is NOT
on the site page any more but stays in the file from the API doc.

v5 (2026-12-05): Checker Keys inside the bot — /admin -> Checker Keys
lets the admin set the checker auth + API key from Telegram; they are
stored in data.json only (never in code or git), the key value is never
shown back, and the bot tries to delete the message that carried it.
Render env CHECKER_AUTH / CHECKER_API_KEY still wins over the stored
ones and is the permanent place (a redeploy wipes data.json). The
checker call itself is unchanged (http://api.agbots.site:8080/check/,
auth+api_key, status "200", +/bare keys, 3 retries).

v4 (2026-12-05): countries.json — the admin only types a name or a
short (Bangladesh / BD) and the bot reads the SMSBower ID from the
file, no API key and no code typing; anything not in the file falls
back to the live getCountries lookup. Also fixed the REAL getCountries
response shape: the doc's example uses "eng" for the country name, not
"name" — the old matcher silently found nothing on the real API shape
and fell back to asking for the code. The checker matches the proven
checker call (http://api.agbots.site:8080/check/, auth+api_key,
status "200", +number/number/bare-digits keys) plus 3 retries; the
background recolour now waits 30s instead of 15s. NOTE: the checker
still needs CHECKER_AUTH + CHECKER_API_KEY in Render env — without
them every check is CHECK_FAILED by design, and Test Checker in
/admin says so plainly.

v2 (2026-12-05): NO pre-added countries — the store starts EMPTY and
the admin adds every country (button flow or /addcountry). No country
ID is hardcoded anywhere. Flags come from the FlagsEmoji2024 pack
(t.me/addemoji/FlagsEmoji2024): when adding a country the admin may
send that pack's flag emoji and the bot stores its real
custom_emoji_id; otherwise the unicode flag built from the short code
(BD -> 🇧🇩) is used. Main menu is only Buy Number + Profile (balance,
deposit, checker and active numbers live inside Profile). /admin
opens the Admin Panel. Admin Panel has Top Countries (TG) — live
getTopCountriesByService with one-tap add.

v3 (2026-12-05): checker FIXED — the API serves plain HTTP on :8080
(no TLS), so the old https:// default failed every call with an SSL
error and every number came back Check Failed; default is now http://
and a mis-set https env URL is auto-fixed. Parsing now checks the
API's "status":"200" and tries +number / number / bare-digits keys,
with 3 retries per chunk. No price line on the quantity screen
anymore (the real rate is on the number card). Add country by NAME
only — the code is looked up from getCountries (pick buttons if
several match). Prefix filters in /admin -> Prefixes: bad prefixes
are cancelled instantly (setStatus 8) and replaced; keep-only
prefixes keep ONLY those numbers. The diamond emoji is gone
everywhere — Buy buttons use the coin icon now.

SMSBower API (doc: https://smsbower.app/api/?page=client, read 2026-12-05):
  Legacy stubs: GET https://smsbower.page/stubs/handler_api.php
    ?api_key=...&action=getBalance            -> "ACCESS_BALANCE:100.5"
    ?action=getNumberV2  (service, country)   -> JSON {activationId,
      phoneNumber, activationCost, currency, countryCode,
      activationOperator, activationTime, activationEndTime,
      canGetAnotherSms}
    ?action=getStatus    (id)                 -> "STATUS_WAIT_CODE" |
      "STATUS_OK:'123456'" | "STATUS_WAIT_RETRY:<lastCode>" |
      "STATUS_CANCEL"
    ?action=setStatus    (id, status=1|3|6|8)  -> 1=ready, 3=resend,
      6=finish, 8=cancel ("ACCESS_READY" / "ACCESS_RETRY_GET" /
      "ACCESS_ACTIVATION" / "ACCESS_CANCEL", 409 = early-cancel
      denied, <2 min)
    ?action=getActiveActivations / getCountries /
      getServicesList / getTopCountriesByService / getPricesV2 / V3
    Errors as plain text: NO_NUMBERS, NO_BALANCE, BAD_KEY,
    BAD_ACTION, BAD_SERVICE, BAD_COUNTRY, NO_ACTIVATION, BANNED.
  Prices: action=getPrices (NOT deprecated here) -> JSON
    {"<Country>": {"<Service>": {"cost": <Cost>, "count": <Count>}}};
    getPricesV2/V3 give fuller lists (V3 is per-provider).
    Static wallet (deposit!): GET
    https://smsbower.page/api/payment/getActualWalletAddress
    ?api_key=...&coin=usdt&network=tron -> {"wallet_address": "..."}
  Webhook (SMSBower -> bot): POST JSON {activationId, code, text,
    country, phoneFrom, service, receivedAt} — NO `action` field.
    Must answer 200 fast (SMSBower retries after 1 min, then 5 min).
    Webhook IP: 167.235.198.205 — whitelist it.
  Telegram service code is ALWAYS "tg" in this bot — nothing else
  can be bought. Country codes are SMSBower-internal numeric ids
  (Bangladesh = 60, India = 22, USA virtual = 12, Russia = 0) —
  NOT dialling codes. Admin adds more countries from Telegram.

Telegram checker (api.agbots.site:8080):
  POST /check/  {"auth","api_key","phone_numbers":[...]}
  -> {"status":"200","result_obj":{phone: status}} where status is
  Fresh / Registered / Banned / Locked / Failed. Needs env
  CHECKER_URL / CHECKER_AUTH / CHECKER_API_KEY. If not set, the
  checker reports CHECK_FAILED and the bot says so honestly —
  it never guesses Fresh.

Storage: NO database. One JSON file (data.json) next to bot.py,
in-memory dict + asyncio lock + atomic save (temp + os.replace).
Redeploy on Render wipes data.json (fresh filesystem per deploy)
— same honest limit as the no-DB checker bot.

Secrets: BOT_TOKEN / CHECKER_* come ONLY from env vars (Render >
Environment). NEVER put a token in this file. ADMIN_ID defaults
to 7266067201, overridable with env ADMIN_ID.
"""
import asyncio
import html
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import aiohttp
from aiohttp import web

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    CopyTextButton,
    DisabledButton,
    InlineKeyboardButton,
    Message,
    ReplyKeyboardRemove,
)
from aiogram.utils.chat_action import ChatActionSender
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
)

# ---------------------------------------------------------------- config
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "7266067201"))
OTP_LOG_GROUP_ID = int(os.getenv("OTP_LOG_GROUP_ID", "0") or "0")
PORT = int(os.getenv("PORT", "8080"))
CHECKER_URL = os.getenv("CHECKER_URL", "http://api.agbots.site:8080/check/")
CHECKER_AUTH = os.getenv("CHECKER_AUTH", "")
CHECKER_API_KEY = os.getenv("CHECKER_API_KEY", "")

TG_SERVICE = "tg"          # ONLY Telegram numbers are ever bought
BD_TZ = ZoneInfo("Asia/Dhaka")
BASE_URL = "https://smsbower.page/stubs/handler_api.php"
WALLET_URL = "https://smsbower.page/api/payment/getActualWalletAddress"
SMSBOWER_WEBHOOK_IPS = {"167.235.198.205"}

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

FRIENDLY_ERRORS = {
    "NO_NUMBERS": "No numbers available right now — try again in a moment.",
    "NO_BALANCE": "Insufficient SMSBower balance — please recharge.",
    "BAD_ACTION": "SMSBower rejected the request (bad action).",
    "BAD_KEY": "Invalid SMSBower API key.",
    "BAD_SERVICE": "Incorrect service name.",
    "BAD_COUNTRY": "Incorrect country.",
    "BAD_STATUS": "Invalid activation status for this action.",
    "NO_ACTIVATION": "Activation not found — it may have expired.",
    "EARLY_CANCEL_DENIED": "Cannot cancel within the first 2 minutes.",
    "BANNED": "This SMSBower account is banned.",
    "PREFIX_REJECTED": "Number prefix filtered — no matching numbers right now.",
}

# ------------------------------------------------------- premium emoji IDs
# VERIFIED IDs only — from the published curated list
# github.com/abbosahmad/telegram-premium-emojis
# (RestrictedEmoji colourful pack + TgAndroidIcons flat pack).
# A few slots keep the verified IDs from the original bot
# (key, lock, ban, siren — no match in the packs).
# The 'flag' id is the old Colombia flag — kept only for compat,
# it must NEVER be used for a country (see flag helpers below).
# An ID is only proven by seeing it render in Telegram; if any icon
# shows blank, report which button and that ID gets swapped.
# <tg-emoji> inner text MUST be a real emoji or Telegram rejects
# the message with ENTITY_TEXT_INVALID.
EMOJI_IDS = {
    "user": "5373012449597335010", "id": "5422683699130933153",
    "clock": "5451732530048802485", "chart": "5431577498364158238",
    "tick": "5427009714745517609", "cross": "5465665476971471368",
    "warn": "5258474669769497337", "card": "5258260149037965799",
    "box": "5199749070830197566", "plane": "5445284980978621387",
    "back": "5877536313623711363", "home": "5807868868886009920",
    "refresh": "5260687119092817530",
    "trash": "5258130763148172425", "settings": "5258420634785947640",
    "sparkles": "5472164874886846699", "coin": "5379600444098093058",
    "fire": "5420315771991497307", "star": "5435957248314579621",
    "flag": "5294010206974397371", "key": "5193070340850327783",
    "lock": "6334379984760604198", "ban": "5280803324273115630",
    "siren": "5395695537687123235", "trophy": "5409008750893734809",
    "celebration": "5436040291507247633", "crown": "5467406098367521267",
    "energy": "5431449001532594346", "search": "5451646465698205836",
}
_FALLBACK = {
    "user": "👤", "id": "🪪", "flag": "🇨🇴", "clock": "⏳",
    "chart": "📊", "tick": "✅", "cross": "❌", "warn": "⚠️",
    "card": "💳", "box": "🎁", "key": "🔑", "lock": "🔒",
    "ban": "🚫", "plane": "🚀", "siren": "🚨", "back": "⬅️",
    "home": "🏠", "refresh": "🔄", "trash": "🗑️",
    "settings": "⚙️", "sparkles": "✨", "coin": "🪙", "fire": "🔥",
    "star": "⭐️", "trophy": "🏆", "celebration": "🎉",
    "crown": "👑", "energy": "⚡️", "search": "🔍",
}


def tg(name: str) -> str:
    return f'<tg-emoji emoji-id="{EMOJI_IDS[name]}">{_FALLBACK[name]}</tg-emoji>'


E_USER, E_ID, E_FLAG, E_CLOCK = tg("user"), tg("id"), tg("flag"), tg("clock")
E_CHART, E_TICK, E_CROSS, E_WARN = tg("chart"), tg("tick"), tg("cross"), tg("warn")
E_CARD, E_BOX, E_KEY, E_LOCK = tg("card"), tg("box"), tg("key"), tg("lock")
E_BAN, E_PLANE, E_SIREN, E_BACK = tg("ban"), tg("plane"), tg("siren"), tg("back")
E_HOME, E_REFRESH = tg("home"), tg("refresh")
E_TRASH, E_SETTINGS, E_SPARK = tg("trash"), tg("settings"), tg("sparkles")
E_COIN, E_FIRE, E_STAR = tg("coin"), tg("fire"), tg("star")
E_TROPHY, E_CELEB, E_CROWN = tg("trophy"), tg("celebration"), tg("crown")
E_SEARCH, E_ENERGY = tg("search"), tg("energy")

# ------------------------------------------------------- country flags
# The FlagsEmoji2024 pack (t.me/addemoji/FlagsEmoji2024) has one custom
# emoji per country flag, but Telegram publishes NO list of its
# custom_emoji_ids — they can only be read from a message that contains
# the emoji. So flags work two ways, and no ID is ever invented:
#  1. Unicode flag: built from the country's 2-letter short code
#     (BD -> 🇧🇩). Works for EVERY country, zero hardcoding.
#  2. Pack flag: when adding a country, the admin may send the flag
#     emoji from the FlagsEmoji2024 pack; the bot reads its real
#     custom_emoji_id from the message and stores it on the country.
#     Buttons then use that animated pack emoji; everything else
#     falls back to the unicode flag.
def flag_char(short: str) -> str:
    """'BD' -> '🇧🇩'. Two regional-indicator letters; '' if not 2 letters."""
    s = re.sub(r"[^A-Za-z]", "", str(short or ""))[:2].upper()
    if len(s) != 2:
        return ""
    return "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in s)


def flag_tag(country: dict | None) -> str:
    """<tg-emoji> with the stored pack flag, else the plain unicode flag."""
    if not country:
        return ""
    fid = str(country.get("flag_id") or "")
    uni = flag_char(country.get("short") or "")
    if fid and uni:
        return f'<tg-emoji emoji-id="{html.escape(fid)}">{uni}</tg-emoji>'
    return uni


def country_button(country: dict, text: str, **kw) -> dict:
    """Inline-button kwargs with the country's flag: the stored pack
    emoji as the button icon when present, otherwise the unicode flag
    in front of the text. `kw` (callback_data, style, ...) wins."""
    fid = str((country or {}).get("flag_id") or "")
    if fid:
        d: dict = {"text": text, "icon_custom_emoji_id": fid, "style": "primary"}
    else:
        flag = flag_char((country or {}).get("short") or "")
        d = {"text": (f"{flag} {text}" if flag else text), "style": "primary"}
    d.update(kw)
    return d

DIV = "━━━━━━━━━━━━━━━━━━━━"
DIV_THIN = "────────────────────"


def header(title: str, emoji_name: str = "box", tag: str | None = None) -> str:
    icon = tag if tag else tg(emoji_name)
    return f"{icon} <b>{html.escape(title)}</b>\n{DIV}\n"


def money(amount) -> str:
    try:
        return f"${float(amount):.3f}"
    except Exception:
        return "$0.000"


# ---------------------------------------------------------------- JSON store
STORE_LOCK = asyncio.Lock()
STORE = {
    # NO default countries. The store starts EMPTY — the admin adds
    # every country (Admin Panel -> Add Country, or /addcountry).
    # No country ID is hardcoded anywhere in this file.
    "countries": [],
    "users": {},
    "activations": {},
    # Prefix filters (admin sets them in /admin -> Prefixes):
    #  blacklist — a number starting with one of these is cancelled
    #    instantly (setStatus 8) and replaced;
    #  whitelist — when non-empty, ONLY numbers starting with one of
    #    these are kept; everything else is cancelled instantly.
    # Prefixes are digit strings WITH the country code, e.g. 57322.
    "prefix_blacklist": [],
    "prefix_whitelist": [],
    # Checker keys the admin sets inside the bot (/admin -> Checker
    # Keys). Render env CHECKER_AUTH / CHECKER_API_KEY always wins over
    # these; they live in data.json only (never in code or git) and
    # reset on redeploy, like everything else in the store.
    "checker": {"auth": "", "api_key": ""},
    "settings": {"maintenance": "0", "max_price": "0.145", "operator": "any"},
}


def _load_store_sync():
    global STORE
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for k in ("countries", "users", "activations", "settings",
                      "prefix_blacklist", "prefix_whitelist", "checker"):
                if k in data and isinstance(data[k], type(STORE[k])):
                    STORE[k] = data[k]
            # NOTE: no fallback defaults here on purpose — an empty
            # countries list stays empty until the admin adds one.
    except FileNotFoundError:
        pass
    except (json.JSONDecodeError, OSError) as e:
        logging.warning(f"data.json corrupt/unreadable ({e}) — starting fresh")
        try:
            os.replace(DATA_FILE, DATA_FILE + ".corrupt")
        except OSError:
            pass


async def save_store():
    async with STORE_LOCK:
        tmp = DATA_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(STORE, f, ensure_ascii=False, indent=2)
        os.replace(tmp, DATA_FILE)


def get_countries() -> list:
    return sorted(STORE["countries"], key=lambda c: str(c.get("name", "")))


def find_country(code) -> dict | None:
    try:
        code = int(code)
    except (TypeError, ValueError):
        return None
    for c in STORE["countries"]:
        if int(c.get("code", -1)) == code:
            return c
    return None


def norm_prefix(raw) -> str:
    """A prefix as digits only ('+57 322' -> '57322')."""
    return re.sub(r"[^\d]", "", str(raw or ""))


def prefix_decision(phone: str) -> tuple[str, str | None]:
    """Decide what to do with a freshly bought number.
    Returns ("ok", None) | ("blacklist", matched) | ("whitelist", None).
    Blacklist wins over whitelist. A prefix matches the START of the
    phone's digits (country code included, e.g. 57322)."""
    digits = norm_prefix(phone)
    for p in STORE.get("prefix_blacklist", []):
        pp = norm_prefix(p)
        if pp and digits.startswith(pp):
            return "blacklist", pp
    wl = [norm_prefix(p) for p in STORE.get("prefix_whitelist", [])]
    wl = [p for p in wl if p]
    if wl and not any(digits.startswith(p) for p in wl):
        return "whitelist", None
    return "ok", None


def get_setting(key: str, default: str = "") -> str:
    return str(STORE["settings"].get(key, default))


async def set_setting(key: str, value: str):
    STORE["settings"][key] = str(value)
    await save_store()


def ensure_user(uid: int, username=None, full_name=None, is_approved: int = 0) -> dict:
    key = str(uid)
    u = STORE["users"].get(key)
    if not u:
        u = {"user_id": uid, "username": username, "full_name": full_name,
             "api_key": "", "deposit_address": "", "deposit_network": "",
             "is_banned": 0, "is_approved": is_approved, "expiry_date": "",
             "total_purchased": 0, "total_otps": 0, "created_at": ""}
        STORE["users"][key] = u
    else:
        if username:
            u["username"] = username
        if full_name:
            u["full_name"] = full_name
    return u


def get_user(uid: int) -> dict | None:
    return STORE["users"].get(str(uid))


# ------------------------------------------------------- SMSBower client
class SMSBowerError(Exception):
    def __init__(self, code: str, detail: str = ""):
        self.code = code
        self.detail = detail or FRIENDLY_ERRORS.get(code, code)
        super().__init__(f"{code}: {self.detail}")


class SMSBowerClient:
    def __init__(self, api_key: str):
        self.api_key = (api_key or "").strip().strip("\"'").strip()
        self.last_error: str | None = None
        self._session: aiohttp.ClientSession | None = None

    async def _session_get(self):
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 "
                         "Safari/537.36",
                         "Accept": "application/json, text/plain, */*"},
                timeout=aiohttp.ClientTimeout(total=15))
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None

    async def _get(self, action: str, **kwargs):
        self.last_error = None
        params = {"api_key": self.api_key, "action": action}
        params.update({k: v for k, v in kwargs.items() if v is not None})
        try:
            session = await self._session_get()
            async with session.get(BASE_URL, params=params) as resp:
                text = await resp.text()
                if resp.status in (401, 403):
                    self.last_error = "BAD_KEY"
                    return None
                if resp.status == 402:
                    self.last_error = "NO_BALANCE"
                    return None
                if resp.status == 409:
                    self.last_error = "EARLY_CANCEL_DENIED"
                    return None
                if resp.status >= 400:
                    try:
                        d = json.loads(text)
                        self.last_error = str(d.get("title") or d.get("details") or text)[:120]
                    except Exception:
                        self.last_error = text.strip()[:120] or f"HTTP_{resp.status}"
                    return None
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    return text
        except asyncio.TimeoutError:
            self.last_error = "TIMEOUT"
            return None
        except Exception as e:
            self.last_error = "NETWORK_ERROR"
            logging.error(f"SMSBower API error ({action}): {e}")
            return None

    async def get_balance(self) -> float | None:
        res = await self._get("getBalance")
        if isinstance(res, str):
            s = res.strip()
            if s.startswith("ACCESS_BALANCE:"):
                try:
                    return float(s.split(":", 1)[1].strip())
                except ValueError:
                    return None
            if s in FRIENDLY_ERRORS:
                self.last_error = s
                return None
            try:
                return float(s)
            except ValueError:
                self.last_error = s[:80]
                return None
        if isinstance(res, dict):
            for key in ("balance",):
                if key in res:
                    try:
                        return float(res[key])
                    except (TypeError, ValueError):
                        pass
            if isinstance(res.get("data"), dict) and "balance" in res["data"]:
                try:
                    return float(res["data"]["balance"])
                except (TypeError, ValueError):
                    pass
            self.last_error = str(res.get("title") or res)[:120]
        return None

    async def get_number(self, service: str, country: int,
                         max_price: float | None = None,
                         provider_ids: str | None = None) -> dict | None:
        params: dict = {"service": service, "country": country}
        if max_price:
            params["maxPrice"] = max_price
        if provider_ids:
            params["providerIds"] = provider_ids
        res = await self._get("getNumberV2", **params)
        if isinstance(res, str):
            self.last_error = res.strip()
            return None
        if not isinstance(res, dict) or "activationId" not in res:
            if isinstance(res, dict):
                self.last_error = str(res.get("title") or res.get("details") or "NO_NUMBERS")
            return None
        return {
            "activationId": str(res["activationId"]),
            "phoneNumber": str(res.get("phoneNumber", "")),
            "activationCost": res.get("activationCost"),
            "cost": res.get("activationCost"),
            "currency": res.get("currency"),
            "country": res.get("countryCode", res.get("country")),
            "service": res.get("serviceCode", res.get("service", service)),
            "activationOperator": res.get("activationOperator"),
            "canGetAnotherSms": bool(res.get("canGetAnotherSms", False)),
        }

    async def get_prices(self, service: str | None = None,
                         country: int | None = None):
        """action=getPrices -> {"<Country>": {"<Service>": {"cost":..,"count":..}}}"""
        params: dict = {}
        if service:
            params["service"] = service
        if country is not None:
            params["country"] = country
        res = await self._get("getPrices", **params)
        return res if isinstance(res, dict) else None

    async def get_tg_price(self, country: int, country_name: str = "") -> float | None:
        """Cheapest TG price for one country from getPrices (flexible keys:
        the doc shows the top key as a country name; be liberal)."""
        data = await self.get_prices(service="tg", country=country)
        if not data:
            return None
        cands = []
        for key, val in data.items():
            if not isinstance(val, dict):
                continue
            if str(key) == str(country) or str(key).lower() == country_name.lower():
                cands.append(val)
        if not cands:
            cands = list(data.values())
        best = None
        for val in cands:
            svc = val.get("tg") or val.get(TG_SERVICE)
            if isinstance(svc, dict) and "cost" in svc:
                try:
                    c = float(svc["cost"])
                except (TypeError, ValueError):
                    continue
                best = c if best is None else min(best, c)
            elif isinstance(svc, dict):
                for v in svc.values():
                    if isinstance(v, dict) and "cost" in v:
                        try:
                            c = float(v["cost"])
                        except (TypeError, ValueError):
                            continue
                        best = c if best is None else min(best, c)
        return best

    async def get_static_wallet(self, coin: str, network: str) -> str | None:
        """Deposit address straight from SMSBower (no manual paste needed):
        GET /api/payment/getActualWalletAddress?api_key&coin&network."""
        try:
            session = await self._session_get()
            async with session.get(
                WALLET_URL,
                params={"api_key": self.api_key, "coin": coin, "network": network},
            ) as resp:
                if resp.status != 200:
                    self.last_error = f"HTTP_{resp.status}"
                    return None
                data = await resp.json(content_type=None)
                addr = (data or {}).get("wallet_address") or (data or {}).get("address")
                return str(addr).strip() if addr else None
        except Exception as e:
            self.last_error = "NETWORK_ERROR"
            logging.error(f"SMSBower wallet error: {e}")
            return None

    async def get_countries(self):
        return await self._get("getCountries")

    async def get_top_countries(self, service: str = "tg"):
        """action=getTopCountriesByService (service=tg only in this bot).
        Response shape varies — see parse_top_countries()."""
        return await self._get("getTopCountriesByService", service=service)

    @staticmethod
    def _parse_status_text(raw: str) -> dict:
        s = (raw or "").strip()
        if s.startswith("STATUS_OK:"):
            code = s.split(":", 1)[1].strip().strip("'\"").strip()
            return {"kind": "ok", "code": code, "raw": s}
        if s.startswith("STATUS_WAIT_RETRY:"):
            return {"kind": "wait_retry", "code": s.split(":", 1)[1].strip(), "raw": s}
        if s == "STATUS_WAIT_RETRY":
            return {"kind": "wait_retry", "code": None, "raw": s}
        if s == "STATUS_WAIT_RESEND":
            return {"kind": "wait_resend", "code": None, "raw": s}
        if s == "STATUS_WAIT_CODE":
            return {"kind": "wait", "code": None, "raw": s}
        if s == "STATUS_CANCEL":
            return {"kind": "cancel", "code": None, "raw": s}
        if s in FRIENDLY_ERRORS:
            return {"kind": "error", "code": None, "raw": s, "error": s}
        return {"kind": "unknown", "code": None, "raw": s}

    async def get_status(self, activation_id: str) -> dict | None:
        res = await self._get("getStatus", id=activation_id)
        if res is None:
            return None
        if isinstance(res, str):
            return self._parse_status_text(res)
        if isinstance(res, dict):
            data = res.get("data") or res
            code = data.get("code") or data.get("smsCode")
            if code:
                return {"kind": "ok", "code": str(code), "raw": json.dumps(res)}
            return {"kind": "wait", "code": None, "raw": json.dumps(res)}
        return {"kind": "unknown", "code": None, "raw": str(res)}

    async def set_status(self, activation_id: str, status: int) -> str | None:
        """SMSBower: 1=ready, 3=resend, 6=finish, 8=cancel. Returns ACCESS_* text."""
        if status not in (1, 3, 6, 8):
            raise ValueError("setStatus only allows 1, 3, 6 or 8 (SMSBower doc)")
        res = await self._get("setStatus", id=str(activation_id), status=status)
        if isinstance(res, str):
            return res.strip()
        if isinstance(res, dict):
            return str(res.get("title") or res.get("status") or "")
        return None

    async def get_active_activations(self):
        res = await self._get("getActiveActivations")
        if isinstance(res, dict):
            return res
        if isinstance(res, str):
            self.last_error = res.strip()
        return None


# ------------------------------------------------------- Telegram checker
def _checker_url() -> str:
    """Checker endpoint. The API serves plain HTTP on :8080 — it has
    NO TLS there, so an https:// URL fails every call with an SSL
    error and every number comes back Check Failed. Fix a mis-set
    env URL silently instead of failing forever."""
    url = (CHECKER_URL or "").strip()
    if url.startswith("https://api.agbots.site:8080"):
        return "http://" + url[len("https://"):]
    return url


def _checker_auth() -> str:
    """Checker auth: Render env first, then the keys the admin set
    inside the bot (/admin -> Checker Keys). Env always wins."""
    return (CHECKER_AUTH or "").strip() or (STORE.get("checker") or {}).get("auth", "")


def _checker_api_key() -> str:
    return (CHECKER_API_KEY or "").strip() or (STORE.get("checker") or {}).get("api_key", "")


def checker_configured() -> bool:
    return bool(_checker_url()) and bool(_checker_api_key())


async def _check_chunk(url: str, auth: str, api_key: str,
                       chunk: list) -> dict:
    """One chunk (<=10 numbers), up to 3 tries. Returns {number: raw}.
    The API answers {"status": "200", "result_obj": {"+880..": "Fresh"}}
    — keys may come with or without '+', so all three forms are tried."""
    last_err = ""
    for attempt in range(3):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as s:
                async with s.post(
                    url,
                    json={"auth": auth, "api_key": api_key,
                          "phone_numbers": chunk},
                    headers={"Content-Type": "application/json"},
                ) as resp:
                    if resp.status != 200:
                        last_err = f"HTTP_{resp.status}"
                        continue
                    data = await resp.json(content_type=None)
            if str(data.get("status")) != "200":
                last_err = f"API_STATUS_{data.get('status')}"
                continue
            res_obj = data.get("result_obj") or data.get("result") or {}
            if isinstance(res_obj, list):
                res_obj = {str(x.get("phone", "")): x.get("status", "")
                           for x in res_obj if isinstance(x, dict)}
            out = {}
            for num in chunk:
                raw = res_obj.get(num)
                if raw is None:
                    raw = res_obj.get(num.lstrip("+"))
                if raw is None:
                    raw = res_obj.get(re.sub(r"[^\d]", "", num))
                out[num] = raw if raw is not None else "CHECK_FAILED"
            return out
        except Exception as e:
            last_err = type(e).__name__
            logging.warning(f"checker chunk attempt {attempt + 1}/3 failed: {e}")
            await asyncio.sleep(0.5 * (attempt + 1))
    logging.warning(f"checker chunk failed after 3 attempts ({last_err})")
    return {num: "CHECK_FAILED" for num in chunk}


async def check_telegram_numbers(phone_numbers: list) -> dict:
    """Check Telegram registration. Returns {number: raw_status}; a
    status of CHECK_FAILED means the API could not be reached or
    answered badly — NEVER a Fresh guess. Keys come back in both
    +<digits> and bare-digits form."""
    if not phone_numbers:
        return {}
    unique, seen = [], set()
    for p in phone_numbers:
        clean = re.sub(r"[^\d]", "", str(p))
        if 7 <= len(clean) <= 16:
            f = f"+{clean}"
            if f not in seen:
                seen.add(f)
                unique.append(f)
    if not unique:
        return {}
    if not checker_configured():
        logging.warning("Telegram checker not configured (CHECKER_URL/API_KEY missing)")
        return {n: "CHECK_FAILED" for n in unique}
    url = _checker_url()
    out: dict = {}
    for i in range(0, len(unique), 10):
        chunk = unique[i:i + 10]
        out.update(await _check_chunk(url, _checker_auth(), _checker_api_key(), chunk))
        await asyncio.sleep(0.1)
    expanded = dict(out)
    for k, v in out.items():
        clean = re.sub(r"[^\d]", "", str(k))
        expanded[clean] = v
        expanded[f"+{clean}"] = v
    return expanded


def format_tg_status(raw_status) -> tuple[str, bool | None]:
    """(badge_text, is_fresh). is_fresh None = unknown — NEVER default Fresh."""
    if raw_status is None:
        return f"{E_WARN} Check Failed", None
    if isinstance(raw_status, bool):
        return (f"{E_TICK} Fresh", True) if not raw_status else \
            (f"{E_CROSS} Registered", False)
    if isinstance(raw_status, dict):
        st = str(raw_status.get("status") or raw_status.get("result")
                 or raw_status.get("msg") or "").strip().lower()
    else:
        st = str(raw_status).strip().lower()
    if not st or "api_error" in st or "check_failed" in st or "error" in st:
        return f"{E_WARN} Check Failed", None
    clean = re.sub(r"^phone_number_", "", st).strip()
    if clean in ("banned", "phone_banned", "ban") or clean.startswith("banned"):
        return f"{E_BAN} Banned", False
    if any(w in clean for w in ("flood", "locked", "lock", "restricted", "2fa", "wait")):
        return f"{E_LOCK} Locked", False
    if clean in ("occupied", "registered", "taken", "used", "true", "1",
                 "phone_number_occupied", "phone_number_registered"):
        return f"{E_CROSS} Registered", False
    if clean in ("unoccupied", "not_registered", "unregistered", "free",
                 "fresh", "available", "false", "0",
                 "phone_number_unoccupied", "phone_number_not_registered"):
        return f"{E_TICK} Fresh", True
    pretty = clean.replace("_", " ").strip().title()
    return f"{E_WARN} {html.escape(pretty)}", None


def checker_report(results: dict) -> str:
    """Pro checker report: Fresh % + bar, grouped sections, BD time."""
    total = len(results)
    groups = {"Fresh": [], "Registered": [], "Banned": [], "Locked": [], "Check Failed": []}
    for phone, raw in results.items():
        badge, is_fresh = format_tg_status(raw)
        if is_fresh is True:
            groups["Fresh"].append(phone)
        elif "Banned" in badge:
            groups["Banned"].append(phone)
        elif "Locked" in badge:
            groups["Locked"].append(phone)
        elif "Registered" in badge:
            groups["Registered"].append(phone)
        else:
            groups["Check Failed"].append(phone)
    fresh = len(groups["Fresh"])
    pct = round(fresh / total * 100) if total else 0
    filled = round(fresh / total * 10) if total else 0
    bar = "█" * filled + "░" * (10 - filled)
    now_bd = datetime.now(BD_TZ).strftime("%d-%m-%Y %I:%M:%S %p BD Time")
    lines = [
        f"{E_SEARCH} <b>Telegram Checker Report</b>",
        DIV, "",
        f"<blockquote>{E_TROPHY} <b>Fresh: {fresh}/{total} ({pct}%)</b>\n{bar}</blockquote>",
        "",
    ]
    icons = {"Fresh": E_TICK, "Registered": E_CROSS, "Banned": E_BAN,
             "Locked": E_LOCK, "Check Failed": E_WARN}
    for name in ("Fresh", "Registered", "Banned", "Locked", "Check Failed"):
        items = groups[name]
        if not items:
            continue
        lines.append(f"{icons[name]} <b>{name} ({len(items)}):</b>")
        show = items if name == "Fresh" else items[:10]
        for ph in show:
            lines.append(f"  <code>{html.escape(str(ph))}</code>")
        if len(items) > 10 and name != "Fresh":
            lines.append(f"  <i>+{len(items) - 10} more</i>")
        lines.append("")
    lines.append(f"{E_CLOCK} <i>{now_bd}</i>")
    lines.append(f"{E_KEY} <i>Tap a number to copy it.</i>")
    return "\n".join(lines)


# ---------------------------------------------------------------- keyboards
# Every button: clean plain text + animated premium emoji icon +
# style colour (success=green, primary=blue, danger=red).
# Buy/confirm/add = green, cancel/ban/reject/back = red, rest = blue.
# <tg-emoji> NEVER goes in button text — only icon_custom_emoji_id.
def _reply(text: str, icon: str, style: str = "primary"):
    return {"text": text, "icon_custom_emoji_id": EMOJI_IDS[icon], "style": style}


def _inline(text: str, icon: str, style: str = "primary", **kw):
    d = {"text": text, "icon_custom_emoji_id": EMOJI_IDS[icon], "style": style}
    d.update(kw)
    return d


def main_reply_menu(is_admin: bool = False):
    """Main menu is ONLY Buy Number + Profile. Everything else
    (balance, deposit, checker, active numbers) lives inside Profile;
    the Admin Panel opens with /admin. `is_admin` is kept for callers."""
    b = ReplyKeyboardBuilder()
    b.button(**_reply("Buy Number", "coin", "success"))
    b.button(**_reply("Profile", "user", "primary"))
    b.adjust(2)
    return b.as_markup(resize_keyboard=True)


def admin_inline_menu() -> object:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Add Country", "tick", "success", callback_data="admin_add_country"))
    b.button(**_inline("Remove Country", "trash", "danger", callback_data="admin_rm_country"))
    b.button(**_inline("Countries List", "box", callback_data="admin_countries"))
    b.button(**_inline("Top Countries (TG)", "chart", callback_data="admin_top_countries"))
    b.button(**_inline("Prefixes", "search", callback_data="admin_prefixes"))
    b.button(**_inline("Test Checker", "refresh", callback_data="admin_test_checker"))
    b.button(**_inline("Checker Keys", "key", callback_data="admin_checker_keys"))
    b.button(**_inline("Stats", "chart", callback_data="admin_stats"))
    b.button(**_inline("Broadcast", "plane", "success", callback_data="admin_broadcast"))
    b.button(**_inline("Ban / Unban", "ban", "danger", callback_data="admin_ban"))
    b.button(**_inline("Buy Config", "settings", callback_data="admin_config"))
    b.button(**_inline("Maintenance", "warn", "danger", callback_data="admin_maintenance"))
    b.button(**_inline("Back", "back", "danger", callback_data="menu_main"))
    b.adjust(2, 2, 2, 2, 2, 2, 1)
    return b.as_markup()


def country_picker_menu() -> object:
    b = InlineKeyboardBuilder()
    for c in get_countries():
        label = f"{c.get('name')} ({c.get('short') or c.get('code')})"
        b.button(**country_button(c, label, callback_data=f"buy_country_{c.get('code')}"))
    b.button(**_inline("Back", "back", "danger", callback_data="menu_main"))
    b.adjust(2)
    return b.as_markup()


def quantity_menu(code: int, price_str: str = "") -> object:
    b = InlineKeyboardBuilder()
    for n in (1, 3, 5, 10):
        b.button(**_inline(f"Buy {n}", "coin", "success",
                           callback_data=f"buy_qty_{code}_{n}"))
    b.button(**_inline("Custom Amount", "sparkles", callback_data=f"buy_custom_{code}"))
    b.button(**_inline("Change Country", "back", callback_data="buy_countries"))
    b.adjust(2, 2, 1, 1)
    return b.as_markup()


STATUS_BUTTONS = {
    "checking": ("Checking...", "clock", "primary"),
    "fresh": ("Fresh", "tick", "success"),
    "registered": ("Registered", "cross", "danger"),
    "banned": ("Banned", "ban", "danger"),
    "locked": ("Locked", "lock", "danger"),
    "unknown": ("Check Failed", "warn", "primary"),
}


def number_action_menu(activation_id: str, status_key: str = "checking",
                       phone: str = "", country: dict | None = None) -> object:
    """The number button IS the status: green=fresh, red=bad, blue=checking.
    One tap copies the number. No status text anywhere — colour is status.
    The button shows the country's own flag (pack emoji if stored,
    else the unicode flag) — never a generic flag."""
    b = InlineKeyboardBuilder()
    if phone:
        num = f"+{str(phone).lstrip('+')}"
        _, _, style = STATUS_BUTTONS.get(status_key, STATUS_BUTTONS["checking"])
        fid = str((country or {}).get("flag_id") or "")
        if fid:
            b.button(text=num, copy_text=CopyTextButton(text=num),
                     icon_custom_emoji_id=fid, style=style)
        else:
            flag = flag_char((country or {}).get("short") or "")
            label = f"{flag} {num}" if flag else num
            b.button(text=label, copy_text=CopyTextButton(text=num), style=style)
    b.button(**_inline("Refresh", "refresh", callback_data=f"refresh_{activation_id}"))
    b.button(**_inline("Cancel", "cross", "danger", callback_data=f"single_cancel_{activation_id}"))
    b.adjust(1, 2) if phone else b.adjust(2)
    return b.as_markup()


def otp_copy_menu(otp_code: str) -> object:
    b = InlineKeyboardBuilder()
    code_str = str(otp_code).strip()
    try:
        b.row(InlineKeyboardButton(text=code_str, copy_text=CopyTextButton(text=code_str),
                                   icon_custom_emoji_id=EMOJI_IDS["key"], style="success"))
    except Exception:
        b.button(**_inline(code_str, "key", callback_data="noop"))
    return b.as_markup()


def otp_waiting_menu(activation_id: str, otp_code: str) -> object:
    """After an OTP: only the code (tap=copy), Refresh, Cancel.
    No Resend button anywhere — a 2nd OTP arrives via poll/webhook/Refresh."""
    b = InlineKeyboardBuilder()
    code_str = str(otp_code).strip()
    try:
        b.row(InlineKeyboardButton(text=code_str, copy_text=CopyTextButton(text=code_str),
                                   icon_custom_emoji_id=EMOJI_IDS["key"], style="success"))
    except Exception:
        b.button(**_inline(code_str, "key", callback_data="noop"))
    b.button(**_inline("Refresh", "refresh", callback_data=f"refresh_{activation_id}"))
    b.button(**_inline("Cancel", "cross", "danger", callback_data=f"single_cancel_{activation_id}"))
    b.adjust(1, 2)
    return b.as_markup()


def active_numbers_menu(activations: list) -> object:
    b = InlineKeyboardBuilder()
    for act in activations[:99]:
        aid = str(act.get("activationId", ""))
        phone = str(act.get("phoneNumber", "Unknown"))
        if aid:
            b.button(**_inline(f"Cancel +{phone}", "ban", "danger",
                               callback_data=f"active_cancel_{aid}"))
    b.button(**_inline("Cancel All Active", "trash", "danger", callback_data="cancel_all_active"))
    b.button(**_inline("Back", "back", "danger", callback_data="menu_main"))
    b.adjust(1)
    return b.as_markup()


def approval_duration_menu(user_id: int) -> object:
    b = InlineKeyboardBuilder()
    b.button(**_inline("1 Day", "clock", callback_data=f"appr_{user_id}_1"))
    b.button(**_inline("3 Days", "clock", callback_data=f"appr_{user_id}_3"))
    b.button(**_inline("7 Days", "clock", callback_data=f"appr_{user_id}_7"))
    b.button(**_inline("30 Days", "clock", callback_data=f"appr_{user_id}_30"))
    b.button(**_inline("Lifetime", "crown", "success", callback_data=f"appr_{user_id}_life"))
    b.button(**_inline("Reject", "cross", "danger", callback_data=f"appr_{user_id}_reject"))
    b.adjust(2, 3, 1)
    return b.as_markup()


def deposit_menu(address: str | None) -> object:
    b = InlineKeyboardBuilder()
    if address:
        addr = str(address).strip()
        try:
            b.row(InlineKeyboardButton(text=addr, copy_text=CopyTextButton(text=addr),
                                       icon_custom_emoji_id=EMOJI_IDS["coin"], style="success"))
        except Exception:
            b.button(**_inline(addr, "coin", callback_data="noop"))
        b.button(**_inline("Change Address", "settings", callback_data="deposit_change"))
        b.button(**_inline("Check Balance", "card", "success", callback_data="deposit_balance"))
    else:
        b.button(**_inline("Get Deposit Address", "coin", "success", callback_data="deposit_save"))
    b.button(text="Open SMSBower Top-Up", url="https://smsbower.app",
             icon_custom_emoji_id=EMOJI_IDS["plane"], style="primary")
    b.button(**_inline("Back", "back", "danger", callback_data="menu_main"))
    b.adjust(1, 2, 1, 1) if address else b.adjust(1, 1, 1)
    return b.as_markup()


def deposit_api_menu() -> object:
    """Deposit address comes from the SMSBower API itself — pick a coin."""
    b = InlineKeyboardBuilder()
    b.button(**_inline("USDT — TRON (TRC20)", "coin", "success",
                       callback_data="deposit_api_usdt_tron"))
    b.button(**_inline("TRX — TRON", "coin", callback_data="deposit_api_trx_tron"))
    b.button(**_inline("Save Manually Instead", "key", callback_data="deposit_manual"))
    b.button(**_inline("Back", "back", "danger", callback_data="deposit_show"))
    b.adjust(1, 1, 1, 1)
    return b.as_markup()


def deposit_network_menu() -> object:
    b = InlineKeyboardBuilder()
    b.button(**_inline("USDT TRC20", "coin", "success", callback_data="deposit_network_usdt_trc20"))
    b.button(**_inline("USDT ERC20", "coin", callback_data="deposit_network_usdt_erc20"))
    b.button(**_inline("BTC", "coin", callback_data="deposit_network_btc"))
    b.button(**_inline("ETH", "coin", callback_data="deposit_network_eth"))
    b.button(**_inline("LTC", "coin", callback_data="deposit_network_ltc"))
    b.button(**_inline("Back", "back", "danger", callback_data="deposit_show"))
    b.adjust(2, 2, 1, 1)
    return b.as_markup()


def remove_country_menu() -> object:
    b = InlineKeyboardBuilder()
    for c in get_countries():
        b.button(**country_button(c, f"Remove {c.get('name')}", style="danger",
                                  callback_data=f"rm_country_{c.get('code')}"))
    b.button(**_inline("Back", "back", "danger", callback_data="admin_panel"))
    b.adjust(1)
    return b.as_markup()


def config_menu(max_price: float) -> object:
    b = InlineKeyboardBuilder()
    b.button(**_inline(f"Max Price: ${max_price:.3f}", "card",
                       callback_data="cfg_set_price"))
    b.button(**_inline("Back", "back", "danger", callback_data="admin_panel"))
    b.adjust(1, 1)
    return b.as_markup()


def back_button(callback_data: str = "menu_main") -> object:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Back", "back", "danger", callback_data=callback_data))
    return b.as_markup()


# ---------------------------------------------------------------- states
class BotStates(StatesGroup):
    waiting_for_api_key = State()
    waiting_for_bulk_amount = State()
    waiting_for_check_numbers = State()
    waiting_for_deposit_address = State()
    waiting_for_ban_id = State()
    waiting_for_broadcast = State()
    waiting_for_max_price = State()
    waiting_for_country_name = State()
    waiting_for_country_code = State()
    waiting_for_country_short = State()
    waiting_for_country_flag = State()
    waiting_for_country_pick = State()
    waiting_for_top_short = State()
    waiting_for_blacklist_prefix = State()
    waiting_for_whitelist_prefix = State()
    waiting_for_prefix_test = State()
    waiting_for_checker_auth = State()
    waiting_for_checker_key = State()


# ---------------------------------------------------------------- access
def parse_expiry(exp):
    if exp is None:
        return None
    if isinstance(exp, datetime):
        return exp if exp.tzinfo else exp.replace(tzinfo=timezone.utc)
    s = str(exp).strip()
    if not s:
        return None
    if s.upper() == "LIFETIME":
        return "LIFETIME"
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            d = datetime.strptime(s, fmt)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def mask_key(api_key: str | None) -> str:
    if not api_key:
        return "<i>Not Set</i>"
    return f"<code>{html.escape(str(api_key)[:4])}••••</code>"


async def check_allowed(user_id: int) -> tuple[bool, str]:
    if user_id == ADMIN_ID:
        return True, ""
    user = get_user(user_id)
    if not user:
        return False, "not_registered"
    if user.get("is_banned"):
        return False, "banned"
    if not user.get("is_approved"):
        return False, "not_approved"
    exp = user.get("expiry_date")
    if exp and str(exp).upper() != "LIFETIME":
        parsed = parse_expiry(exp)
        if isinstance(parsed, datetime) and datetime.now(timezone.utc) > parsed:
            user["is_approved"] = 0
            await save_store()
            return False, "expired"
        if parsed is None:
            logging.warning(f"Unparsable expiry_date for user {user_id}: {exp!r}")
    if get_setting("maintenance", "0") == "1":
        return False, "maintenance"
    return True, ""


async def deny_if_needed(message_or_callback, user_id: int) -> bool:
    allowed, reason = await check_allowed(user_id)
    if allowed:
        return False
    texts = {
        "banned": f"{E_BAN} You are banned from using this bot.",
        "not_approved": f"{E_LOCK} <b>Access Restricted!</b>\n\nThis is a private paid bot.",
        "expired": f"{E_WARN} <b>Your Subscription Has Expired!</b>\n\nPlease contact Admin to renew.",
        "maintenance": f"{E_WARN} Bot is under maintenance. Contact Admin.",
        "not_registered": f"{E_LOCK} Please send /start first.",
    }
    text = texts.get(reason, f"{E_LOCK} Access denied.")
    try:
        if isinstance(message_or_callback, Message):
            await message_or_callback.answer(text, parse_mode="HTML")
        else:
            await message_or_callback.answer(text, show_alert=True)
    except Exception:
        pass
    return True


def get_active_max_price() -> float:
    try:
        return float(get_setting("max_price", "0.145"))
    except (TypeError, ValueError):
        return 0.145


def bump_daily_otp(user_id: int) -> int:
    user = get_user(user_id)
    if not user:
        return 1
    today = datetime.now(BD_TZ).strftime("%Y-%m-%d")
    daily = user.get("daily_otps") or {}
    if daily.get("date") != today:
        daily = {"date": today, "count": 0}
    daily["count"] = int(daily.get("count", 0)) + 1
    user["daily_otps"] = daily
    return daily["count"]


# ---------------------------------------------------------------- top countries
# Short code lookup for one-tap add from Top Countries. Names come from
# the API at runtime — this map only turns a name into its ISO short.
NAME_TO_ISO = {
    "bangladesh": "BD", "india": "IN", "indonesia": "ID", "vietnam": "VN",
    "philippines": "PH", "united states": "US", "usa": "US",
    "usa virtual": "US", "united states virtual": "US", "united kingdom": "GB",
    "uk": "GB", "russia": "RU", "russian federation": "RU", "pakistan": "PK",
    "nepal": "NP", "sri lanka": "LK", "myanmar": "MM", "thailand": "TH",
    "malaysia": "MY", "singapore": "SG", "china": "CN", "japan": "JP",
    "south korea": "KR", "korea": "KR", "turkey": "TR", "turkiye": "TR",
    "ukraine": "UA", "poland": "PL", "germany": "DE", "france": "FR",
    "spain": "ES", "italy": "IT", "netherlands": "NL", "canada": "CA",
    "mexico": "MX", "brazil": "BR", "argentina": "AR", "colombia": "CO",
    "egypt": "EG", "nigeria": "NG", "kenya": "KE", "south africa": "ZA",
    "australia": "AU", "new zealand": "NZ", "iran": "IR", "iraq": "IQ",
    "saudi arabia": "SA", "united arab emirates": "AE", "uae": "AE",
    "kazakhstan": "KZ", "uzbekistan": "UZ", "cambodia": "KH", "laos": "LA",
}


def parse_top_countries(data) -> list:
    """Normalize getTopCountriesByService response to
    [{code:int, name:str, price:float|None, count:int|None}] in API order.
    Handles a dict keyed by country id, a dict of {name: {...}}, or a
    list of dicts — the doc does not pin the shape down, so be liberal."""
    out = []
    items: list = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, dict):
                items.append((k, v))
            elif isinstance(v, (str, int, float)):
                items.append((k, {"name": str(v)}))
    elif isinstance(data, list):
        for v in data:
            if isinstance(v, dict):
                items.append((v.get("country") or v.get("id") or v.get("code"), v))
    for key, v in items:
        code = None
        for ck in ("country", "countryId", "id", "code"):
            if v.get(ck) is not None:
                try:
                    code = int(v[ck])
                    break
                except (TypeError, ValueError):
                    pass
        if code is None:
            try:
                code = int(key)
            except (TypeError, ValueError):
                continue
        name = str(v.get("name") or v.get("countryName")
                   or v.get("country_name") or key or f"Country {code}")
        price = None
        for pk in ("price", "cost", "minPrice"):
            if v.get(pk) is not None:
                try:
                    price = float(v[pk])
                    break
                except (TypeError, ValueError):
                    pass
        count = None
        for ck in ("count", "cnt", "numbers", "available"):
            if v.get(ck) is not None:
                try:
                    count = int(v[ck])
                    break
                except (TypeError, ValueError):
                    pass
        out.append({"code": code, "name": name, "price": price, "count": count})
    return out


def find_countries_by_name(name: str, data) -> list:
    """Match a country name against a getCountries response.
    Handles {"60": "Bangladesh"} (id->name), {"Bangladesh": 60}
    (name->id), [{"country": 60, "name": "Bangladesh"}] lists, and the
    REAL API shape [{"id": 60, "rus": "...", "eng": "Bangladesh",
    "chn": "..."}] — the doc's example uses "eng", not "name".
    Exact (case-insensitive) matches win; otherwise substring
    matches are returned, in API order."""
    if not name or data is None:
        return []
    want = str(name).strip().lower()
    pairs: list = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, str) and str(k).strip().isdigit():
                pairs.append((int(k), v))
            elif isinstance(k, str) and isinstance(v, (int, str)) \
                    and str(v).strip().isdigit():
                pairs.append((int(v), k))
            elif isinstance(v, dict):
                code = v.get("id") or v.get("country") or v.get("code")
                nm = v.get("name") or v.get("eng") or v.get("country_name") or k
                if code is not None and nm:
                    try:
                        pairs.append((int(code), str(nm)))
                    except (TypeError, ValueError):
                        pass
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                code = item.get("id") or item.get("country") or item.get("code")
                nm = item.get("name") or item.get("eng") or item.get("country_name")
                if code is not None and nm:
                    try:
                        pairs.append((int(code), str(nm)))
                    except (TypeError, ValueError):
                        pass
    exact = [{"code": c, "name": n} for c, n in pairs
             if str(n).strip().lower() == want]
    if exact:
        return exact
    seen: set = set()
    out = []
    for c, n in pairs:
        if want in str(n).strip().lower() and c not in seen:
            seen.add(c)
            out.append({"code": c, "name": n})
    return out


# ---------------------------------------------------------------- country list file
# countries.json sits next to bot.py: [{name, code, short, aliases}].
# The admin only ever types a name or a short (Bangladesh / BD) — the
# bot reads the SMSBower ID from this file first, so adding a country
# needs no API key and no code typing. Anything NOT in the file falls
# back to the live getCountries lookup. The list (202 countries) was
# taken from SMSBower's own public page (smsbower.app/countries),
# whose data carries each country's "activate_org_code" — the same
# number getNumber takes; spot-checked against the API doc
# (Bangladesh 60, India 22, Bermuda 1003, Colombia 33) and the live
# buys. Russia (code 0) is NOT on that page any more but is still in
# the API doc, so it stays. Add more entries any time (redeploy
# after editing); codes are never guessed.
COUNTRIES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "countries.json")


def _load_country_file() -> list:
    """Load countries.json -> [{name, code, short, dial, aliases}].
    Empty on a missing/corrupt file — the API lookup then takes over."""
    try:
        with open(COUNTRIES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []
    out = []
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            try:
                code = int(item.get("code"))
            except (TypeError, ValueError):
                continue
            if not item.get("name"):
                continue
            out.append({"name": str(item["name"]), "code": code,
                        "short": str(item.get("short") or "").upper(),
                        "dial": re.sub(r"[^\d]", "",
                                       str(item.get("dial") or "")),
                        "aliases": [str(a) for a in (item.get("aliases") or [])]})
    return out


COUNTRY_FILE = _load_country_file()


def find_countries_in_file(text: str) -> list:
    """Match a name OR a short code against countries.json.
    "BD" -> Bangladesh (60), "UK" -> United Kingdom (16),
    "Colombia" -> Colombia (33). Exact name/short/alias wins;
    otherwise substring on the name. Returns [{code, name, short}]."""
    want = str(text or "").strip().lower()
    if not want:
        return []
    exact, sub = [], []
    for e in COUNTRY_FILE:
        keys = {str(e["name"]).strip().lower(), e["short"].strip().lower()}
        keys |= {str(a).strip().lower() for a in e.get("aliases", [])}
        keys.discard("")
        item = {"code": e["code"], "name": e["name"], "short": e["short"]}
        if want in keys:
            exact.append(item)
        elif want in str(e["name"]).strip().lower():
            sub.append(item)
    return exact or sub


# ---------------------------------------------------------------- deposit
# SMSBower has NO top-up endpoint — but it DOES give the static wallet
# address via API (getActualWalletAddress), so Deposit fetches the
# user's OWN address from SMSBower instead of asking them to paste it.
# Manual save is only the fallback, with per-network validation
# (wrong-network send is unrecoverable, so bad pastes are rejected).
DEPOSIT_NETWORKS = {
    "usdt_trc20": ("USDT TRC20", r"^T[1-9A-HJ-NP-Za-km-z]{33}$"),
    "usdt_erc20": ("USDT ERC20", r"^0x[0-9a-fA-F]{40}$"),
    "btc": ("BTC", r"^(bc1q[0-9a-z]{38,59}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})$"),
    "eth": ("ETH", r"^0x[0-9a-fA-F]{40}$"),
    "ltc": ("LTC", r"^(ltc1[0-9a-z]{38,59}|L[a-km-zA-HJ-NP-Z1-9]{25,34})$"),
    "trx": ("TRX (TRON)", r"^T[1-9A-HJ-NP-Za-km-z]{33}$"),
}


def validate_deposit_address(network: str, address: str) -> bool:
    entry = DEPOSIT_NETWORKS.get(network)
    if not entry:
        return False
    addr = (address or "").strip()
    if not addr or any(c.isspace() for c in addr):
        return False
    return re.match(entry[1], addr) is not None


def _deposit_network_label(user: dict | None) -> str | None:
    if not user:
        return None
    return DEPOSIT_NETWORKS.get(str(user.get("deposit_network") or ""), (None, ""))[0]


# ---------------------------------------------------------------- cards
def number_card(phone: str, cost_str: str, country: dict | None = None) -> str:
    flag = flag_tag(country)
    lead = f"{flag} " if flag else ""
    return (
        f"{lead}<b>+{html.escape(str(phone))}</b>\n"
        f"{E_CARD} <b>Rate:</b> <b>{html.escape(cost_str)}</b>\n\n"
        f"{E_CLOCK} <b>OTP:</b> <b>Waiting for SMS...</b>"
    )


def otp_card(phone: str, code: str, cost_str: str = "",
             country: dict | None = None) -> str:
    rate = (f"{E_CARD} <b>Rate:</b> <b>{html.escape(cost_str)}</b>\n\n" if cost_str else "")
    flag = flag_tag(country) or E_TICK
    return (
        f"{flag} <b>Number:</b> <code>+{html.escape(str(phone))}</code>\n"
        f"{rate}"
        f"{E_TICK} <b>OTP:</b> <b>{html.escape(str(code))}</b>"
    )


def otp_waiting_card(phone: str, code: str, cost_str: str = "",
                    country: dict | None = None) -> str:
    """Clean card: number + rate + OTP only. No hints here — the
    wrong-code hint lives at the bottom of the order report."""
    return otp_card(phone, code, cost_str, country)


def bulk_report(fresh: int, unfresh: int, unknown: int,
                delivered: int, total: int, returned: int = 0,
                checker_configured: bool = True) -> str:
    lines = [
        f"{E_CELEB} <b>Order Report</b>",
        DIV, "",
        f"{E_TICK} <b>Fresh:</b> <b>{fresh}</b>",
        f"{E_CROSS} <b>Not Fresh:</b> <b>{unfresh}</b>",
    ]
    if unknown:
        lines.append(f"{E_WARN} <b>Check Failed:</b> <b>{unknown}</b>")
    if returned:
        lines.append(f"{E_BACK} <b>Returned (prefix):</b> <b>{returned}</b>")
    lines.append(f"{E_BOX} <b>Delivered:</b> <b>{delivered}/{total}</b>")
    if not checker_configured:
        lines.append("")
        lines.append(f"{E_WARN} <i>Checker not configured — admin must set "
                     "CHECKER_AUTH + CHECKER_API_KEY in Render env, "
                     "or tap Checker Keys in /admin.</i>")
    lines.append("")
    lines.append(f"{E_REFRESH} <i>Wrong code? Tap Refresh on the number "
                 "to check for a new one.</i>")
    return "\n".join(lines)


def deposit_card(address: str | None, network_label: str | None,
                 balance_str: str | None = None) -> str:
    if not address:
        return (
            f"{E_COIN} <b>Deposit</b>\n{DIV}\n\n"
            "No deposit address saved yet.\n\n"
            "Tap below — the bot fetches YOUR static wallet address "
            "straight from SMSBower, then you send crypto to it any "
            "time without opening the site again. The money goes to "
            "<b>your own</b> SMSBower balance."
        )
    bal_line = (f"{E_CARD} <b>Balance:</b> <code>{html.escape(balance_str)}</code>\n"
                if balance_str else "")
    return (
        f"{E_COIN} <b>Deposit</b>\n{DIV}\n\n"
        f"{E_CARD} <b>Network:</b> <b>{html.escape(network_label or '')}</b>\n"
        f"{bal_line}"
        f"{E_CARD} <b>Address:</b> tap below to copy\n\n"
        f"{E_WARN} <i>Send only {html.escape(network_label or '')} "
        f"to this address. Wrong coin or wrong network = money lost.</i>\n"
        f"{E_CLOCK} <i>Credit can take a while. First time, test with "
        f"a small amount, then tap Check Balance.</i>"
    )


def welcome_card() -> str:
    return (
        f"{E_TICK} <b>Welcome to Premium Bot!</b>\n{DIV}\n\n"
        "<blockquote>"
        f"{E_COIN} <b>Telegram</b> numbers — any country\n"
        f"{E_CLOCK} OTP in seconds — fresh numbers only\n"
        f"{E_CARD} Pay only for what you buy"
        "</blockquote>\n\n"
        "Please send your <b>SMSBower API Key</b> to get started:"
    )


def main_menu_text(name: str) -> str:
    n = len(get_countries())
    note = ("No countries added yet — admin adds them from /admin."
            if n == 0 else f"{n} countr{'y' if n == 1 else 'ies'} available.")
    return (
        f"{E_USER} <b>Welcome back, {html.escape(name or 'User')}!</b>\n"
        f"{DIV}\n\n"
        "<blockquote>"
        f"{E_COIN} <b>Buy Number</b> — Telegram numbers\n"
        f"{E_USER} <b>Profile</b> — balance, deposit, checker, active numbers"
        "</blockquote>\n\n"
        f"{E_BOX} <i>{note}</i>\n\n"
        f"{E_PLANE} <i>Choose an option below:</i>"
    )


def country_list_text() -> str:
    countries = get_countries()
    lines = [f"{header('Countries', 'box')}"]
    if not countries:
        lines.append("No countries added yet.\n")
        lines.append(f"{E_SETTINGS} <i>Admin adds a country from /admin → Add Country.</i>")
        return "\n".join(lines)
    for c in countries:
        lines.append(f"{flag_tag(c) or E_BOX} <b>{html.escape(str(c.get('name')))}</b> — "
                     f"code <code>{c.get('code')}</code>"
                     + (f" ({html.escape(str(c.get('short')) )})" if c.get("short") else ""))
    lines.append("")
    lines.append(f"{E_SETTINGS} <i>Admin adds a country with the Add Country button.</i>")
    return "\n".join(lines)


# ---------------------------------------------------------------- OTP engine
router = Router()
global_bot = None


def set_bot_instance(bot):
    global global_bot
    global_bot = bot


def get_bot_instance():
    return global_bot


_last_approval_request: dict = {}

MENU_BUTTONS = [
    "Buy Number", "Check Number", "Active Numbers", "Balance",
    "Deposit", "Profile", "Admin Panel",
]


async def forward_to_log_group(bot, user_id: int, phone: str, aid: str, code: str):
    if not OTP_LOG_GROUP_ID:
        return
    clean_p = str(phone).lstrip("+").strip()
    now_bd_str = datetime.now(BD_TZ).strftime("%d-%m-%Y %I:%M:%S %p BD Time")
    daily_count = bump_daily_otp(user_id)
    await save_store()
    user = get_user(user_id)
    if user:
        name_str = html.escape(str(user.get("full_name") or "User"))
        uname = user.get("username")
        user_mention = f"@{html.escape(uname)}" if uname else "No Username"
        user_label = f"<b>{name_str}</b> ({user_mention})"
    else:
        user_label = "<b>User</b>"
    group_msg = (
        f"{E_USER} <b>User:</b> {user_label}\n"
        f"{E_ID} <b>User ID:</b> <code>{user_id}</code>\n\n"
        f"{E_BOX} <b>Number:</b> <code>+{html.escape(clean_p)}</code>\n"
        f"{E_CARD} <b>Activation ID:</b> <code>{html.escape(str(aid))}</code>\n\n"
        f"{E_CLOCK} <b>Time:</b> {now_bd_str}\n"
        f"{E_CHART} <b>Today OTPs:</b> <b>{daily_count}</b>"
    )
    try:
        await bot.send_message(OTP_LOG_GROUP_ID, group_msg,
                               reply_markup=otp_copy_menu(code), parse_mode="HTML")
    except Exception as e:
        logging.error(f"Failed to post in OTP log group {OTP_LOG_GROUP_ID}: {e}")


async def deliver_otp(bot, user_id: int, phone: str, aid: str,
                      code: str, cost_str: str = "") -> bool:
    """Deliver ONE OTP. Dedup is per-CODE (last_otp): the same code is
    never sent twice, but a DIFFERENT 2nd code is delivered normally.
    The activation is NOT finished on the 1st OTP (no setStatus 6)."""
    row = STORE["activations"].get(str(aid))
    if not row or int(row.get("user_id", -1)) != user_id:
        return False
    if str(row.get("last_otp") or "") == str(code):
        return False
    row["last_otp"] = str(code)
    phone = row.get("phone") or phone
    cost_str = row.get("cost") or cost_str or ""
    msg_id = row.get("message_id")
    user = get_user(user_id)
    if user:
        user["total_otps"] = int(user.get("total_otps", 0)) + 1
    await save_store()

    text = otp_waiting_card(phone, code, cost_str, find_country(row.get("country")))
    menu = otp_waiting_menu(str(aid), code)
    try:
        if msg_id:
            await bot.edit_message_text(text=text, chat_id=user_id, message_id=msg_id,
                                        reply_markup=menu, parse_mode="HTML")
        else:
            await bot.send_message(user_id, text, reply_markup=menu, parse_mode="HTML")
    except Exception as e:
        logging.warning(f"OTP edit failed for {aid}, sending fresh message: {e}")
        try:
            await bot.send_message(user_id, text, reply_markup=menu, parse_mode="HTML")
        except Exception as e2:
            logging.error(f"Failed to deliver OTP for {aid} to {user_id}: {e2}")
            return False
    await forward_to_log_group(bot, user_id, phone, str(aid), code)
    return True


async def auto_cancel_bad_number_worker(client: SMSBowerClient, aid: str,
                                        phone: str, user_id: int):
    """Cancel a bad number AFTER the 2-minute early-cancel window (130s),
    one retry 30s later. If cancel still fails, the number stays saved
    so the user can cancel it manually — never silently deleted."""
    await asyncio.sleep(130)
    for attempt in range(2):
        try:
            r = await client.set_status(aid, 8)
            if isinstance(r, str) and "ACCESS_CANCEL" in r:
                STORE["activations"].pop(str(aid), None)
                await save_store()
                logging.info(f"Auto-cancelled bad number {aid} ({phone})")
                return
        except Exception as e:
            logging.warning(f"Auto-cancel worker error for {aid}: {e}")
        if attempt == 0:
            await asyncio.sleep(30)
    logging.warning(f"Auto-cancel failed for {aid} — leaving it for manual cancel")


async def background_check_and_update(bot, chat_id: int, message_id: int,
                                      aid: str, phone: str, cost_str: str,
                                      client: SMSBowerClient, user_id: int):
    try:
        check_res = await asyncio.wait_for(
            check_telegram_numbers([phone]), timeout=30.0)
    except Exception as e:
        logging.warning(f"Background check error for {phone}: {e}")
        return
    badge, is_fresh = format_tg_status(
        check_res.get(f"+{phone}") if isinstance(check_res, dict) else None)
    if is_fresh is True:
        status_key = "fresh"
    elif is_fresh is False:
        status_key = "banned" if "Banned" in badge else \
            "locked" if "Locked" in badge else "registered"
    else:
        status_key = "unknown"
    row = STORE["activations"].get(aid)
    country = find_country((row or {}).get("country"))
    card_text = number_card(phone, cost_str, country)
    try:
        await bot.edit_message_text(
            text=card_text, chat_id=chat_id, message_id=message_id,
            reply_markup=number_action_menu(aid, status_key=status_key, phone=phone,
                                            country=country),
            parse_mode="HTML")
    except Exception:
        pass
    # Only auto-cancel on a DEFINITE bad result — never on unknown.
    if is_fresh is False and any(x in badge for x in ("Registered", "Banned", "Locked")):
        asyncio.create_task(
            auto_cancel_bad_number_worker(client, aid, phone, user_id))


def _extract_code(raw_code) -> str | None:
    if raw_code is None:
        return None
    text = str(raw_code).strip().strip("'\"")
    match = re.search(r"\b\d{5}\b", text) or re.search(r"\b\d{4,6}\b", text)
    return match.group(0) if match else text


async def _process_webhook_payload(data: dict) -> bool:
    """SMSBower webhook: {activationId, service, text, code, receivedAt}.
    No `action` field. Returns True if an OTP was delivered."""
    aid = data.get("activationId") or data.get("id") or data.get("activation_id")
    if aid is None:
        return False
    aid = str(aid)
    code = _extract_code(data.get("code") or data.get("text") or data.get("sms"))
    if not code:
        return False
    row = STORE["activations"].get(aid)
    if not row:
        return False
    bot = get_bot_instance()
    if not bot:
        return False
    try:
        return await deliver_otp(bot, int(row["user_id"]), row.get("phone") or "",
                                 aid, code, row.get("cost") or "")
    except Exception:
        logging.exception(f"deliver_otp failed in webhook for {aid}")
        return False


async def handle_smsbower_webhook(request):
    """POST /webhook/smsbower — reply 200 FAST, process in background.
    SMSBower retries after 1 min, then 5 min, if it does not get 200."""
    try:
        data = await request.json()
        if not isinstance(data, dict):
            data = {}
    except Exception:
        try:
            data = dict(await request.post())
        except Exception:
            data = {}
    if not data:
        return web.Response(text="OK")
    asyncio.create_task(_process_webhook_payload(data))
    return web.Response(text="OK")


async def poll_sms(bot, chat_id: int, activation_id: str, phone: str,
                   client: SMSBowerClient):
    """Poll getStatus until cancel / timeout (max 20 min from buy).
    Keeps polling AFTER the 1st OTP for a 2nd one (3s before the
    first OTP, 15s after it). A failed delivery NEVER kills the poll."""
    resend_requested = False
    got_first = False
    deadline = time.monotonic() + 20 * 60
    while time.monotonic() < deadline:
        await asyncio.sleep(15 if got_first else 3)
        row = STORE["activations"].get(str(activation_id))
        if not row:
            return
        try:
            res = await client.get_status(activation_id)
        except Exception:
            continue
        if not isinstance(res, dict):
            continue
        kind = res.get("kind")
        if kind == "ok" and res.get("code"):
            try:
                delivered = await deliver_otp(
                    bot, chat_id, phone, activation_id,
                    str(res["code"]), row.get("cost") or "")
            except Exception:
                logging.exception(f"deliver_otp failed in poll for {activation_id}; "
                                  "poll continues")
                delivered = False
            if delivered:
                got_first = True
            continue
        if kind == "cancel":
            STORE["activations"].pop(str(activation_id), None)
            await save_store()
            if not got_first:
                try:
                    await bot.edit_message_text(
                        "Activation cancelled.", chat_id=chat_id,
                        message_id=row.get("message_id"), parse_mode="HTML")
                except Exception:
                    pass
            return
        if kind == "wait_retry" and not resend_requested:
            resend_requested = True
            try:
                await client.set_status(activation_id, 3)
            except Exception:
                pass
        if kind == "error":
            logging.warning(f"getStatus error for {activation_id}: {res.get('raw')}")
            return


async def buy_single_number_process(bot, user_id: int, chat_id: int,
                                    country_id: int,
                                    client: SMSBowerClient,
                                    stats: dict | None = None):
    """Buy ONE TG number. Returns (success, error_message, phone).
    The activation is SAVED before the Telegram message is sent, and
    the cost comes from getNumberV2 (activationCost) — never guessed.
    Prefix filter: a number whose prefix is blacklisted (or not
    whitelisted) is cancelled instantly with setStatus 8 and the buy
    is retried — the user never sees it. `stats["returned"]` counts
    how many were sent back (shown in the Order Report)."""
    active_price = get_active_max_price()
    init_bal = await client.get_balance()
    if init_bal is not None and init_bal < active_price:
        return False, "NO_BALANCE", ""

    res, last_err = None, ""
    for attempt in range(10):
        try:
            res = await asyncio.wait_for(
                client.get_number(service=TG_SERVICE, country=country_id,
                                  max_price=active_price),
                timeout=10.0)
        except asyncio.TimeoutError:
            last_err = "TIMEOUT"
            res = None
        except Exception as e:
            logging.warning(f"get_number error: {e}")
            last_err = "NETWORK_ERROR"
            res = None
        if res and isinstance(res, dict) and res.get("activationId"):
            phone_try = str(res.get("phoneNumber", ""))
            decision, matched = prefix_decision(phone_try)
            if decision != "ok":
                if stats is not None:
                    stats["returned"] = stats.get("returned", 0) + 1
                logging.info(f"prefix {decision} rejected +{phone_try} "
                             f"(matched {matched}) — cancelling instantly")
                try:
                    await client.set_status(str(res["activationId"]), 8)
                except Exception as e:
                    logging.warning(f"prefix cancel failed for "
                                    f"{res['activationId']}: {e}")
                res = None
                last_err = "PREFIX_REJECTED"
                await asyncio.sleep(0.5)
                continue
            break
        last_err = client.last_error or last_err or "NO_NUMBERS"
        if last_err in ("NO_BALANCE", "BAD_KEY"):
            return False, last_err, ""
        if attempt < 9:
            await asyncio.sleep(1.0)
    if not res or not isinstance(res, dict) or "activationId" not in res:
        return False, last_err or "NO_NUMBERS", ""

    aid = str(res["activationId"])
    phone = str(res.get("phoneNumber", "Unknown"))
    cost_val = res.get("activationCost")
    cost_str = money(cost_val) if cost_val is not None else money(active_price)

    STORE["activations"][aid] = {
        "activationId": aid, "user_id": user_id, "phone": phone,
        "message_id": None, "cost": cost_str, "last_otp": "",
        "country": country_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    user = get_user(user_id)
    if user:
        user["total_purchased"] = int(user.get("total_purchased", 0)) + 1
    await save_store()

    try:
        msg = await bot.send_message(
            chat_id, number_card(phone, cost_str, find_country(country_id)),
            reply_markup=number_action_menu(aid, phone=phone,
                                            country=find_country(country_id)),
            parse_mode="HTML")
    except Exception as e:
        logging.error(f"Failed to send number card for {aid}: {e}")
        return True, "", phone
    STORE["activations"][aid]["message_id"] = msg.message_id
    await save_store()
    asyncio.create_task(background_check_and_update(
        bot, chat_id, msg.message_id, aid, phone, cost_str, client, user_id))
    asyncio.create_task(poll_sms(bot, chat_id, aid, phone, client))
    return True, "", phone


# ---------------------------------------------------------------- /start
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
        await state.clear()
        uid = message.from_user.id
        uname = message.from_user.username
        fname = message.from_user.full_name
        is_appr = 1 if uid == ADMIN_ID else 0
        user = ensure_user(uid, uname, fname, is_approved=is_appr)
        if uid == ADMIN_ID:
            user["expiry_date"] = "LIFETIME"
        await save_store()
        if user.get("is_banned"):
            await message.answer(f"{E_BAN} You are banned from using this bot.",
                                 parse_mode="HTML")
            return
        if not user.get("is_approved"):
            await message.answer(
                f"{E_LOCK} <b>Access Restricted!</b>\n\n"
                "This is a private paid bot. Your approval request has been "
                "forwarded to the Admin.",
                parse_mode="HTML", reply_markup=ReplyKeyboardRemove())
            now = time.time()
            if now - _last_approval_request.get(uid, 0) >= 3600:
                _last_approval_request[uid] = now
                bot = get_bot_instance()
                if bot:
                    username_str = f"@{html.escape(uname)}" if uname else "No Username"
                    alert_text = (
                        f"{E_SIREN} <b>New Approval Request!</b>\n\n"
                        f"{E_USER} <b>Name:</b> {html.escape(fname or 'User')}\n"
                        f"{E_PLANE} <b>Username:</b> {username_str}\n"
                        f"{E_CARD} <b>User ID:</b> <code>{uid}</code>\n\n"
                        "Select duration to approve:"
                    )
                    try:
                        await bot.send_message(ADMIN_ID, alert_text,
                                               reply_markup=approval_duration_menu(uid),
                                               parse_mode="HTML")
                    except Exception:
                        pass
            return
        if await deny_if_needed(message, uid):
            return
        if not user.get("api_key"):
            await message.answer(welcome_card(), reply_markup=ReplyKeyboardRemove(),
                                 parse_mode="HTML")
            await state.set_state(BotStates.waiting_for_api_key)
        else:
            await message.answer(main_menu_text(fname),
                                 reply_markup=main_reply_menu(uid == ADMIN_ID),
                                 parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        f"{header('How to use this bot', 'key')}"
        "1. Send your <b>SMSBower API Key</b> (Profile → Change API Key)\n"
        "2. Tap " + E_COIN + " <b>Buy Number</b> → pick a country → pick a quantity\n"
        "3. Wait for the OTP — tap the code to copy it\n"
        "4. " + E_USER + " <b>Profile</b> — balance, deposit, checker &amp; active numbers\n\n"
        f"{E_WARN} Cancel within 2 minutes is blocked by SMSBower — "
        "the bot auto-cancels bad numbers after that.",
        parse_mode="HTML")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Cancelled. Back to the main menu:",
                         reply_markup=main_reply_menu(message.from_user.id == ADMIN_ID),
                         parse_mode="HTML")


@router.message(Command("countries"))
async def cmd_countries(message: Message):
    if await deny_if_needed(message, message.from_user.id):
        return
    await message.answer(country_list_text(), parse_mode="HTML")


@router.message(Command("addcountry"))
async def cmd_addcountry(message: Message, state: FSMContext):
    """Admin one-liner: /addcountry Bangladesh (code looked up from the
    API) or /addcountry Bangladesh | 60 | BD (manual code)."""
    if message.from_user.id != ADMIN_ID:
        return await message.answer("Admin only.")
    raw = (message.text or "").split(None, 1)
    if len(raw) < 2:
        return await message.answer(
            "Usage: <code>/addcountry Name</code> — the code is looked "
            "up from SMSBower — or <code>/addcountry Name | Code | SHORT</code>\n"
            "Example: <code>/addcountry Bangladesh</code>",
            parse_mode="HTML")
    parts = [p.strip() for p in re.split(r"[|,]", raw[1]) if p.strip()]
    if len(parts) == 1:
        # Name only — resolve the code from the API, same as the button flow.
        if len(parts[0]) < 2 or len(parts[0]) > 40:
            return await message.answer("Country name must be 2–40 characters.",
                                        parse_mode="HTML")
        await state.update_data(country_name=parts[0])
        return await _resolve_country_code(message, state, parts[0])
    if len(parts) < 2:
        return await message.answer("Need at least a name and a numeric code.",
                                    parse_mode="HTML")
    try:
        code = int(parts[1])
    except ValueError:
        return await message.answer("Country code must be a number (e.g. 60).",
                                    parse_mode="HTML")
    if find_country(code):
        return await message.answer(f"Code <code>{code}</code> already exists.",
                                    parse_mode="HTML")
    STORE["countries"].append({"name": parts[0], "code": code,
                               "short": (parts[2].upper()[:5] if len(parts) > 2 else ""),
                               "flag_id": ""})
    await save_store()
    await message.answer(f"{E_TICK} <b>Country added!</b>\n\n" + country_list_text(),
                         parse_mode="HTML")


@router.callback_query(F.data.startswith("appr_"))
async def cb_approval_action(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    parts = callback.data.split("_")
    if len(parts) != 3:
        return await callback.answer("Bad callback data", show_alert=True)
    try:
        target_id = int(parts[1])
    except ValueError:
        return await callback.answer("Bad user id", show_alert=True)
    action = parts[2]
    target = ensure_user(target_id)
    if action == "reject":
        target["is_approved"] = 0
        await save_store()
        base = callback.message.html_text or callback.message.text or ""
        try:
            await callback.message.edit_text(
                base + f"\n\n<b>STATUS: REJECTED {E_CROSS}</b>", parse_mode="HTML")
        except Exception:
            pass
        return await callback.answer("User Rejected")
    days_map = {"1": 1, "3": 3, "7": 7, "30": 30, "life": None}
    if action not in days_map:
        return await callback.answer("Unknown duration", show_alert=True)
    days = days_map[action]
    if days is None:
        target["expiry_date"] = "LIFETIME"
    else:
        from datetime import timedelta
        target["expiry_date"] = (datetime.now(timezone.utc) +
                                 timedelta(days=days)
                                 ).strftime("%Y-%m-%d %H:%M:%S")
    target["is_approved"] = 1
    await save_store()
    exp_label = f"{days} Day{'s' if days and days > 1 else ''}" if days else "Lifetime"
    base = callback.message.html_text or callback.message.text or ""
    try:
        await callback.message.edit_text(
            base + f"\n\n<b>STATUS: APPROVED ({exp_label}) {E_TICK}</b>",
            parse_mode="HTML")
    except Exception:
        pass
    await callback.answer(f"Approved for {exp_label}!")
    bot = get_bot_instance()
    if bot:
        try:
            await bot.send_message(
                target_id,
                f"{E_TICK} <b>Congratulations!</b>\n\n"
                f"Your account has been approved by Admin for <b>{exp_label}</b>!\n"
                "Please send your SMSBower API Key to start using the bot:",
                reply_markup=ReplyKeyboardRemove(), parse_mode="HTML")
        except Exception:
            pass


@router.message(BotStates.waiting_for_api_key)
async def process_api_key(message: Message, state: FSMContext):
    if await deny_if_needed(message, message.from_user.id):
        await state.clear()
        return
    text = (message.text or "").strip()
    if text in MENU_BUTTONS:
        await state.clear()
        return await message.answer("Action cancelled.")
    async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
        api_key = text.strip("\"'").strip()
        client = SMSBowerClient(api_key)
        try:
            balance = await client.get_balance()
        finally:
            await client.close()
        if balance is not None:
            user = ensure_user(message.from_user.id)
            user["api_key"] = api_key
            await save_store()
            await state.clear()
            await message.answer(
                f"{E_TICK} <b>API Key saved successfully!</b>\n"
                f"{DIV_THIN}\n"
                f"{E_CARD} Balance: <code>{balance:.4f} USD</code>",
                reply_markup=main_reply_menu(message.from_user.id == ADMIN_ID),
                parse_mode="HTML")
        else:
            await message.answer(
                f"{E_CROSS} Invalid API Key. Please check and try again.",
                parse_mode="HTML")


@router.callback_query(F.data == "menu_main")
async def cb_menu_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    if await deny_if_needed(callback, callback.from_user.id):
        return
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(
        main_menu_text(callback.from_user.full_name),
        reply_markup=main_reply_menu(callback.from_user.id == ADMIN_ID),
        parse_mode="HTML")


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery):
    await callback.answer()


# ---------------------------------------------------------------- profile
@router.message(F.text == "Profile")
async def text_profile(message: Message):
    if await deny_if_needed(message, message.from_user.id):
        return
    async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
        user = get_user(message.from_user.id)
        if not user or not user.get("api_key"):
            return await message.answer("Set your API Key first with /start")
        client = SMSBowerClient(user["api_key"])
        try:
            balance = await client.get_balance()
        finally:
            await client.close()
        bal_str = f"<code>{balance:.4f} USD</code>" if balance is not None else "Error"
        exp_str = html.escape(str(user.get("expiry_date") or "Lifetime"))
        dep_label = _deposit_network_label(user)
        dep_addr = str(user.get("deposit_address") or "")
        dep_line = ""
        if dep_addr and dep_label:
            dep_line = (f"\n{E_COIN} <b>Deposit:</b> {html.escape(dep_label)} "
                        f"<code>{html.escape(dep_addr[:6])}…{html.escape(dep_addr[-4:])}</code>")
        b = InlineKeyboardBuilder()
        b.button(**_inline("Deposit", "coin", "success", callback_data="deposit_show"))
        b.button(**_inline("Check Number", "search", callback_data="profile_check"))
        b.button(**_inline("Active Numbers", "box", callback_data="profile_active"))
        b.button(**_inline("Change API Key", "key", callback_data="profile_change_key"))
        if message.from_user.id == ADMIN_ID:
            b.button(**_inline("Admin Panel", "settings", "danger", callback_data="admin_panel"))
        b.button(**_inline("Back", "back", "danger", callback_data="menu_main"))
        b.adjust(2)
        text = (
            f"{header('Account Profile', 'user')}"
            f"{E_CARD} <b>Balance:</b> {bal_str}\n"
            f"{E_PLANE} <b>Subscription Expiry:</b> <code>{exp_str}</code>\n"
            f"{E_KEY} <b>API Key:</b> {mask_key(user.get('api_key'))}{dep_line}\n"
            f"{E_BOX} <b>Total Purchased:</b> {user.get('total_purchased', 0)}\n"
            f"{E_CHART} <b>Total OTPs:</b> {user.get('total_otps', 0)}"
        )
        await message.answer(text, reply_markup=b.as_markup(), parse_mode="HTML")


@router.callback_query(F.data == "profile_change_key")
async def cb_change_key(callback: CallbackQuery, state: FSMContext):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.message.edit_text(
        "Please send your new SMSBower API Key:", reply_markup=back_button())
    await state.set_state(BotStates.waiting_for_api_key)


# ---------------------------------------------------------------- deposit
async def _show_deposit(message_or_callback, user_id: int,
                        balance_str: str | None = None):
    user = get_user(user_id)
    addr = (user or {}).get("deposit_address") or None
    text = deposit_card(addr, _deposit_network_label(user), balance_str)
    menu = deposit_menu(addr)
    if isinstance(message_or_callback, Message):
        await message_or_callback.answer(text, reply_markup=menu, parse_mode="HTML")
    else:
        try:
            await message_or_callback.message.edit_text(
                text, reply_markup=menu, parse_mode="HTML")
        except Exception:
            await message_or_callback.message.answer(
                text, reply_markup=menu, parse_mode="HTML")


@router.callback_query(F.data.in_({"deposit_show", "deposit_save", "deposit_change", "deposit_manual"}))
async def cb_deposit_start(callback: CallbackQuery, state: FSMContext):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer()
    if callback.data == "deposit_show":
        await state.clear()
        return await _show_deposit(callback, callback.from_user.id)
    if callback.data == "deposit_manual":
        await callback.message.edit_text(
            f"{E_COIN} <b>Deposit — Manual Save</b>\n{DIV}\n\n"
            "Which coin + network is your SMSBower address for?",
            reply_markup=deposit_network_menu(), parse_mode="HTML")
        return
    # Save / Change: fetch the address from the SMSBower API first.
    await callback.message.edit_text(
        f"{E_COIN} <b>Deposit</b>\n{DIV}\n\n"
        "Which coin do you want the wallet address for?\n"
        "The bot fetches YOUR static address from SMSBower — "
        "no need to open the site or paste anything.",
        reply_markup=deposit_api_menu(), parse_mode="HTML")


@router.callback_query(F.data.startswith("deposit_api_"))
async def cb_deposit_api(callback: CallbackQuery, state: FSMContext):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer("Fetching your wallet address...")
    key = callback.data[len("deposit_api_"):]
    coin_map = {"usdt_tron": ("usdt", "tron", "usdt_trc20", "USDT TRC20"),
                "trx_tron": ("trx", "tron", "trx", "TRX (TRON)")}
    if key not in coin_map:
        return await callback.answer("Unknown coin", show_alert=True)
    coin, network, net_key, label = coin_map[key]
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return await callback.answer("Set your API Key first.", show_alert=True)
    client = SMSBowerClient(user["api_key"])
    try:
        addr = await client.get_static_wallet(coin, network)
    finally:
        await client.close()
    if not addr:
        await callback.message.edit_text(
            f"{E_CROSS} Could not fetch the address from SMSBower "
            f"({html.escape(client.last_error or 'unknown error')}).\n\n"
            "You can save it manually instead:",
            reply_markup=deposit_network_menu(), parse_mode="HTML")
        return
    user["deposit_address"] = addr
    user["deposit_network"] = net_key
    await save_store()
    await _show_deposit(callback, callback.from_user.id)


@router.callback_query(F.data.startswith("deposit_network_"))
async def cb_deposit_network(callback: CallbackQuery, state: FSMContext):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer()
    key = callback.data[len("deposit_network_"):]
    if key not in DEPOSIT_NETWORKS:
        return await callback.answer("Unknown network", show_alert=True)
    label = DEPOSIT_NETWORKS[key][0]
    await state.update_data(deposit_network=key)
    await state.set_state(BotStates.waiting_for_deposit_address)
    await callback.message.edit_text(
        f"{E_COIN} <b>Deposit — {html.escape(label)}</b>\n{DIV}\n\n"
        f"Now paste your <b>{html.escape(label)}</b> deposit address "
        "from your SMSBower payment page.\n\n"
        f"{E_WARN} <i>It must be a {html.escape(label)} address — "
        "any other network will be rejected.</i>",
        reply_markup=back_button("deposit_show"), parse_mode="HTML")


@router.message(BotStates.waiting_for_deposit_address)
async def process_deposit_address(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS:
        await state.clear()
        return await message.answer("Deposit cancelled.")
    if await deny_if_needed(message, message.from_user.id):
        await state.clear()
        return
    data = await state.get_data()
    network = str(data.get("deposit_network") or "")
    label = DEPOSIT_NETWORKS.get(network, ("", ""))[0]
    if not label:
        await state.clear()
        return await message.answer(
            "Something went wrong — tap Deposit and pick the network again.",
            reply_markup=main_reply_menu(message.from_user.id == ADMIN_ID),
            parse_mode="HTML")
    addr = text.strip().strip("\"'").strip()
    if not validate_deposit_address(network, addr):
        await message.answer(
            f"{E_CROSS} That does not look like a <b>{html.escape(label)}</b> "
            "address. Check it and paste it again — or tap Back and "
            "pick the right network.",
            parse_mode="HTML")
        return
    user = ensure_user(message.from_user.id)
    user["deposit_address"] = addr
    user["deposit_network"] = network
    await save_store()
    await state.clear()
    await message.answer(
        f"{E_TICK} <b>Deposit address saved!</b>\n\n"
        f"{E_CARD} <b>Network:</b> <b>{html.escape(label)}</b>\n\n"
        "Send crypto to it any time. First time, test with a small "
        "amount, then tap Check Balance to see it arrive.",
        reply_markup=deposit_menu(addr), parse_mode="HTML")


@router.callback_query(F.data == "deposit_balance")
async def cb_deposit_balance(callback: CallbackQuery):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer("Checking balance...")
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return await callback.answer("Set your API Key first.", show_alert=True)
    client = SMSBowerClient(user["api_key"])
    try:
        balance = await client.get_balance()
    finally:
        await client.close()
    if balance is None:
        return await callback.message.answer(
            f"{E_CROSS} Could not fetch balance — try again.",
            parse_mode="HTML")
    await _show_deposit(callback, callback.from_user.id,
                        balance_str=f"${balance:.4f} USD")


# ---------------------------------------------------------------- buying
@router.message(F.text == "Buy Number")
async def text_buy(message: Message):
    if await deny_if_needed(message, message.from_user.id):
        return
    user = get_user(message.from_user.id)
    if not user or not user.get("api_key"):
        return await message.answer("Please send your SMSBower API Key first.")
    if not get_countries():
        return await message.answer(
            f"{E_WARN} <b>No countries added yet.</b>\n"
            "Admin adds countries from /admin → Add Country.",
            parse_mode="HTML")
    await message.answer(
        f"{header('Buy Telegram Number', 'coin')}"
        "Pick a country — <b>Telegram (tg) numbers only</b>:",
        reply_markup=country_picker_menu(), parse_mode="HTML")


@router.callback_query(F.data == "buy_countries")
async def cb_buy_countries(callback: CallbackQuery):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer()
    if not get_countries():
        try:
            await callback.message.edit_text(
                f"{E_WARN} <b>No countries added yet.</b>\n"
                "Admin adds countries from /admin → Add Country.",
                reply_markup=back_button(), parse_mode="HTML")
        except Exception:
            pass
        return
    try:
        await callback.message.edit_text(
            f"{header('Buy Telegram Number', 'coin')}"
            "Pick a country — <b>Telegram (tg) numbers only</b>:",
            reply_markup=country_picker_menu(), parse_mode="HTML")
    except Exception:
        await callback.message.answer(
            "Pick a country:", reply_markup=country_picker_menu(), parse_mode="HTML")


@router.callback_query(F.data.startswith("buy_country_"))
async def cb_buy_country(callback: CallbackQuery):
    allowed, _ = await check_allowed(callback.from_user.id)
    if not allowed:
        await deny_if_needed(callback, callback.from_user.id)
        return
    await callback.answer("Loading price...")
    try:
        code = int(callback.data[len("buy_country_"):])
    except ValueError:
        return await callback.answer("Bad country", show_alert=True)
    country = find_country(code)
    if not country:
        return await callback.answer("Country not found", show_alert=True)
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return await callback.answer("Set your API Key first.", show_alert=True)
    try:
        await callback.message.edit_text(
            f"{header(str(country.get('name')), tag=flag_tag(country) or E_COIN)}"
            f"{E_BOX} How many Telegram numbers do you want?",
            reply_markup=quantity_menu(code), parse_mode="HTML")
    except Exception:
        await callback.message.answer(
            f"{flag_tag(country) or E_COIN} <b>{html.escape(str(country.get('name')))}</b> — how many?",
            reply_markup=quantity_menu(code), parse_mode="HTML")


async def _run_bulk_buy(bot, chat, user_id: int, country_id: int,
                        amount: int, client: SMSBowerClient):
    delivered_phones: list = []
    stats = {"returned": 0}
    for _ in range(amount):
        ok, err, phone = await buy_single_number_process(
            bot, user_id, chat.id, country_id, client, stats=stats)
        if ok and phone:
            delivered_phones.append(phone)
        if err in ("NO_BALANCE", "BAD_KEY"):
            break
        await asyncio.sleep(0.5)
    delivered = len(delivered_phones)
    fresh = unfresh = unknown = 0
    if delivered_phones:
        check_res = await check_telegram_numbers(delivered_phones)
        for ph in delivered_phones:
            _, is_fresh = format_tg_status(check_res.get(f"+{ph}"))
            if is_fresh is True:
                fresh += 1
            elif is_fresh is False:
                unfresh += 1
            else:
                unknown += 1
    await bot.send_message(
        chat.id, bulk_report(fresh, unfresh, unknown, delivered, amount,
                             returned=stats["returned"],
                             checker_configured=checker_configured()),
        parse_mode="HTML")


@router.callback_query(F.data.startswith("buy_qty_"))
async def cb_buy_qty(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 4:
        return await callback.answer("Bad callback data", show_alert=True)
    try:
        code, amount = int(parts[2]), int(parts[3])
    except ValueError:
        return await callback.answer("Bad callback data", show_alert=True)
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer("Buying...")
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return await callback.answer("Set your API Key first.", show_alert=True)
    country = find_country(code)
    name = str(country.get("name")) if country else str(code)
    client = SMSBowerClient(user["api_key"])
    try:
        await callback.message.answer(
            f"{E_COIN} Buying <b>{amount}</b> Telegram number(s) from "
            f"<b>{html.escape(name)}</b>...",
            parse_mode="HTML")
        await _run_bulk_buy(callback.bot, callback.message.chat,
                            callback.from_user.id, code, amount, client)
    finally:
        await client.close()


@router.callback_query(F.data.startswith("buy_custom_"))
async def cb_buy_custom(callback: CallbackQuery, state: FSMContext):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    try:
        code = int(callback.data[len("buy_custom_"):])
    except ValueError:
        return await callback.answer("Bad country", show_alert=True)
    await state.update_data(buy_country=code)
    await state.set_state(BotStates.waiting_for_bulk_amount)
    await callback.answer()
    await callback.message.edit_text(
        f"{header('Bulk Purchase', 'box')}"
        "How many numbers do you want to buy? <b>(1–50)</b>:",
        reply_markup=back_button("buy_countries"), parse_mode="HTML")


@router.message(BotStates.waiting_for_bulk_amount)
async def process_bulk_amount(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS:
        await state.clear()
        return await message.answer("Bulk buy cancelled.")
    try:
        amount = int(text)
        if amount < 1 or amount > 50:
            raise ValueError
    except ValueError:
        await message.answer("Enter a valid number between 1 and 50.")
        return
    data = await state.get_data()
    code = data.get("buy_country")
    await state.clear()
    country = find_country(code)
    if not country:
        return await message.answer("Country not found — pick it again from Buy Number.")
    user = get_user(message.from_user.id)
    if not user or not user.get("api_key"):
        return await message.answer("Please set your API key first.")
    client = SMSBowerClient(user["api_key"])
    try:
        await message.answer(
            f"{E_COIN} Buying <b>{amount}</b> Telegram number(s) from "
            f"<b>{html.escape(str(country.get('name')))}</b>...",
            parse_mode="HTML")
        await _run_bulk_buy(message.bot, message.chat, message.from_user.id,
                            int(code), amount, client)
    finally:
        await client.close()


# ---------------------------------------------------------------- refresh/cancel
@router.callback_query(F.data.startswith("refresh_"))
async def cb_refresh_sms(callback: CallbackQuery):
    """Answer FIRST so the spinner stops instantly, then check SMSBower."""
    aid = callback.data[len("refresh_"):]
    await callback.answer("Checking for OTP...")
    allowed, _ = await check_allowed(callback.from_user.id)
    if not allowed:
        return
    row = STORE["activations"].get(aid)
    if not row:
        return
    if int(row.get("user_id", -1)) != callback.from_user.id and \
            callback.from_user.id != ADMIN_ID:
        return
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return
    client = SMSBowerClient(user["api_key"])
    try:
        try:
            res = await asyncio.wait_for(client.get_status(aid), timeout=8)
        except asyncio.TimeoutError:
            logging.warning(f"Refresh getStatus timed out for {aid}")
            return
    finally:
        await client.close()
    if not isinstance(res, dict):
        return
    if res.get("kind") == "ok" and res.get("code"):
        try:
            await deliver_otp(callback.bot, callback.from_user.id,
                              row.get("phone") or "", aid, str(res["code"]),
                              row.get("cost") or "")
        except Exception:
            logging.exception(f"deliver_otp failed in refresh for {aid}")
    elif res.get("kind") == "cancel":
        STORE["activations"].pop(aid, None)
        await save_store()
        try:
            await callback.message.edit_text("Activation cancelled.", parse_mode="HTML")
        except Exception:
            pass


@router.callback_query(F.data.startswith("single_cancel_"))
async def cb_cancel_single(callback: CallbackQuery):
    aid = callback.data[len("single_cancel_"):]
    if await deny_if_needed(callback, callback.from_user.id):
        return
    row = STORE["activations"].get(aid)
    if not row:
        return await callback.answer("Activation not found — it may be finished or cancelled.",
                                     show_alert=True)
    if int(row.get("user_id", -1)) != callback.from_user.id and \
            callback.from_user.id != ADMIN_ID:
        return await callback.answer("This number is not yours.", show_alert=True)
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return
    client = SMSBowerClient(user["api_key"])
    try:
        res = await client.set_status(aid, 8)
    finally:
        await client.close()
    if isinstance(res, str) and "ACCESS_CANCEL" in res:
        STORE["activations"].pop(aid, None)
        await save_store()
        try:
            await callback.message.edit_text("Cancelled. Balance refunded.", parse_mode="HTML")
        except Exception:
            pass
    elif isinstance(res, str) and "EARLY_CANCEL_DENIED" in res:
        await callback.answer(
            "Cannot cancel within first 2 minutes. Auto-refund worker is active.",
            show_alert=True)
    else:
        err = client.last_error or str(res)
        await callback.answer(f"Error: {err}", show_alert=True)


@router.callback_query(F.data.startswith("active_cancel_"))
async def cb_active_cancel(callback: CallbackQuery):
    aid = callback.data[len("active_cancel_"):]
    if await deny_if_needed(callback, callback.from_user.id):
        return
    row = STORE["activations"].get(aid)
    if not row:
        return await callback.answer("Activation not found.", show_alert=True)
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return
    client = SMSBowerClient(user["api_key"])
    try:
        res = await client.set_status(aid, 8)
    finally:
        await client.close()
    if isinstance(res, str) and "ACCESS_CANCEL" in res:
        STORE["activations"].pop(aid, None)
        await save_store()
        await callback.answer("Cancelled. Balance refunded.")
        try:
            await callback.message.edit_text("Cancelled. Balance refunded.",
                                             parse_mode="HTML")
        except Exception:
            pass
    else:
        await callback.answer(f"Error: {client.last_error or res}", show_alert=True)


@router.callback_query(F.data == "cancel_all_active")
async def cb_cancel_all_active(callback: CallbackQuery):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    user = get_user(callback.from_user.id)
    if not user or not user.get("api_key"):
        return
    acts = [a for a in STORE["activations"].values()
            if int(a.get("user_id", -1)) == callback.from_user.id]
    if not acts:
        return await callback.answer("No active numbers.", show_alert=True)
    await callback.answer(f"Cancelling {len(acts)} numbers...")
    client = SMSBowerClient(user["api_key"])
    done = 0
    try:
        for act in acts:
            try:
                res = await client.set_status(str(act["activationId"]), 8)
                if isinstance(res, str) and "ACCESS_CANCEL" in res:
                    STORE["activations"].pop(str(act["activationId"]), None)
                    done += 1
            except Exception:
                pass
    finally:
        await client.close()
    await save_store()
    try:
        await callback.message.edit_text(
            f"{E_TICK} Cancelled <b>{done}/{len(acts)}</b> number(s).",
            parse_mode="HTML")
    except Exception:
        pass


# ---------------------------------------------------------------- checker
@router.callback_query(F.data == "profile_check")
async def cb_profile_check(callback: CallbackQuery, state: FSMContext):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer()
    await state.set_state(BotStates.waiting_for_check_numbers)
    await callback.message.answer(
        f"{header('Telegram Checker', 'search')}"
        "Paste numbers to check — <b>one per line, up to 20</b>.\n"
        "Example:\n<code>+8801XXXXXXXXX\n+91XXXXXXXXXX</code>",
        parse_mode="HTML")


@router.callback_query(F.data == "profile_active")
async def cb_profile_active(callback: CallbackQuery):
    if await deny_if_needed(callback, callback.from_user.id):
        return
    await callback.answer()
    acts = [a for a in STORE["activations"].values()
            if int(a.get("user_id", -1)) == callback.from_user.id]
    if not acts:
        return await callback.message.answer(
            f"{E_BOX} You have no active numbers.", parse_mode="HTML")
    await callback.message.answer(
        f"{header('Active Numbers', 'box')}"
        f"You have <b>{len(acts)}</b> active number(s). Tap Cancel to refund one:",
        reply_markup=active_numbers_menu(acts), parse_mode="HTML")


@router.message(BotStates.waiting_for_check_numbers)
async def process_check_numbers(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS:
        await state.clear()
        return await message.answer("Checker cancelled.")
    numbers = []
    for chunk in re.split(r"[\s,;]+", text):
        clean = re.sub(r"[^\d]", "", chunk)
        if 7 <= len(clean) <= 16 and f"+{clean}" not in numbers:
            numbers.append(f"+{clean}")
    numbers = numbers[:20]
    if not numbers:
        await message.answer("No valid numbers found — paste numbers like +8801XXXXXXXXX.")
        return
    await state.clear()
    async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
        results = await check_telegram_numbers(numbers)
    if not _checker_api_key():
        await message.answer(
            f"{E_WARN} <b>Checker is not configured on the server.</b>\n"
            "Admin must set CHECKER_AUTH + CHECKER_API_KEY in Render env, "
            "or tap Checker Keys in /admin to set them inside the bot.",
            parse_mode="HTML")
        return
    b = InlineKeyboardBuilder()
    fresh = [p for p, raw in results.items()
             if format_tg_status(raw)[1] is True][:10]
    for ph in fresh:
        b.button(text=str(ph), copy_text=CopyTextButton(text=str(ph)),
                 icon_custom_emoji_id=EMOJI_IDS["tick"], style="success")
    b.button(**_inline("Back", "back", "danger", callback_data="menu_main"))
    b.adjust(1)
    await message.answer(checker_report(results), reply_markup=b.as_markup(),
                         parse_mode="HTML")


# ---------------------------------------------------------------- admin
@router.message(F.text == "Admin Panel")
async def text_admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID:
        return await message.answer("Admin only.")
    await message.answer(
        f"{header('Admin Panel', 'settings')}"
        "Add countries, manage users, broadcast and settings — "
        "all by tapping, no typing needed (except the value itself).",
        reply_markup=admin_inline_menu(), parse_mode="HTML")


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    """/admin opens the Admin Panel (admin only)."""
    if message.from_user.id != ADMIN_ID:
        return await message.answer("Admin only.")
    await state.clear()
    await message.answer(
        f"{header('Admin Panel', 'settings')}"
        "Add countries, manage users, broadcast and settings — "
        "all by tapping, no typing needed (except the value itself).",
        reply_markup=admin_inline_menu(), parse_mode="HTML")


@router.callback_query(F.data == "admin_panel")
async def cb_admin_panel(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await state.clear()
    await callback.answer()
    try:
        await callback.message.edit_text(
            f"{header('Admin Panel', 'settings')}"
            "Add countries, manage users, broadcast and settings.",
            reply_markup=admin_inline_menu(), parse_mode="HTML")
    except Exception:
        await callback.message.answer(
            "Admin Panel:", reply_markup=admin_inline_menu(), parse_mode="HTML")


# --- Add country: name -> code -> short (admin only) ---
@router.callback_query(F.data == "admin_add_country")
async def cb_admin_add_country(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_country_name)
    await callback.message.edit_text(
        f"{header('Add Country', 'tick')}"
        "Send the <b>country name or short name</b> — I'll find its "
        "SMSBower code myself, no code needed.\n"
        "Example: <code>Bangladesh</code> or <code>BD</code>\n\n"
        f"{E_WARN} <i>Send /cancel to stop.</i>",
        reply_markup=back_button("admin_panel"), parse_mode="HTML")


@router.message(BotStates.waiting_for_country_name)
async def process_country_name(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Add country cancelled.")
    if len(text) < 2 or len(text) > 40:
        return await message.answer("Country name must be 2–40 characters. Try again.")
    await state.update_data(country_name=text)
    await _resolve_country_code(message, state, text)


async def _resolve_country_code(message: Message, state: FSMContext, name: str):
    """Name-only add. Order: (1) countries.json — instant, needs no
    API key; (2) live getCountries — for names not in the file;
    (3) manual code entry. One match -> continue; several -> pick
    buttons; none / no key -> fall back to asking for the code."""
    matches = find_countries_in_file(name)
    if matches:
        return await _handle_country_matches(message, state, name, matches)
    user = get_user(ADMIN_ID)
    api_key = (user or {}).get("api_key") or ""
    if not api_key:
        await state.set_state(BotStates.waiting_for_country_code)
        return await message.answer(
            f"{E_TICK} Country: <b>{html.escape(name)}</b>\n\n"
            "No SMSBower API key saved, so I can't look the code up.\n"
            "Send the <b>SMSBower country code</b> (number) — e.g. "
            "Bangladesh <code>60</code>, India <code>22</code>.\n\n"
            f"{E_WARN} <i>This is the SMSBower ID from getCountries — "
            "NOT a phone dialling code.</i>",
            parse_mode="HTML")
    await message.answer(f"{E_CLOCK} Looking up <b>{html.escape(name)}</b> in SMSBower...",
                         parse_mode="HTML")
    client = SMSBowerClient(api_key)
    try:
        data = await client.get_countries()
    except Exception:
        data = None
    finally:
        await client.close()
    matches = find_countries_by_name(name, data) if data is not None else []
    if not matches:
        await state.set_state(BotStates.waiting_for_country_code)
        return await message.answer(
            f"{E_TICK} Country: <b>{html.escape(name)}</b>\n\n"
            "I couldn't find that name in the SMSBower country list — "
            "check the spelling, or send the <b>SMSBower country code</b> "
            "yourself (number, e.g. Bangladesh <code>60</code>).",
            parse_mode="HTML")
    return await _handle_country_matches(message, state, name, matches)


async def _handle_country_matches(message: Message, state: FSMContext,
                                  name: str, matches: list):
    """One match -> straight to the flag step; several -> pick buttons.
    matches are [{code, name, short?}] from the file or the API."""
    if len(matches) == 1:
        m = matches[0]
        code = m["code"]
        if find_country(code):
            await state.clear()
            return await message.answer(
                f"Country <b>{html.escape(m['name'])}</b> (code <code>{code}</code>) "
                "is already added.", parse_mode="HTML")
        await state.update_data(country_code=code)
        return await _after_country_code(message, state, m["name"], code,
                                         short=m.get("short", ""))
    b = InlineKeyboardBuilder()
    for m in matches[:10]:
        b.button(**_inline(f"{m['name']} ({m['code']})", "box",
                           callback_data=f"pickcountry_{m['code']}"))
    b.button(**_inline("Back", "back", "danger", callback_data="admin_panel"))
    b.adjust(1)
    await state.update_data(country_matches=[
        {"code": m["code"], "name": m["name"],
         "short": m.get("short", "")} for m in matches])
    await state.set_state(BotStates.waiting_for_country_pick)
    return await message.answer(
        f"Found <b>{len(matches)}</b> matches for <b>{html.escape(name)}</b> — pick one:",
        reply_markup=b.as_markup(), parse_mode="HTML")


async def _after_country_code(message: Message, state: FSMContext,
                              name: str, code: int, short: str = ""):
    """The code is known — sort the short name, then go to the flag step."""
    short = short or NAME_TO_ISO.get(str(name).strip().lower(), "")
    if short:
        await state.update_data(country_short=short)
        await state.set_state(BotStates.waiting_for_country_flag)
        b = InlineKeyboardBuilder()
        b.button(**_inline("Skip — use unicode flag", "back", callback_data="country_flag_skip"))
        uni = flag_char(short)
        return await message.answer(
            f"{E_TICK} <b>{html.escape(name)}</b> — code <code>{code}</code>, "
            f"short <code>{short}</code>\n\n"
            "Last step — the <b>flag</b>. Send the flag emoji for this country "
            "from the <a href=\"https://t.me/addemoji/FlagsEmoji2024\">FlagsEmoji2024 pack</a> "
            "and I will store its animated emoji.\n\n"
            f"{E_BOX} <i>Or tap Skip — the bot will show the unicode flag "
            f"({uni or '—'}) instead. No flag is ever guessed.</i>",
            reply_markup=b.as_markup(), parse_mode="HTML")
    await state.set_state(BotStates.waiting_for_country_short)
    await message.answer(
        f"{E_TICK} Code: <b>{code}</b>\n\n"
        "Now send a <b>short name</b> (2–3 letters, e.g. <code>BD</code>)\n"
        "or send <code>skip</code> to leave it empty:",
        parse_mode="HTML")


@router.callback_query(F.data.startswith("pickcountry_"))
async def cb_pick_country(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    try:
        code = int(callback.data[len("pickcountry_"):])
    except ValueError:
        return await callback.answer("Bad code", show_alert=True)
    data = await state.get_data()
    name = str(data.get("country_name", ""))
    if not name:
        await state.clear()
        return await callback.message.answer("Start Add Country again.")
    # Short code comes from the PICKED country's name, not the search text.
    short = ""
    for m in (data.get("country_matches") or []):
        try:
            if int(m.get("code", -1)) == code:
                name = str(m.get("name") or name)
                short = str(m.get("short") or "")
                break
        except (TypeError, ValueError):
            continue
    if find_country(code):
        await state.clear()
        return await callback.message.answer(
            f"Code <code>{code}</code> already exists.", parse_mode="HTML")
    await state.update_data(country_code=code)
    await _after_country_code(callback.message, state, name, code, short=short)


@router.message(BotStates.waiting_for_country_code)
async def process_country_code(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Add country cancelled.")
    try:
        code = int(text)
        if code < 0 or code > 99999:
            raise ValueError
    except ValueError:
        return await message.answer("Code must be a number (e.g. 60). Try again.")
    if find_country(code):
        return await message.answer(
            f"Code <code>{code}</code> already exists. Send a different code.")
    await state.update_data(country_code=code)
    data = await state.get_data()
    await _after_country_code(message, state, str(data.get("country_name", "")), code)


@router.message(BotStates.waiting_for_country_short)
async def process_country_short(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Add country cancelled.")
    data = await state.get_data()
    name = str(data.get("country_name", ""))
    code = data.get("country_code")
    if not name or code is None:
        await state.clear()
        return await message.answer("Something went wrong — start Add Country again.")
    short = "" if text.lower() in ("skip", "/skip", "-") else text.upper()[:5]
    await state.update_data(country_short=short)
    await state.set_state(BotStates.waiting_for_country_flag)
    b = InlineKeyboardBuilder()
    b.button(**_inline("Skip — use unicode flag", "back", callback_data="country_flag_skip"))
    uni = flag_char(short)
    await message.answer(
        f"{E_TICK} Short: <b>{html.escape(short or '—')}</b>\n\n"
        "Last step — the <b>flag</b>. Send the flag emoji for this country "
        "from the <a href=\"https://t.me/addemoji/FlagsEmoji2024\">FlagsEmoji2024 pack</a> "
        "and I will store its animated emoji.\n\n"
        f"{E_BOX} <i>Or tap Skip — the bot will show the unicode flag "
        f"({uni or '—'}) instead. No flag is ever guessed.</i>",
        reply_markup=b.as_markup(), parse_mode="HTML")


async def _save_pending_country(state: FSMContext, flag_id: str | None):
    """Save the country from FSM data. Returns (ok, text)."""
    data = await state.get_data()
    name = str(data.get("country_name", ""))
    code = data.get("country_code")
    short = str(data.get("country_short", ""))
    if not name or code is None:
        await state.clear()
        return False, "Something went wrong — start Add Country again."
    STORE["countries"].append({"name": name, "code": int(code), "short": short,
                               "flag_id": flag_id or ""})
    await save_store()
    await state.clear()
    return True, f"{E_TICK} <b>Country added!</b>\n\n" + country_list_text()


@router.message(BotStates.waiting_for_country_flag)
async def process_country_flag(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Add country cancelled.")
    flag_id = None
    for ent in (message.entities or []):
        if getattr(ent, "type", "") == "custom_emoji" and getattr(ent, "custom_emoji_id", ""):
            flag_id = str(ent.custom_emoji_id)
            break
    if not flag_id:
        data = await state.get_data()
        short = str(data.get("country_short", ""))
        low = text.lower()
        if low in ("skip", "/skip"):
            pass  # explicit skip — unicode flag fallback
        elif text.strip() and text.strip() == flag_char(short):
            pass  # a unicode flag was sent — same as skip
        elif text.strip():
            return await message.answer(
                "Send the flag emoji itself (from the FlagsEmoji2024 pack), "
                "or tap Skip. Plain text is not a flag.")
    ok, text_out = await _save_pending_country(state, flag_id)
    await message.answer(text_out, parse_mode="HTML")


@router.callback_query(F.data == "country_flag_skip")
async def cb_country_flag_skip(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    ok, text_out = await _save_pending_country(state, None)
    await callback.message.answer(text_out, parse_mode="HTML")


@router.callback_query(F.data == "admin_rm_country")
async def cb_admin_rm_country(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    try:
        await callback.message.edit_text(
            f"{header('Remove Country', 'trash')}"
            "Tap a country to remove it:",
            reply_markup=remove_country_menu(), parse_mode="HTML")
    except Exception:
        await callback.message.answer("Tap a country to remove it:",
                                      reply_markup=remove_country_menu(),
                                      parse_mode="HTML")


@router.callback_query(F.data.startswith("rm_country_"))
async def cb_rm_country(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    try:
        code = int(callback.data[len("rm_country_"):])
    except ValueError:
        return await callback.answer("Bad country", show_alert=True)
    before = len(STORE["countries"])
    STORE["countries"] = [c for c in STORE["countries"] if int(c.get("code", -1)) != code]
    if len(STORE["countries"]) == before:
        return await callback.answer("Country not found.", show_alert=True)
    await save_store()
    await callback.answer("Country removed.")
    try:
        await callback.message.edit_text(
            f"{E_TRASH} <b>Country removed.</b>\n\n" + country_list_text(),
            reply_markup=back_button("admin_panel"), parse_mode="HTML")
    except Exception:
        pass


@router.callback_query(F.data == "admin_countries")
async def cb_admin_countries(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    try:
        await callback.message.edit_text(
            country_list_text(), reply_markup=back_button("admin_panel"),
            parse_mode="HTML")
    except Exception:
        await callback.message.answer(country_list_text(), parse_mode="HTML")


# --- Top Countries (TG): live from getTopCountriesByService ---
async def _show_top_countries(callback: CallbackQuery, top: list):
    lines = [f"{header('Top Countries — Telegram (tg)', 'chart')}"]
    for i, t in enumerate(top[:15], 1):
        extra = []
        if t.get("price") is not None:
            extra.append(money(t["price"]))
        if t.get("count") is not None:
            extra.append(f"{t['count']} left")
        lines.append(f"<b>{i}.</b> {html.escape(t['name'])} — code <code>{t['code']}</code>"
                     + (f" ({', '.join(extra)})" if extra else ""))
    lines.append("")
    lines.append(f"{E_BOX} <i>Tap a country below to add it in one tap.</i>")
    b = InlineKeyboardBuilder()
    for t in top[:10]:
        if find_country(t["code"]):
            continue  # already added
        short = NAME_TO_ISO.get(str(t["name"]).lower().strip(), "")
        b.button(**country_button({"short": short, "flag_id": ""},
                                  f"Add {t['name']} ({t['code']})",
                                  style="success",
                                  callback_data=f"topadd_{t['code']}"))
    b.button(**_inline("Refresh", "refresh", callback_data="admin_top_countries"))
    b.button(**_inline("Back", "back", "danger", callback_data="admin_panel"))
    b.adjust(1)
    text = "\n".join(lines)
    try:
        await callback.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="HTML")
    except Exception:
        await callback.message.answer(text, reply_markup=b.as_markup(), parse_mode="HTML")


@router.callback_query(F.data == "admin_top_countries")
async def cb_admin_top_countries(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer("Checking top countries…")
    user = get_user(ADMIN_ID)
    if not user or not user.get("api_key"):
        return await callback.message.answer(
            f"{E_WARN} <b>Set your SMSBower API key first</b> (Profile → Change API Key).",
            parse_mode="HTML")
    client = SMSBowerClient(user["api_key"])
    try:
        raw = await client.get_top_countries("tg")
    finally:
        await client.close()
    top = parse_top_countries(raw)
    if not top:
        return await callback.message.answer(
            f"{E_WARN} <b>Could not load top countries.</b> "
            f"({html.escape(str(client.last_error or 'empty response'))})",
            parse_mode="HTML")
    await state.update_data(top_countries=top)
    await _show_top_countries(callback, top)


@router.callback_query(F.data.startswith("topadd_"))
async def cb_top_add(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    try:
        code = int(callback.data[len("topadd_"):])
    except ValueError:
        return await callback.answer("Bad country", show_alert=True)
    if find_country(code):
        return await callback.answer("Already added.", show_alert=True)
    data = await state.get_data()
    top = data.get("top_countries") or []
    entry = next((t for t in top if int(t.get("code", -1)) == code), None)
    if not entry:
        # State lost (e.g. bot restarted) — re-fetch once from the API.
        user = get_user(ADMIN_ID)
        if not user or not user.get("api_key"):
            return await callback.answer("Set your API key first.", show_alert=True)
        client = SMSBowerClient(user["api_key"])
        try:
            top = parse_top_countries(await client.get_top_countries("tg"))
        finally:
            await client.close()
        entry = next((t for t in top if int(t.get("code", -1)) == code), None)
        if not entry:
            return await callback.answer("Country no longer in top list.", show_alert=True)
        await state.update_data(top_countries=top)
    name = str(entry.get("name") or f"Country {code}")
    short = NAME_TO_ISO.get(name.lower().strip(), "")
    if not short:
        await state.update_data(top_code=code, top_name=name)
        await state.set_state(BotStates.waiting_for_top_short)
        await callback.answer()
        await callback.message.answer(
            f"{E_BOX} <b>{html.escape(name)}</b> (code <code>{code}</code>)\n\n"
            "Send its <b>short code</b> (2 letters, e.g. <code>BD</code>):",
            parse_mode="HTML")
        return
    STORE["countries"].append({"name": name, "code": code, "short": short, "flag_id": ""})
    await save_store()
    await callback.answer(f"{name} added.")
    await callback.message.answer(
        f"{E_TICK} <b>Country added!</b>\n\n" + country_list_text(), parse_mode="HTML")


@router.message(BotStates.waiting_for_top_short)
async def process_top_short(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Add country cancelled.")
    data = await state.get_data()
    code, name = data.get("top_code"), str(data.get("top_name", ""))
    if code is None or not name:
        await state.clear()
        return await message.answer("Something went wrong — open Top Countries again.")
    short = re.sub(r"[^A-Za-z]", "", text).upper()[:5]
    if len(short) < 2:
        return await message.answer("Short must be at least 2 letters. Try again.")
    if find_country(code):
        await state.clear()
        return await message.answer("That country was already added.")
    STORE["countries"].append({"name": name, "code": int(code), "short": short, "flag_id": ""})
    await save_store()
    await state.clear()
    await message.answer(f"{E_TICK} <b>Country added!</b>\n\n" + country_list_text(),
                         parse_mode="HTML")


@router.callback_query(F.data == "admin_stats")
# ---------------------------------------------------------------- prefixes
# Two prefix systems (admin sets them in /admin -> Prefixes):
#  * Bad prefix (blacklist): a number starting with it is cancelled
#    the second it is bought (setStatus 8) and the bot buys another.
#  * Keep-only prefix (whitelist): when non-empty, ONLY numbers
#    starting with one of these are kept — the rest are cancelled
#    the same way. Blacklist wins if a number matches both.
def _dial_codes() -> list:
    """All dialling codes from countries.json (57, 880, 1, 44, ...)."""
    return [e["dial"] for e in COUNTRY_FILE if e.get("dial")]


def _relevant_dial_codes() -> list:
    """Dial codes of the admin's ADDED countries (57, 880, ...).
    If no country is added yet, all dial codes from countries.json —
    a prefix is judged against the countries he actually buys from."""
    dials = [_dial_for_country(int(c.get("code", -1)))
             for c in STORE.get("countries", [])]
    dials = [d for d in dials if d]
    return dials or _dial_codes()


def _prefix_starts_with_dial(pp: str) -> bool:
    """True if the prefix begins with a real country dial code.
    A bought number always starts with its country's dial code, so
    a prefix that doesn't start with one can never match anything."""
    return any(pp.startswith(d) for d in _relevant_dial_codes() if d)


def _dial_for_country(code: int) -> str:
    for e in COUNTRY_FILE:
        if e["code"] == code and e.get("dial"):
            return e["dial"]
    return ""


def prefixes_text() -> str:
    """The combo screen: both prefix systems + their lists."""
    bl = STORE.get("prefix_blacklist", [])
    wl = STORE.get("prefix_whitelist", [])
    lines = [f"{header('Prefixes', 'search')}"]
    lines.append(f"<b>🚫 Bad prefixes</b> — instant return: "
                 f"<b>{len(bl)}</b> {'🟢 ON' if bl else '⚪ off'}")
    if bl:
        for p in bl:
            lines.append(f"  🚫 <code>{html.escape(norm_prefix(p))}</code>")
    else:
        lines.append("  <i>none — nothing is returned for its prefix</i>")
    lines.append("")
    lines.append(f"<b>✅ Keep-only prefixes</b> — ONLY these are kept: "
                 f"<b>{len(wl)}</b> {'🟢 ON' if wl else '⚪ off'}")
    if wl:
        for p in wl:
            lines.append(f"  ✅ <code>{html.escape(norm_prefix(p))}</code>")
    else:
        lines.append("  <i>off — every prefix is kept unless blacklisted</i>")
    lines.append("")
    lines.append(f"{E_WARN} <i>A bad-prefix number is cancelled the second "
                 "it is bought and the bot buys another one instead. "
                 "When keep-only is on, ONLY those prefixes are kept — "
                 "the rest are cancelled the same way. Prefix = digits "
                 "WITH the country code, e.g. <code>57322</code> — a "
                 "number always starts with its country code. "
                 "Blacklist wins if a number matches both. "
                 "Tap 🔍 Test a Number to check any number before "
                 "buying.</i>")
    lines.append(f"{E_WARN} <i>Prefixes live in the bot's data file — "
                 "a redeploy wipes them, so re-add them after an "
                 "update.</i>")
    return "\n".join(lines)


def prefixes_menu() -> object:
    b = InlineKeyboardBuilder()
    b.button(**_inline("＋ Add Bad Prefix", "ban", "danger",
                       callback_data="prefix_add_black"))
    b.button(**_inline("＋ Add Keep-Only Prefix", "tick", "success",
                       callback_data="prefix_add_white"))
    b.button(**_inline("🔍 Test a Number", "search", "primary",
                       callback_data="prefix_test"))
    for p in STORE.get("prefix_blacklist", []):
        pp = norm_prefix(p)
        b.button(**_inline(f"✕ Bad {pp}", "trash", "danger",
                           callback_data=f"rmblack_{pp}"))
    for p in STORE.get("prefix_whitelist", []):
        pp = norm_prefix(p)
        b.button(**_inline(f"✕ Keep {pp}", "trash", "danger",
                           callback_data=f"rmwhite_{pp}"))
    if STORE.get("prefix_blacklist"):
        b.button(**_inline("Clear Bad", "trash", "danger",
                           callback_data="prefix_clear_black"))
    if STORE.get("prefix_whitelist"):
        b.button(**_inline("Clear Keep-Only", "trash", "danger",
                           callback_data="prefix_clear_white"))
    b.button(**_inline("Back", "back", "danger", callback_data="admin_panel"))
    b.adjust(2)
    return b.as_markup()


async def _show_prefixes(callback: CallbackQuery):
    try:
        await callback.message.edit_text(
            prefixes_text(), reply_markup=prefixes_menu(), parse_mode="HTML")
    except Exception:
        await callback.message.answer(
            prefixes_text(), reply_markup=prefixes_menu(), parse_mode="HTML")


@router.callback_query(F.data == "admin_prefixes")
async def cb_admin_prefixes(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await _show_prefixes(callback)


@router.callback_query(F.data == "prefix_add_black")
async def cb_prefix_add_black(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_blacklist_prefix)
    await callback.message.answer(
        "Send the <b>bad prefix</b> (digits with country code, e.g. "
        "<code>57322</code>).\nNumbers starting with it will be "
        "cancelled instantly when bought.\n\n"
        f"{E_WARN} <i>Send /cancel to stop.</i>", parse_mode="HTML")


@router.callback_query(F.data == "prefix_add_white")
async def cb_prefix_add_white(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_whitelist_prefix)
    await callback.message.answer(
        "Send the <b>keep-only prefix</b> (digits with country code, "
        "e.g. <code>57322</code>).\nWhen this list is on, ONLY numbers "
        "starting with a listed prefix are kept — the rest are "
        "cancelled instantly when bought.\n\n"
        f"{E_WARN} <i>Send /cancel to stop.</i>", parse_mode="HTML")


async def _add_prefix_to_list(key: str, pp: str) -> bool:
    """Append pp to the list (no duplicates). True if added."""
    lst = STORE.setdefault(key, [])
    if pp in [norm_prefix(p) for p in lst]:
        return False
    lst.append(pp)
    await save_store()
    return True


def _prefix_warn_menu(kind: str, pp: str) -> object:
    """The smart-add warning: the prefix can't match any number,
    so offer the same prefix WITH each added country's dial code."""
    b = InlineKeyboardBuilder()
    seen = []
    for c in STORE.get("countries", []):
        dial = _dial_for_country(int(c.get("code", -1)))
        if dial and dial + pp not in seen:
            seen.append(dial + pp)
    for sugg in seen[:4]:
        b.button(**_inline(f"Use {sugg}", "tick", "success",
                           callback_data=f"prefix_fix_{kind}_{sugg}"))
    b.button(**_inline(f"Add {pp} as-is", "warn", "danger",
                       callback_data=f"prefix_keep_{kind}_{pp}"))
    b.button(**_inline("Cancel", "back", "danger",
                       callback_data="admin_prefixes"))
    b.adjust(1)
    return b.as_markup()


async def _process_prefix_add(message: Message, state: FSMContext,
                              key: str, kind: str):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Cancelled.")
    pp = norm_prefix(text)
    if len(pp) < 2 or len(pp) > 15:
        return await message.answer(
            "A prefix must be 2–15 digits (e.g. 57322). Try again.")
    lst = STORE.setdefault(key, [])
    if pp in [norm_prefix(p) for p in lst]:
        await state.clear()
        return await message.answer(
            f"Prefix <code>{pp}</code> is already in the list.",
            parse_mode="HTML")
    if not _prefix_starts_with_dial(pp):
        # Smart warning: numbers start with a country code, so this
        # prefix can never match — offer the fixed versions instead.
        # The state stays open, so typing another prefix just retries.
        dials = _relevant_dial_codes()
        dial_hint = (f"your countries' codes ({', '.join(dials[:6])})"
                     if STORE.get("countries") else "any country code")
        return await message.answer(
            f"{E_WARN} <b>Prefix <code>{pp}</code> doesn't start with "
            f"{dial_hint}.</b>\nA bought number always starts "
            "with its country code (57 for Colombia, 880 for "
            "Bangladesh), so this prefix would never match a number "
            "and the filter would look dead. Did you mean one of "
            "these?",
            reply_markup=_prefix_warn_menu(kind, pp), parse_mode="HTML")
    await _add_prefix_to_list(key, pp)
    await state.clear()
    await message.answer(
        f"{E_TICK} Prefix <code>{pp}</code> added.\n\n" + prefixes_text(),
        reply_markup=prefixes_menu(), parse_mode="HTML")


@router.message(BotStates.waiting_for_blacklist_prefix)
async def process_blacklist_prefix(message: Message, state: FSMContext):
    await _process_prefix_add(message, state, "prefix_blacklist", "black")


@router.message(BotStates.waiting_for_whitelist_prefix)
async def process_whitelist_prefix(message: Message, state: FSMContext):
    await _process_prefix_add(message, state, "prefix_whitelist", "white")


@router.callback_query(F.data.startswith("prefix_fix_"))
async def cb_prefix_fix(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    parts = callback.data.split("_")
    kind, pp = parts[2], norm_prefix(parts[3])
    key = "prefix_blacklist" if kind == "black" else "prefix_whitelist"
    added = await _add_prefix_to_list(key, pp)
    await state.clear()
    await callback.answer("Added." if added else "Already in the list.")
    await _show_prefixes(callback)


@router.callback_query(F.data.startswith("prefix_keep_"))
async def cb_prefix_keep(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    parts = callback.data.split("_")
    kind, pp = parts[2], norm_prefix(parts[3])
    key = "prefix_blacklist" if kind == "black" else "prefix_whitelist"
    added = await _add_prefix_to_list(key, pp)
    await state.clear()
    await callback.answer("Added." if added else "Already in the list.")
    await _show_prefixes(callback)


@router.callback_query(F.data.startswith("rmblack_"))
async def cb_rm_black(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    pp = norm_prefix(callback.data[len("rmblack_"):])
    STORE["prefix_blacklist"] = [p for p in STORE.get("prefix_blacklist", [])
                                 if norm_prefix(p) != pp]
    await save_store()
    await callback.answer("Removed.")
    await _show_prefixes(callback)


@router.callback_query(F.data.startswith("rmwhite_"))
async def cb_rm_white(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    pp = norm_prefix(callback.data[len("rmwhite_"):])
    STORE["prefix_whitelist"] = [p for p in STORE.get("prefix_whitelist", [])
                                 if norm_prefix(p) != pp]
    await save_store()
    await callback.answer("Removed.")
    await _show_prefixes(callback)


@router.callback_query(F.data == "prefix_clear_black")
async def cb_prefix_clear_black(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    STORE["prefix_blacklist"] = []
    await save_store()
    await callback.answer("Bad prefixes cleared.")
    await _show_prefixes(callback)


@router.callback_query(F.data == "prefix_clear_white")
async def cb_prefix_clear_white(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    STORE["prefix_whitelist"] = []
    await save_store()
    await callback.answer("Keep-only prefixes cleared.")
    await _show_prefixes(callback)


@router.callback_query(F.data == "prefix_test")
async def cb_prefix_test(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_prefix_test)
    await callback.message.answer(
        "Send a phone number to test (e.g. "
        "<code>+573228308049</code>).\nI'll tell you exactly what "
        "the bot would do with it — keep it or return it instantly, "
        "and why.\n\n"
        f"{E_WARN} <i>Send /cancel to stop.</i>", parse_mode="HTML")


@router.message(BotStates.waiting_for_prefix_test)
async def process_prefix_test(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Cancelled.")
    digits = norm_prefix(text)
    if len(digits) < 5:
        return await message.answer(
            "Send a full number, e.g. <code>+573228308049</code>.")
    decision, matched = prefix_decision(digits)
    if decision == "blacklist":
        verdict = (f"🚫 <b>Would be RETURNED instantly</b>\n"
                   f"<code>+{digits}</code> matches bad prefix "
                   f"<code>{matched}</code> — the bot would cancel it "
                   "and buy another one.")
    elif decision == "whitelist":
        wl = ", ".join(f"<code>{norm_prefix(p)}</code>"
                       for p in STORE.get("prefix_whitelist", []))
        verdict = (f"🚫 <b>Would be RETURNED instantly</b>\n"
                   f"<code>+{digits}</code> doesn't match any "
                   f"keep-only prefix ({wl}) — keep-only is on, so "
                   "only those are kept.")
    else:
        verdict = (f"✅ <b>Would be KEPT</b>\n"
                   f"<code>+{digits}</code> — no prefix rule matches "
                   "it, so the bot would send it to the buyer.")
    await state.clear()
    await message.answer(verdict + "\n\n" + prefixes_text(),
                         reply_markup=prefixes_menu(), parse_mode="HTML")


# --- Checker Keys: set the checker auth + API key inside the bot ---
# The keys are stored in data.json only (Render disk, never in code
# or git) and the key value is NEVER shown back. Render env vars
# always win over the stored ones. A redeploy wipes data.json, so
# for a permanent setup use Render env; this is the quick way.
def checker_keys_text() -> str:
    stored = STORE.get("checker") or {}
    from_env = bool((CHECKER_API_KEY or "").strip())
    auth_ok = bool(_checker_auth())
    key_ok = bool(_checker_api_key())
    source = "Render env" if from_env else ("Bot (stored)" if key_ok else "Not set")
    return (
        f"{header('Checker Keys', 'key')}"
        f"URL: <code>{html.escape(_checker_url() or '—')}</code>\n"
        f"Auth: {'✅ set' if auth_ok else '❌ not set'}\n"
        f"API Key: {'✅ set' if key_ok else '❌ not set'}\n"
        f"Source: <b>{source}</b>\n\n"
        f"{E_BOX} <i>Keys live on the server only — the API key is "
        "never shown here. Redeploy wipes them; Render env is the "
        "permanent place. Tap Test Checker after setting them.</i>")


def checker_keys_menu() -> object:
    b = InlineKeyboardBuilder()
    b.button(**_inline("Set Auth", "key", callback_data="checker_set_auth"))
    b.button(**_inline("Set API Key", "key", "success", callback_data="checker_set_key"))
    b.button(**_inline("Test Checker", "refresh", callback_data="admin_test_checker"))
    b.button(**_inline("Clear Keys", "trash", "danger", callback_data="checker_clear"))
    b.button(**_inline("Back", "back", "danger", callback_data="admin_panel"))
    b.adjust(2, 2, 1)
    return b.as_markup()


async def _show_checker_keys(target):
    await target.answer(checker_keys_text(), reply_markup=checker_keys_menu(),
                        parse_mode="HTML")


@router.callback_query(F.data == "admin_checker_keys")
async def cb_admin_checker_keys(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    try:
        await callback.message.edit_text(
            checker_keys_text(), reply_markup=checker_keys_menu(), parse_mode="HTML")
    except Exception:
        await _show_checker_keys(callback.message)


@router.callback_query(F.data == "checker_set_auth")
async def cb_checker_set_auth(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_checker_auth)
    await callback.message.answer(
        f"{header('Set Checker Auth', 'key')}"
        "Send the checker <b>Auth / service username</b> (e.g. the "
        "username from your checker account).\n\n"
        f"{E_WARN} <i>Send /cancel to stop.</i>",
        parse_mode="HTML")


@router.callback_query(F.data == "checker_set_key")
async def cb_checker_set_key(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_checker_key)
    await callback.message.answer(
        f"{header('Set Checker API Key', 'key')}"
        "Send the checker <b>API key</b>.\n\n"
        f"{E_BOX} <i>It is stored on the server only and never shown "
        "again — I will try to delete your message after saving it. "
        "Send /cancel to stop.</i>",
        parse_mode="HTML")


@router.callback_query(F.data == "checker_clear")
async def cb_checker_clear(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    STORE["checker"] = {"auth": "", "api_key": ""}
    await save_store()
    await callback.answer("Stored checker keys cleared.")
    try:
        await callback.message.edit_text(
            checker_keys_text(), reply_markup=checker_keys_menu(), parse_mode="HTML")
    except Exception:
        pass


@router.message(BotStates.waiting_for_checker_auth)
async def process_checker_auth(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Cancelled.")
    if len(text) < 2 or len(text) > 64 or " " in text:
        return await message.answer("Auth must be one word, 2–64 characters. Try again.")
    STORE.setdefault("checker", {"auth": "", "api_key": ""})["auth"] = text
    await save_store()
    await state.clear()
    await message.answer(f"{E_TICK} Checker auth saved.", parse_mode="HTML")
    await _show_checker_keys(message)


@router.message(BotStates.waiting_for_checker_key)
async def process_checker_key(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Cancelled.")
    if len(text) < 8 or len(text) > 128 or " " in text:
        return await message.answer("API key must be one word, 8–128 characters. Try again.")
    STORE.setdefault("checker", {"auth": "", "api_key": ""})["api_key"] = text
    await save_store()
    await state.clear()
    try:
        await message.delete()
    except Exception:
        pass
    await message.answer(f"{E_TICK} Checker API key saved.", parse_mode="HTML")
    await _show_checker_keys(message)


@router.callback_query(F.data == "admin_test_checker")
async def cb_admin_test_checker(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer("Testing checker...")
    url = _checker_url()
    if not _checker_api_key():
        return await callback.message.answer(
            f"{E_WARN} <b>Checker not configured.</b>\n\n"
            "Set <code>CHECKER_AUTH</code> + <code>CHECKER_API_KEY</code> "
            "in the Render env (CHECKER_URL is optional — the default is "
            "<code>http://api.agbots.site:8080/check/</code>), or tap "
            "<b>Checker Keys</b> in /admin to set them inside the bot.\n"
            f"Current URL: <code>{html.escape(url or '—')}</code>",
            parse_mode="HTML")
    res = await check_telegram_numbers(["+8801700000000"])
    raw = res.get("+8801700000000", "CHECK_FAILED")
    if raw is None or "CHECK_FAILED" in str(raw) or "API_ERROR" in str(raw):
        return await callback.message.answer(
            f"{E_WARN} <b>Checker test: could not reach the API.</b>\n\n"
            f"URL: <code>{html.escape(url)}</code>\n"
            f"Answer: <code>{html.escape(str(raw))}</code>\n\n"
            "Check the keys in Render env and that the checker "
            "service is up.", parse_mode="HTML")
    badge, _ = format_tg_status(raw)
    await callback.message.answer(
        f"{E_TICK} <b>Checker test: API answered.</b>\n\n"
        f"URL: <code>{html.escape(url)}</code>\n"
        f"Test number +8801700000000 → {badge}\n\n"
        "Fresh numbers will now turn the number button green.",
        parse_mode="HTML")


async def cb_admin_stats(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    users = list(STORE["users"].values())
    approved = sum(1 for u in users if u.get("is_approved"))
    banned = sum(1 for u in users if u.get("is_banned"))
    purchased = sum(int(u.get("total_purchased", 0)) for u in users)
    otps = sum(int(u.get("total_otps", 0)) for u in users)
    active = len(STORE["activations"])
    text = (
        f"{header('Stats', 'chart')}"
        f"{E_USER} <b>Total Users:</b> <b>{len(users)}</b> "
        f"(Approved: {approved}, Banned: {banned})\n"
        f"{E_BOX} <b>Total Purchased:</b> <b>{purchased}</b>\n"
        f"{E_CHART} <b>Total OTPs:</b> <b>{otps}</b>\n"
        f"{E_BOX} <b>Active Numbers:</b> <b>{active}</b>\n"
        f"{E_BOX} <b>Countries:</b> <b>{len(STORE['countries'])}</b>\n"
        f"{E_CARD} <b>Max Price:</b> <b>{money(get_active_max_price())}</b>\n"
        f"{E_WARN} <b>Maintenance:</b> <b>{'ON' if get_setting('maintenance', '0') == '1' else 'OFF'}</b>"
    )
    try:
        await callback.message.edit_text(
            text, reply_markup=back_button("admin_panel"), parse_mode="HTML")
    except Exception:
        await callback.message.answer(text, parse_mode="HTML")


@router.callback_query(F.data == "admin_broadcast")
async def cb_admin_broadcast(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_broadcast)
    await callback.message.edit_text(
        f"{header('Broadcast', 'plane')}"
        "Send the message to broadcast to ALL users:",
        reply_markup=back_button("admin_panel"), parse_mode="HTML")


@router.message(BotStates.waiting_for_broadcast)
async def process_broadcast(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Broadcast cancelled.")
    await state.clear()
    bot = message.bot
    sent = failed = 0
    for uid, u in list(STORE["users"].items()):
        if u.get("is_banned"):
            continue
        try:
            await bot.send_message(int(uid), html.escape(text), parse_mode="HTML")
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await message.answer(
        f"{E_PLANE} <b>Broadcast done!</b>\n"
        f"{E_TICK} Sent: <b>{sent}</b> | {E_CROSS} Failed: <b>{failed}</b>",
        parse_mode="HTML")


@router.callback_query(F.data == "admin_ban")
async def cb_admin_ban(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_ban_id)
    await callback.message.edit_text(
        f"{header('Ban / Unban', 'ban')}"
        "Send a <b>User ID</b> — the ban toggles (banned user becomes "
        "unbanned, and the other way round):",
        reply_markup=back_button("admin_panel"), parse_mode="HTML")


@router.message(BotStates.waiting_for_ban_id)
async def process_ban_id(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Ban cancelled.")
    try:
        target_id = int(text)
    except ValueError:
        return await message.answer("User ID must be a number. Try again.")
    if target_id == ADMIN_ID:
        await state.clear()
        return await message.answer("You cannot ban the admin.")
    await state.clear()
    user = ensure_user(target_id)
    user["is_banned"] = 0 if user.get("is_banned") else 1
    await save_store()
    status = "BANNED" if user["is_banned"] else "UNBANNED"
    await message.answer(
        f"{E_BAN if user['is_banned'] else E_TICK} User "
        f"<code>{target_id}</code> is now <b>{status}</b>.",
        parse_mode="HTML")


@router.callback_query(F.data == "admin_config")
async def cb_admin_config(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    try:
        await callback.message.edit_text(
            f"{header('Buy Config', 'settings')}"
            "Max price per Telegram number — the bot never pays more "
            "than this for one number.",
            reply_markup=config_menu(get_active_max_price()), parse_mode="HTML")
    except Exception:
        await callback.message.answer(
            "Buy Config:", reply_markup=config_menu(get_active_max_price()),
            parse_mode="HTML")


@router.callback_query(F.data == "cfg_set_price")
async def cb_cfg_set_price(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    await callback.answer()
    await state.set_state(BotStates.waiting_for_max_price)
    await callback.message.edit_text(
        f"{header('Max Price', 'card')}"
        f"Current max price: <b>{money(get_active_max_price())}</b>\n\n"
        "Send the new max price, e.g. <code>0.145</code>:",
        reply_markup=back_button("admin_panel"), parse_mode="HTML")


@router.message(BotStates.waiting_for_max_price)
async def process_max_price(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text in MENU_BUTTONS or text == "/cancel":
        await state.clear()
        return await message.answer("Max price unchanged.")
    try:
        price = float(text)
        if price <= 0 or price > 10:
            raise ValueError
    except ValueError:
        return await message.answer("Price must be a number between 0 and 10. Try again.")
    await set_setting("max_price", str(price))
    await state.clear()
    await message.answer(
        f"{E_TICK} Max price set to <b>{money(price)}</b>.",
        parse_mode="HTML")


@router.callback_query(F.data == "admin_maintenance")
async def cb_admin_maintenance(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Unauthorized", show_alert=True)
    new_val = "0" if get_setting("maintenance", "0") == "1" else "1"
    await set_setting("maintenance", new_val)
    await callback.answer(
        f"Maintenance {'ON' if new_val == '1' else 'OFF'}", show_alert=True)
    try:
        await callback.message.edit_text(
            f"{header('Admin Panel', 'settings')}"
            f"Maintenance is now <b>{'ON' if new_val == '1' else 'OFF'}</b>.",
            reply_markup=admin_inline_menu(), parse_mode="HTML")
    except Exception:
        pass


# ---------------------------------------------------------------- entry
async def start_web_server():
    """Healthcheck + SMSBower webhook server (for Render)."""
    app = web.Application()
    app.router.add_get("/", lambda r: web.Response(text="SMSBower Bot is running!"))
    app.router.add_post("/webhook/smsbower", handle_smsbower_webhook)
    app.router.add_post("/webhook", handle_smsbower_webhook)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logging.info(f"Web server started on port {PORT}")
    return runner


async def main():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    if not BOT_TOKEN:
        raise ValueError(
            "BOT_TOKEN environment variable is not set! "
            "Set it in Render > Environment. Never put the token in this file.")
    _load_store_sync()
    bot = Bot(token=BOT_TOKEN)
    set_bot_instance(bot)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    runner = await start_web_server()
    logging.info("Bot is starting polling...")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped.")
