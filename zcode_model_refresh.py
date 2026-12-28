#!/usr/bin/env python3
"""Refresh Z Code custom-provider model lists after the user confirms a preview."""

import datetime
import json
import os
import pathlib
import re
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request


BACKUP_PREFIX = "provider_config.before-manual-model-refresh-"
MAX_RESPONSE = 8 * 1024 * 1024


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Let urllib report the 3xx as an HTTPError, never send a second request.
        return None


def _windows_private_fd(path):
    """Create a new file with a protected, current-user-only Windows ACL."""
    import ctypes as ct
    from ctypes import wintypes as wt
    import msvcrt

    class SecurityAttributes(ct.Structure):
        _fields_ = [('length', wt.DWORD), ('descriptor', wt.LPVOID), ('inherit', wt.BOOL)]

    security = ct.WinDLL('advapi32', use_last_error=True)
    kernel = ct.WinDLL('kernel32', use_last_error=True)
    create = kernel.CreateFileW
    create.restype = wt.HANDLE
    create.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.POINTER(SecurityAttributes),
                       wt.DWORD, wt.DWORD, wt.HANDLE]

    # GetCurrentProcessToken() is the pseudo-handle -4. TOKEN_USER starts with a SID pointer.
    token = wt.HANDLE(-4)
    size = wt.DWORD()
    security.GetTokenInformation(token, 1, None, 0, ct.byref(size))
    user = ct.create_string_buffer(size.value)
    if not security.GetTokenInformation(token, 1, user, size, ct.byref(size)):
        raise ct.WinError(ct.get_last_error())
    sid = wt.LPWSTR()
    if not security.ConvertSidToStringSidW(wt.LPVOID.from_buffer(user), ct.byref(sid)):
        raise ct.WinError(ct.get_last_error())
    descriptor = wt.LPVOID()
    try:
        # Protected DACL: do not inherit permissions from the parent directory.
        acl = f'D:P(A;;FA;;;{sid.value})'
        if not security.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                acl, 1, ct.byref(descriptor), None):
            raise ct.WinError(ct.get_last_error())
        attrs = SecurityAttributes(ct.sizeof(SecurityAttributes), descriptor, False)
        # GENERIC_WRITE, no sharing, CREATE_NEW, FILE_ATTRIBUTE_NORMAL
        handle = create(str(path), 0x40000000, 0, ct.byref(attrs), 1, 0x80, None)
        if handle == wt.HANDLE(-1).value:
            raise ct.WinError(ct.get_last_error())
    finally:
        kernel.LocalFree(descriptor)
        kernel.LocalFree(sid)
    try:
        return msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(wt.HANDLE(handle))
        raise


def create_private_file(path):
    """Apply permissions at creation, before any settings or credentials are written."""
    if os.name == 'nt':
        fd = _windows_private_fd(path)
    else:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    return os.fdopen(fd, 'wb')


def write_private_file(path, data):
    stream = create_private_file(path)
    try:
        with stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        # Only remove a file we created, never an existing backup on a name collision.
        path.unlink(missing_ok=True)
        raise


def find_config():
    """Locate Z Code's current-user config across supported Windows locations."""
    home = pathlib.Path.home()
    candidates = [home / ".zcode" / "v2" / "provider_config.json"]
    for variable in ("APPDATA", "LOCALAPPDATA"):
        root = os.environ.get(variable)
        if root:
            candidates.extend((
                pathlib.Path(root) / "ZCode" / "v2" / "provider_config.json",
                pathlib.Path(root) / "Z Code" / "v2" / "provider_config.json",
            ))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


