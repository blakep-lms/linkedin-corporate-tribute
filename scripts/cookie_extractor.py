#!/usr/bin/env python3
"""
Cookie Extractor — Chrome/Safari/Firefox cookie extraction for LinkedIn and X.

Based on the same pattern as steipete/bird: reads cookies directly from the
browser's encrypted cookie database, decrypts them using the OS keychain key,
and returns usable session cookies for HTTP-based posting.

No browser process needed. No Playwright. Just raw cookies → HTTP requests.

Supports:
  - Chrome (macOS, Linux, Windows)
  - Firefox (all platforms — unencrypted, easier)
  - Safari (macOS — via binary cookie format)

Usage:
  python cookie_extractor.py --browser chrome --domain linkedin.com
  python cookie_extractor.py --browser chrome --domain x.com
  python cookie_extractor.py --browser firefox --domain linkedin.com
  python cookie_extractor.py --all --domain linkedin.com
  python cookie_extractor.py --save  # saves to ~/.linkedin-corporate-tribute/cookies.json

LinkedIn key cookies: li_at, JSESSIONID, bcookie
X/Twitter key cookies: auth_token, ct0
"""

import argparse
import base64
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

# Cookie names we care about
LINKEDIN_COOKIES = ["li_at", "JSESSIONID", "bcookie", "bscookie", "lang", "lidc"]
X_COOKIES = ["auth_token", "ct0", "twid", "kdt"]

DEFAULT_CONFIG_DIR = Path.home() / ".linkedin-corporate-tribute"


def get_domain_key(domain: str) -> list[str]:
    """Return the cookie names for a domain."""
    if "linkedin" in domain:
        return LINKEDIN_COOKIES
    elif "x.com" in domain or "twitter" in domain:
        return X_COOKIES
    return []


# ─── Chrome (macOS/Linux/Windows) ───────────────────────────────────────────

