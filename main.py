"""
Telegram Bot：在指定群组接收 E-Hentai 画廊链接，排队执行流水线并推送到频道。
支持定时爬取画廊列表自动发现新作品。
"""
import asyncio
from loguru import logger
from telegram.ext import Application

from config.config import cfg
from handlers import register_all_handlers
from workers import pipeline_worker
from utils.db import init_db, close_db
from utils.tag_translator import load_tag_map
from utils.crawler import run_crawl_cycle
from scheduler import register_scheduled_jobs

logger.add("bot.log", encoding="utf-8", rotation="5 MB")


async def _crawl_loop(application: Application):
    """JobQueue 不可用时的备用：每 crawl_interval 秒执行一次 run_crawl_cycle。"""
    interval = int(cfg.get("crawl_interval") or 3600)
    await asyncio.sleep(30)
    while True:
        try:
            await run_crawl_cycle(
                admin_ids=cfg.get("admin") or [],
                bot=application.bot,
            )
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.exception(f"定时爬取异常: {e}")
        await asyncio.sleep(interval)


async def post_init(application: Application):
    await init_db()
    await load_tag_map()
    await application.bot.set_my_commands([])
    register_scheduled_jobs(application)
    if (
        application.job_queue is None
        and cfg.get("crawl_enabled")
    ):
        asyncio.create_task(_crawl_loop(application))
        logger.info("已启用 asyncio 备用定时爬取（JobQueue 不可用）")
    asyncio.create_task(pipeline_worker(application))


async def post_shutdown(application: Application):
    await close_db()


def main():
    token = cfg.get("BOT_TOKEN")
    if not token:
        raise ValueError("未配置 BOT_TOKEN")
    builder = (
        Application.builder()
        .token(token)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
    )
    if cfg.get("proxy"):
        builder = builder.proxy(cfg["proxy"])
    app = builder.build()
    register_all_handlers(app)
    logger.info("Bot 启动中…")
    app.run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()
