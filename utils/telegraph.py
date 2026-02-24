"""
Telegraph 页面生成：多图分页，每页最多 200 张。
复用 archive-at-home server/utils/preview.py 思路。
"""
import math
from config.config import cfg
from telegraph import Telegraph


def _telegraph_client():
    token = cfg.get("ph_token")
    if not token:
        raise ValueError("未配置 ph_token")
    return Telegraph(access_token=token)


def create_gallery_pages(title: str, image_urls: list, thumb_url: str = "") -> tuple[str, str | None]:
    """
    创建一或多个 Telegraph 页，每页最多 200 张图。
    仅使用图床图片（image_urls），不使用 thumb_url，保证 Telegraph 内图片均来自图床。
    当总页数 > 100 时，额外创建导航页（每 100 页一组链接）。
    返回 (主链接, 首页链接或None)：主链接为导航页（>100 页时）或首页；>100 页时首页链接为第一页 URL 供频道文案同时展示。
    """
    if not image_urls:
        raise ValueError("image_urls 为空")
    MAX_PER_PAGE = 200
    total = len(image_urls)
    pages = math.ceil(total / MAX_PER_PAGE)
    te = _telegraph_client()
    author = cfg.get("author_name") or "Bot"
    author_url = cfg.get("author_url") or ""

    first_path = None
    page_paths = []
    for i in range(pages):
        start = i * MAX_PER_PAGE
        end = start + MAX_PER_PAGE
        part_urls = image_urls[start:end]
        content = [{"tag": "img", "attrs": {"src": u}} for u in part_urls]
        page_title = f"{title} ({i+1}/{pages})" if pages > 1 else title
        page = te.create_page(
            title=page_title,
            content=content,
            author_name=author,
            author_url=author_url,
        )
        path = page.get("path")
        if path:
            page_paths.append(path)
            if first_path is None:
                first_path = path
    if not first_path:
        raise RuntimeError("Telegraph 未返回 path")

    first_page_url = f"https://telegra.ph/{first_path}"
    if pages > 100:
        base_url = "https://telegra.ph/"
        nav_content = []
        for k, i in enumerate(range(0, pages, 100)):
            start_page = i + 1
            end_page = min(i + 100, pages)
            part_label = f"Part {k+1}（第 {start_page}–{end_page} 页）"
            part_url = base_url + page_paths[i]
            nav_content.append({
                "tag": "p",
                "children": [
                    {"tag": "a", "attrs": {"href": part_url}, "children": [part_label]}
                ],
            })
        nav_page = te.create_page(
            title=f"{title} - 导航",
            content=nav_content,
            author_name=author,
            author_url=author_url,
        )
        nav_path = nav_page.get("path")
        if nav_path:
            return (f"https://telegra.ph/{nav_path}", first_page_url)
    return (first_page_url, None)
