"""Local DISTILLER PRO API."""
import asyncio
import ipaddress
import re
import aiohttp

class InvalidAuth(Exception):
    """Controller rejected the API key."""

def validate_host(value: str) -> str:
    addr = ipaddress.IPv4Address(value.strip())
    if not addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_unspecified:
        raise ValueError("Use the controller's private IPv4 address")
    return str(addr)

async def fetch_state(session, host, key):
    host = validate_host(host)
    if not re.fullmatch(r"[a-f0-9]{32}", key):
        raise InvalidAuth
    async with session.get(
        f"http://{host}/api/ha/local/state",
        headers={"X-Thermo-Key": key},
        timeout=aiohttp.ClientTimeout(total=5),
        allow_redirects=False,
    ) as response:
        if response.status == 403:
            raise InvalidAuth
        response.raise_for_status()
        if response.status != 200:
            raise ValueError("Unexpected HTTP response")
        data = await response.json()
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ValueError("Unsupported API schema")
    if not isinstance(data.get("id"), str) or not re.fullmatch(r"[0-9a-f]{12}", data["id"]):
        raise ValueError("Invalid device ID")
    if not isinstance(data.get("state"), dict) or "firmware" not in data["state"]:
        raise ValueError("Invalid controller state")
    return data
