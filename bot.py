import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import F

import yt_dlp
import os
from aiohttp import web  # Для keep alive

TOKEN = os.getenv('8274701420:AAF3tM1TlT0OGNJNlNDEy_SH9Gk6_wNHjwM')

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)


class DownloadStates(StatesGroup):
    waiting_for_link = State()


@dp.message(CommandStart())
async def start_command(message: Message):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Скачать видео", callback_data="download")]]
    )
    await message.answer(
        "Привет! Отправь ссылку на видео из YouTube или Instagram (публичное).",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@dp.callback_query(F.data == "download")
async def request_link(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Отправь ссылку на видео:")
    await state.set_state(DownloadStates.waiting_for_link)
    await callback.answer()


@dp.message(DownloadStates.waiting_for_link)
async def process_link(message: Message, state: FSMContext):
    url = message.text.strip()
    await message.answer("Обрабатываю... (5–30 сек)")

    ydl_opts = {
        'format': 'best[height<=720][ext=mp4]/best',
        'noplaylist': True,
        'quiet': True,
        'retries': 10,
        'http_headers': {'User-Agent': 'Mozilla/5.0'},
        'geo_bypass': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        if 'url' in info:
            direct_url = info['url']
        elif 'formats' in info:
            for f in info['formats']:
                if f.get('ext') == 'mp4' and f.get('height', 0) <= 720 and f.get('acodec') != 'none':
                    direct_url = f['url']
                    break
            else:
                raise Exception("Нет подходящего формата")
        else:
            raise Exception("Не удалось получить ссылку")

        title = info.get('title', 'Видео')
        await message.answer_video(video=direct_url, caption=f"{title}\nИсточник: {url}")
        await message.answer("Готово!")

    except Exception:
        await message.answer("Не удалось скачать 😔 Попробуй другую ссылку.")

    await state.clear()


# Веб-сервер для keep alive
async def web_server():
    app = web.Application()
    app.router.add_get('/', lambda req: web.Response(text="Bot alive!"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', os.environ.get('PORT', 8080))
    await site.start()


async def main():
    await asyncio.gather(web_server(), dp.start_polling(bot))


if __name__ == "__main__":
    asyncio.run(main())
