"""Gitmm 后台 API 客户端 —— HTTP/HTTPS 自适应连接。"""
from __future__ import annotations

import json
import socket
from typing import Any, Optional

import urllib.request
import urllib.error


_HOST = "osdepk.cn"
_PATH_HTTP = "http://osdepk.cn/sub/gitmm/api"
_PATH_HTTPS = "https://osdepk.cn/sub/gitmm/api"

# 超时时间（秒）
HTTP_TIMEOUT = 2
HTTPS_TIMEOUT = 10

# 全局：是否已检测到 HTTPS 可用
_https_preferred = False


def _do_request(
    endpoint: str,
    method: str = "GET",
    data: Optional[dict] = None,
    params: Optional[dict] = None,
    protocol: str = "http",
    timeout: int = HTTP_TIMEOUT,
) -> Optional[dict]:
    """执行单次 HTTP 请求，返回解析后的 JSON 字典。"""
    base = _PATH_HTTPS if protocol == "https" else _PATH_HTTP
    url = f"{base}/{endpoint}"

    if params:
        from urllib.parse import urlencode
        url += "?" + urlencode(params)

    try:
        body = None
        if method == "POST" and data:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(url, data=body, headers={
            "User-Agent": "Gitmm-Desktop/1.0",
            "Accept": "application/json",
        })
        if method == "POST":
            req.add_header("Content-Type", "application/json")

        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, socket.timeout, OSError):
        return None
    except Exception:
        return None


def api_request(
    endpoint: str,
    method: str = "GET",
    data: Optional[dict] = None,
    params: Optional[dict] = None,
) -> Optional[dict]:
    """执行 API 请求，自动 HTTP → HTTPS 切换。

    策略：
    1. 若已检测到 HTTPS 可用，直接用 HTTPS
    2. 否则优先 HTTP（2 秒超时），失败后切 HTTPS 重试
    3. HTTPS 成功后，后续请求均使用 HTTPS
    """
    global _https_preferred

    if _https_preferred:
        return _do_request(endpoint, method, data, params, "https", HTTPS_TIMEOUT)

    # 先尝试 HTTP
    result = _do_request(endpoint, method, data, params, "http", HTTP_TIMEOUT)
    if result is not None:
        return result

    # HTTP 失败，切 HTTPS 重试
    result = _do_request(endpoint, method, data, params, "https", HTTPS_TIMEOUT)
    if result is not None:
        _https_preferred = True
    return result


# ===== 便捷接口 =====

def check_update(current_version: str) -> Optional[dict]:
    """检查更新。

    Returns:
        dict with keys: has_update, latest_version, download_url, changelog, force_update
        或 None（网络错误）
    """
    result = api_request("update/check.php", params={"version": current_version})
    if result is None:
        return None
    if result.get("code") != 0:
        return None
    return result.get("data")


def report_user(
    machine_code: str = "",
    device_id: str = "",
    username: str = "",
    device_name: str = "",
    app_version: str = "",
) -> bool:
    """上报用户信息。

    Returns:
        True 上报成功，False 失败
    """
    payload: dict[str, str] = {}
    if machine_code:
        payload["machine_code"] = machine_code
    if device_id:
        payload["device_id"] = device_id
    if username:
        payload["username"] = username
    if device_name:
        payload["device_name"] = device_name
    if app_version:
        payload["app_version"] = app_version

    if not payload.get("machine_code") and not payload.get("device_id"):
        return False

    result = api_request("users/report.php", method="POST", data=payload)
    if result is None:
        return False
    return result.get("code") == 0


def get_downloads(platform: str = "windows") -> Optional[list[dict]]:
    """获取下载链接列表。

    Returns:
        list of dict with keys: id, platform, disk_name, disk_url, sort_order
        或 None（网络错误）
    """
    result = api_request("downloads.php", params={"platform": platform})
    if result is None:
        return None
    if result.get("code") != 0:
        return None
    return result.get("data", [])


def get_menus() -> Optional[list[dict]]:
    """获取动态菜单列表。

    Returns:
        list of dict with keys: id, title, url, icon, sort
        或 None（网络错误）
    """
    result = api_request("menus.php")
    if result is None:
        return None
    if result.get("code") != 0:
        return None
    return result.get("data", {}).get("menus", [])