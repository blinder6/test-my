from config import config
from db import get_user

async def is_creator(user_id: int) -> bool:
    if user_id == config.creator_id:
        return True
    user = await get_user(user_id)
    return user and user['role'] == 'creator'

async def is_owner(user_id: int) -> bool:
    if user_id in config.owner_ids or await is_creator(user_id):
        return True
    user = await get_user(user_id)
    return user and user['role'] in ['owner', 'creator']

async def is_admin(user_id: int) -> bool:
    if user_id in config.admin_ids or await is_owner(user_id):
        return True
    user = await get_user(user_id)
    return user and user['role'] in ['admin', 'owner', 'creator']