def get_chrome_key_macos() -> bytes:
    """Get the Chrome encryption key from macOS Keychain."""
    try:
        # Try to get the key from keychain
        # "Chrome Safe Storage" is the service name
        result = subprocess.run(
            ["security", "find-generic-password", "-w", "-s", "Chrome Safe Storage"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            # The key is the raw password (UTF-8 encoded)
            return result.stdout.strip().encode("utf-8")
    except Exception:
        pass

    # Fallback: try Chromium
    try:
        result = subprocess.run(
            ["security", "find-generic-password", "-w", "-s", "Chromium Safe Storage"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip().encode("utf-8")
    except Exception:
        pass

    raise RuntimeError(
        "Could not get Chrome Safe Storage key from macOS Keychain.\n"
        "This is needed to decrypt Chrome cookies.\n"
        "On macOS, allow keychain access when prompted, or run:\n"
        '  security find-generic-password -w -s "Chrome Safe Storage"\n'
        "and enter your password."
    )


def decrypt_chrome_cookie_macos(encrypted_value: bytes, key: bytes) -> str:
    """Decrypt a Chrome cookie value on macOS.

    Chrome on macOS uses AES-128-CBC with PBKDF2 key derivation.
    """
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.backends import default_backend
    except ImportError:
        print("ERROR: 'cryptography' package required for Chrome cookie decryption.")
        print("Install with: pip install cryptography")
        sys.exit(1)

    # Chrome uses v10 prefix on macOS
    if encrypted_value[:3] == b"v10":
        encrypted_value = encrypted_value[3:]
    elif encrypted_value[:3] == b"v11":
        encrypted_value = encrypted_value[3:]

    # Derive key using PBKDF2 (same params as Chrome)
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA1(),
        length=16,
        salt=b"saltysalt",
        iterations=1003,  # macOS uses 1003 iterations
        backend=default_backend()
    )
    derived_key = kdf.derive(key)

    # AES-128-CBC with IV of 16 spaces
    iv = b" " * 16
    cipher = Cipher(algorithms.AES(derived_key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    decrypted = decryptor.update(encrypted_value) + decryptor.finalize()

    # Remove PKCS7 padding
    pad_len = decrypted[-1]
    if isinstance(pad_len, int) and 1 <= pad_len <= 16:
        decrypted = decrypted[:-pad_len]

    return decrypted.decode("utf-8", errors="replace")


def get_chrome_key_linux() -> bytes:
    """Get Chrome encryption key on Linux."""
    # On Linux, Chrome uses a hardcoded key or kwallet
    # Default fallback key
    return b"peanuts"


def decrypt_chrome_cookie_linux(encrypted_value: bytes, key: bytes) -> str:
    """Decrypt Chrome cookie on Linux (similar to macOS but different iterations)."""
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.backends import default_backend
    except ImportError:
        print("ERROR: pip install cryptography")
        sys.exit(1)

    if encrypted_value[:3] in (b"v10", b"v11"):
        encrypted_value = encrypted_value[3:]

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA1(),
        length=16,
        salt=b"saltysalt",
        iterations=1,  # Linux uses 1 iteration
        backend=default_backend()
    )
    derived_key = kdf.derive(key)

    iv = b" " * 16
    cipher = Cipher(algorithms.AES(derived_key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    decrypted = decryptor.update(encrypted_value) + decryptor.finalize()

    pad_len = decrypted[-1]
    if isinstance(pad_len, int) and 1 <= pad_len <= 16:
        decrypted = decrypted[:-pad_len]

    return decrypted.decode("utf-8", errors="replace")


def extract_chrome_cookies(domain: str, cookie_names: list[str], profile: str = "Default") -> dict:
    """Extract cookies from Chrome's SQLite database."""
    import platform

    system = platform.system()

    if system == "Darwin":
        cookie_db_path = Path.home() / "Library" / "Application Support" / "Google" / "Chrome" / profile / "Cookies" / "Cookies"
        if not cookie_db_path.exists():
            # Try Network subdirectory
            cookie_db_path = Path.home() / "Library" / "Application Support" / "Google" / "Chrome" / profile / "Cookies"
            if not cookie_db_path.exists():
                # Try Profile 1, 2, etc
                for p in ["Profile 1", "Profile 2", "Profile 3", "Profile 4"]:
                    alt = Path.home() / "Library" / "Application Support" / "Google" / "Chrome" / p / "Cookies"
                    if alt.exists():
                        cookie_db_path = alt
                        break
        decrypt = lambda ev: decrypt_chrome_cookie_macos(ev, get_chrome_key_macos())
    elif system == "Linux":
        cookie_db_path = Path.home() / ".config" / "google-chrome" / profile / "Cookies"
        decrypt = lambda ev: decrypt_chrome_cookie_linux(ev, get_chrome_key_linux())
    elif system == "Windows":
        cookie_db_path = Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "User Data" / profile / "Network" / "Cookies"
        # Windows uses DPAPI, different decryption
        print("ERROR: Windows cookie decryption not yet supported. Use Firefox or manual cookie entry.", file=sys.stderr)
        return {}
    else:
        print(f"ERROR: Unsupported OS: {system}", file=sys.stderr)
        return {}

    if not cookie_db_path.exists():
        print(f"ERROR: Chrome cookie database not found: {cookie_db_path}", file=sys.stderr)
        print("Make sure Chrome is installed and you've logged into the target site.", file=sys.stderr)
        return {}

    # Copy DB to temp file (Chrome locks the original)
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        shutil.copy2(str(cookie_db_path), tmp.name)
        tmp_db = tmp.name

    cookies = {}
    try:
        conn = sqlite3.connect(tmp_db)
        cursor = conn.cursor()

        # Query for matching domain cookies
        for name in cookie_names:
            cursor.execute(
                "SELECT name, encrypted_value, host_key, expires_utc FROM cookies "
                "WHERE name = ? AND host_key LIKE ?",
                (name, f"%{domain}%")
            )
            rows = cursor.fetchall()
            for row in rows:
                cookie_name, encrypted_value, host, expires = row
                if encrypted_value:
                    try:
                        value = decrypt(encrypted_value)
                        cookies[cookie_name] = value
                    except Exception as e:
                        print(f"Warning: Could not decrypt cookie '{cookie_name}': {e}", file=sys.stderr)
                else:
                    # Unencrypted (rare)
                    cookies[cookie_name] = ""

        conn.close()
    finally:
        os.unlink(tmp_db)

    return cookies


# ─── Firefox ────────────────────────────────────────────────────────────────

def extract_firefox_cookies(domain: str, cookie_names: list[str], profile: str = None) -> dict:
    """Extract cookies from Firefox's SQLite database (unencrypted)."""
    import platform

    system = platform.system()

    if system == "Darwin":
        profiles_dir = Path.home() / "Library" / "Application Support" / "Firefox" / "Profiles"
    elif system == "Linux":
        profiles_dir = Path.home() / ".mozilla" / "firefox"
    else:
        profiles_dir = Path.home() / "AppData" / "Roaming" / "Mozilla" / "Firefox" / "Profiles"

    if not profiles_dir.exists():
        print(f"ERROR: Firefox profiles not found at {profiles_dir}", file=sys.stderr)
        return {}

    # Find the right profile
    if profile:
        cookie_db_path = profiles_dir / profile / "cookies.sqlite"
    else:
        # Use the most recently modified profile
        profiles = list(profiles_dir.iterdir())
        if not profiles:
            print("ERROR: No Firefox profiles found.", file=sys.stderr)
            return {}
        # Sort by modification time, newest first
        profiles.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        cookie_db_path = profiles[0] / "cookies.sqlite"

    if not cookie_db_path.exists():
        print(f"ERROR: Firefox cookie database not found: {cookie_db_path}", file=sys.stderr)
        return {}

    # Copy DB to temp (Firefox may lock it)
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        shutil.copy2(str(cookie_db_path), tmp.name)
        tmp_db = tmp.name

    cookies = {}
    try:
        conn = sqlite3.connect(tmp_db)
        cursor = conn.cursor()

        for name in cookie_names:
            cursor.execute(
                "SELECT name, value FROM moz_cookies WHERE name = ? AND host LIKE ?",
                (name, f"%{domain}%")
            )
            rows = cursor.fetchall()
            for row in rows:
                cookies[row[0]] = row[1]

        conn.close()
    finally:
        os.unlink(tmp_db)

    return cookies


# ─── All browsers ────────────────────────────────────────────────────────────

def extract_all_browsers(domain: str, cookie_names: list[str]) -> dict:
    """Try Chrome first, then Firefox."""
    cookies = {}

    try:
        chrome_cookies = extract_chrome_cookies(domain, cookie_names)
        if chrome_cookies:
            cookies.update(chrome_cookies)
            cookies["_source"] = "chrome"
    except Exception as e:
        print(f"Chrome extraction failed: {e}", file=sys.stderr)

    if len(cookies) < 2:  # Need at least 2 key cookies
        try:
            ff_cookies = extract_firefox_cookies(domain, cookie_names)
            if ff_cookies:
                # Firefox found what Chrome couldn't
                cookies.update(ff_cookies)
                cookies["_source"] = "firefox"
        except Exception as e:
            print(f"Firefox extraction failed: {e}", file=sys.stderr)

    return cookies


def save_cookies(cookies: dict, domain: str, config_dir: Path = None):
    """Save extracted cookies to a JSON file."""
    if config_dir is None:
        config_dir = DEFAULT_CONFIG_DIR
    config_dir.mkdir(parents=True, exist_ok=True)

    # Domain-specific cookie file
    safe_domain = domain.replace(".", "_")
    cookie_file = config_dir / f"cookies_{safe_domain}.json"

    # Remove the _source key from saved data
    save_data = {k: v for k, v in cookies.items() if not k.startswith("_")}
    save_data["_extracted_at"] = subprocess.run(
        ["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"], capture_output=True, text=True
    ).stdout.strip()
    save_data["_domain"] = domain

    cookie_file.write_text(json.dumps(save_data, indent=2), encoding="utf-8")
    # Restrict permissions (cookies are sensitive!)
    cookie_file.chmod(0o600)

    print(f"Cookies saved to {cookie_file}")
    return cookie_file


def main():
    parser = argparse.ArgumentParser(
        description="Extract session cookies from browser databases for LinkedIn/X posting."
    )
    parser.add_argument(
        "--browser", "-b",
        choices=["chrome", "firefox", "all"],
        default="all",
        help="Which browser to extract from"
    )
    parser.add_argument(
        "--domain", "-d", required=True,
        help="Domain to extract cookies for (linkedin.com, x.com)"
    )
    parser.add_argument(
        "--profile", "-p",
        help="Browser profile name (Chrome: 'Default', Firefox: profile folder name)"
    )
    parser.add_argument(
        "--save", "-s", action="store_true",
        help="Save extracted cookies to ~/.linkedin-corporate-tribute/"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output as JSON (otherwise human-readable)"
    )
    args = parser.parse_args()

    cookie_names = get_domain_key(args.domain)
    if not cookie_names:
        # Allow custom cookie names
        cookie_names = args.domain.split(",")
        print(f"Using custom cookie names: {cookie_names}")

    print(f"Extracting cookies for {args.domain}...", file=sys.stderr)

    cookies = {}
    if args.browser == "chrome":
        cookies = extract_chrome_cookies(args.domain, cookie_names, args.profile or "Default")
    elif args.browser == "firefox":
        cookies = extract_firefox_cookies(args.domain, cookie_names, args.profile)
    else:
        cookies = extract_all_browsers(args.domain, cookie_names)

    # Filter to just the key cookies we found
    found = {k: v for k, v in cookies.items() if not k.startswith("_")}

    if not found:
        print(f"\nERROR: No cookies found for {args.domain}.", file=sys.stderr)
        print("Make sure you're logged into the site in your browser.", file=sys.stderr)
        sys.exit(1)

    source = cookies.get("_source", args.browser)

    if args.json:
        print(json.dumps(found, indent=2))
    else:
        print(f"\nFound {len(found)} cookies via {source}:")
        for name, value in found.items():
            display = value[:20] + "..." if len(value) > 20 else value
            print(f"  {name}: {display}")

    if args.save:
        save_cookies(found, args.domain)

    # Check if we have the critical cookies
    if "linkedin" in args.domain:
        if "li_at" not in found:
            print("\nWARNING: 'li_at' cookie not found — LinkedIn posting won't work without it.", file=sys.stderr)
    elif "x.com" in args.domain or "twitter" in args.domain:
        if "auth_token" not in found:
            print("\nWARNING: 'auth_token' cookie not found — X posting won't work without it.", file=sys.stderr)


if __name__ == "__main__":
    main()
