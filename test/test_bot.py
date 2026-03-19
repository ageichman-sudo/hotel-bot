import asyncio
from aiogram import Bot
from bot.config import BOT_TOKEN

async def test():
    bot = Bot(token=BOT_TOKEN)
    me = await bot.get_me()
    print(f"Bot: @{me.username}")
    print(f"Name: {me.first_name}")
    await bot.close()

if __name__ == "__main__":
    asyncio.run(test())
