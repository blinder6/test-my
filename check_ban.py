from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message
from db import get_user
import time

class BanCheckMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        user = await get_user(event.from_user.id)
        if user and user['is_banned']:
            if user['ban_until'] > 0 and user['ban_until'] < time.time():
                # Ban expired (logic to unban could be here or just allow)
                pass 
            else:
                await event.answer("🚫 حساب کاربری شما مسدود شده است.")
                return
        
        return await handler(event, data)
