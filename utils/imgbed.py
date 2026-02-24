"""
图床上传：CloudFlare ImgBed 风格 API。
POST /upload，multipart/form-data，Authorization: Bearer <token>。
参考：https://cfbed.sanyue.de/api/
网络波动时自动重试，超时 60 秒。
"""
import os
import asyncio
from loguru import logger
from config.config import cfg
from utils.http_client import http

# 脱敏：日志中不打印完整 Token
def _mask_token(t: str) -> str:
    if not t or len(t) < 8:
        return "***"
    return t[:4] + "***" + t[-2:]

# 图床请求超时与重试
UPLOAD_TIMEOUT = 60
UPLOAD_RETRIES = 3
UPLOAD_RETRY_DELAY = 2


async def upload_image(file_path: str) -> str:
    """
    上传单张图片到图床，返回可访问的图片 URL。
    失败时自动重试 3 次，每次间隔 2 秒，单次请求超时 60 秒。
    失败抛出异常。
    """
    base = (cfg.get("imgbed_base_url") or "").rstrip("/")
    token = cfg.get("imgbed_api_token")
    if not base or not token:
        raise ValueError("未配置 imgbed_base_url 或 imgbed_api_token")
    url = f"{base}/upload"
    headers = {"Authorization": f"Bearer {token}"}
    if not os.path.isfile(file_path):
        raise FileNotFoundError(file_path)
    last_error = None
    for attempt in range(1, UPLOAD_RETRIES + 1):
        try:
            with open(file_path, "rb") as f:
                resp = await http.post(
                    url,
                    headers=headers,
                    files={"file": (os.path.basename(file_path), f, "image/jpeg")},
                    timeout=UPLOAD_TIMEOUT,
                )
            logger.debug(f"imgbed upload status={getattr(resp, 'status_code', None)} file={os.path.basename(file_path)}")
            if resp.status_code != 200:
                logger.warning(f"imgbed upload failed status={resp.status_code} token={_mask_token(token)}")
                resp.raise_for_status()
            raw = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            data = raw if isinstance(raw, dict) else {}
            out_url = data.get("url") or (data.get("data") or {}).get("url")
            if not out_url and isinstance(raw, list) and len(raw) > 0 and isinstance(raw[0], dict):
                src = raw[0].get("src")
                if src:
                    out_url = f"{base.rstrip('/')}{src}" if src.startswith("/") else f"{base}/{src}"
            if not out_url:
                raise ValueError(f"图床返回中无法解析 URL，结构: {type(raw).__name__} {list(raw)[:3] if isinstance(raw, (dict, list)) else ''}")
            return out_url
        except Exception as e:
            last_error = e
            if attempt < UPLOAD_RETRIES:
                logger.warning(f"imgbed upload 第 {attempt} 次失败，{UPLOAD_RETRY_DELAY}s 后重试: {e}")
                await asyncio.sleep(UPLOAD_RETRY_DELAY)
            else:
                logger.error(f"imgbed upload fail {os.path.basename(file_path)}: {e}")
                raise last_error
    raise last_error