def catalog(provider):
    config = provider.get("config", {})
    access, api = config.get("access", {}), config.get("api", {})
    key = access.get("apiKey")
    base = urllib.parse.urlsplit(api.get("baseUrl", ""))
    kind = api.get("type")
    if access.get("type") != "api-key" or not isinstance(key, str) or not key:
        return None, "no API key configured"
    if (base.scheme != "https" or not base.hostname or base.username or
            base.password or base.query or base.fragment):
        return None, "unsupported or unsafe base URL"
    if kind == "anthropic-messages":
        path = base.path.rstrip("/")
        path = (path if path.endswith("/v1") else path + "/v1") + "/models"
    elif kind in ("openai-chat-completions", "openai-responses"):
        path = base.path.rstrip("/") + "/models"
    else:
        return None, "unsupported API type"
    url = urllib.parse.urlunsplit((base.scheme, base.netloc, path, "", ""))
    headers = {"Accept": "application/json", "User-Agent": "ZCode-Manual-Model-Refresh/1.0"}
    if kind == "anthropic-messages":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    else:
        headers["Authorization"] = "Bearer " + key

    ids, cursors, query = [], set(), ""
    opener = urllib.request.build_opener(NoRedirects())
    for _ in range(30):
        request = urllib.request.Request(url + query, headers=headers)
        try:
            with opener.open(request, timeout=15) as response:
                if response.status != 200:
                    return None, "HTTP " + str(response.status)
                raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                return None, "catalog response is too large"
            data = json.loads(raw)
        except urllib.error.HTTPError as exc:
            if 300 <= exc.code < 400:
                exc.close()
                return None, f"HTTP {exc.code} (redirect blocked; check the base URL)"
            code = ""
            try:
                body = json.loads(exc.read(8192))
                if not isinstance(body, dict):
                    return None, f"HTTP {exc.code}"
                error = body.get("error")
                code = body.get("code") or (
                    error.get("code") or error.get("type")
                    if isinstance(error, dict) else ""
                )
            except (ValueError, OSError):
                pass
            finally:
                exc.close()
            if isinstance(code, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", code):
                return None, f"HTTP {exc.code} ({code})"
            return None, f"HTTP {exc.code}"
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            reason = getattr(exc, "reason", exc)
            return None, "connection failed (" + type(reason).__name__ + ")"

        if not isinstance(data, dict) or not isinstance(data.get("data"), list):
            return None, "response is not a model catalog"
        page = data["data"]
        if any(not isinstance(item, dict) or not isinstance(item.get("id"), str)
               or not item["id"] or item["id"] != item["id"].strip()
               or len(item["id"]) > 512 or not item["id"].isprintable()
               for item in page):
            return None, "catalog contains an invalid model ID"
        ids.extend(item["id"] for item in page)
        if data.get("has_more") is not True:
            if data.get("next") or data.get("next_page") or data.get("next_cursor"):
                return None, "catalog uses unsupported pagination"
            break
        cursor = data.get("last_id") or (page[-1]["id"] if page else None)
        if not isinstance(cursor, str) or cursor in cursors:
            return None, "catalog pagination is invalid"
        cursors.add(cursor)
        query = "?" + urllib.parse.urlencode(
            {"after_id" if kind == "anthropic-messages" else "after": cursor}
        )
    else:
        return None, "catalog has too many pages"

    ids = list(dict.fromkeys(ids))
    return (ids, None) if ids else (None, "catalog is empty")


def main():
    config_path = find_config()
    if not config_path.is_file():
        print("Could not find Z Code settings for this Windows user.")
        print("Checked the standard Z Code settings locations; install and open Z Code first.")
        return 1
    original_bytes = config_path.read_bytes()
    try:
        original = json.loads(original_bytes)
    except (ValueError, UnicodeError) as exc:
        print("Z Code configuration is not valid JSON:", exc)
        return 1
    updated = json.loads(json.dumps(original))
    config = updated.get("config", {})
    providers = config.get("providerConfigRules", {}).get("providerRules", [])
    model_group = config.get("modelConfigRules", {}).get("providerModelRules", [])
    manual_rules = config.get("modelConfigRules", {}).get("manualProviderModelRules", [])
    if not isinstance(providers, list) or not isinstance(model_group, list):
        print("Unrecognized Z Code model configuration. Nothing was changed.")
        return 1

    default = config.get("defaultModelSelection", {})
    default_id, default_model = default.get("providerId"), default.get("modelId")
    changes, outcomes = {}, []
    for provider in providers:
        pid = provider.get("providerId")
        if not isinstance(pid, str) or provider.get("enabled") is False:
            outcomes.append((provider.get("providerName", pid or "Provider"), "disabled; skipped"))
            continue
        personal = provider.get("config", {}).get("personalModelIds", [])
        old = set(personal)
        entries = [rule for rule in model_group if rule.get("providerId") == pid]
        if (not isinstance(personal, list) or len(old) != len(personal)
                or {rule.get("modelId") for rule in entries} != old
                or len(entries) != len(old)):
            outcomes.append((provider.get("providerName", pid), "saved entries inconsistent; skipped"))
            continue
        if any(rule.get("providerId") == pid for rule in manual_rules):
            outcomes.append((provider.get("providerName", pid), "manual model rules exist; skipped"))
            continue
        ids, error = catalog(provider)
        if error:
            outcomes.append((provider.get("providerName", pid), error + "; kept saved list"))
            continue
        live = set(ids)
        if pid == default_id and default_model not in live:
            outcomes.append((provider.get("providerName", pid),
                             "default model absent from catalog; kept saved list"))
            continue
        if old == live:
            outcomes.append((provider.get("providerName", pid), f"current ({len(old)} models)"))
            continue

        ordered = [model for model in personal if model in live]
        ordered.extend(model for model in ids if model not in old)
        provider["config"]["personalModelIds"] = ordered
        if isinstance(provider["config"].get("modelOrder"), list):
            user_order = [model for model in provider["config"]["modelOrder"] if model in live]
            provider["config"]["modelOrder"] = list(dict.fromkeys(user_order + ordered))
        old_rules = {rule["modelId"]: rule for rule in entries}
        changes[pid] = [
            old_rules[model] if model in old_rules else
            {"modelId": model, "config": {"enabled": True}, "providerId": pid}
            for model in ordered
        ]
        outcomes.append((provider.get("providerName", pid),
                         f"{len(personal)} -> {len(ordered)} (+{len(live-old)}, -{len(old-live)})"))

    print("\nZ Code model catalog check\n")
    for name, result in outcomes:
        print(f"  {name}: {result}")
    if not changes:
        print("\nNo verified model-list changes to save.")
        return 0

    changed_rules, placed = [], set()
    for rule in model_group:
        pid = rule.get("providerId")
        if pid not in changes:
            changed_rules.append(rule)
        elif pid not in placed:
            changed_rules.extend(changes[pid])
            placed.add(pid)
    for pid, rules in changes.items():
        if pid not in placed:
            changed_rules.extend(rules)
    config["modelConfigRules"]["providerModelRules"] = changed_rules

    output = json.dumps(updated, ensure_ascii=False, indent=2).encode("utf-8")
    if json.loads(output) != updated:
        print("Verification failed. Nothing was changed.")
        return 1
    answer = input(f"\nSave changes for {len(changes)} provider(s)? [y/N] ").strip().casefold()
    if answer not in ("y", "yes"):
        print("Cancelled. Nothing was changed.")
        return 0

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = config_path.with_name(BACKUP_PREFIX + stamp + ".json.bak")
    temporary = config_path.with_name(f"provider_config.{secrets.token_hex(12)}.tmp")
    try:
        write_private_file(temporary, output)
        try:
            if config_path.read_bytes() != original_bytes:
                print("Z Code settings changed during the refresh. Nothing was saved.")
                return 1
            write_private_file(backup, original_bytes)
            if config_path.read_bytes() != original_bytes:
                backup.unlink(missing_ok=True)
                print("Z Code settings changed before save. Nothing was saved.")
                return 1
            os.replace(temporary, config_path)
        finally:
            temporary.unlink(missing_ok=True)
    except OSError as exc:
        print(f"Could not save settings securely ({type(exc).__name__}). Check file permissions and disk space.")
        return 1

    backups = sorted(config_path.parent.glob(BACKUP_PREFIX + "*.json.bak"),
                     key=lambda item: item.stat().st_mtime, reverse=True)
    for stale in backups[7:]:
        try:
            stale.unlink()
        except OSError:
            pass
    print("\nSaved and verified. Backup:", backup)
    print("Restart Z Code if it is open to load the refreshed lists.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(130)
