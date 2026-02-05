print("DEBUG: Inside states.py - Start")
from aiogram.fsm.state import State, StatesGroup
print("DEBUG: Inside states.py - After import")

class Registration(StatesGroup):
    waiting_for_consent = State()
    waiting_for_contact = State()
    waiting_for_name = State()
    waiting_for_age = State()
    waiting_for_age_pref_min = State()
    waiting_for_age_pref_max = State()
    waiting_for_location = State()
    waiting_for_bio = State()
    waiting_for_desired_bio = State()
    waiting_for_relationship_type = State()
    waiting_for_photo = State()
    confirmation = State()

class AdminState(StatesGroup):
    waiting_for_announcement = State()
    waiting_for_ban_user_id = State()
    waiting_for_ban_duration = State()
    waiting_for_channel_id = State()
    waiting_for_confirm_channel_id = State()
    waiting_for_match_user_id = State()
    waiting_for_dm_message = State()
    waiting_for_dm_user_id = State()
    # New V2 States
    waiting_for_rejection_reason = State() # For profile rejection
    waiting_for_shadow_ban_user_id = State()
    # Manual Add User (Full Profile)
    waiting_for_add_user_id = State()
    waiting_for_add_user_gender = State()
    waiting_for_add_user_name = State()
    waiting_for_add_user_age = State()
    waiting_for_add_user_age_pref_min = State()
    waiting_for_add_user_age_pref_max = State()
    waiting_for_add_user_location = State()
    waiting_for_add_user_bio = State()
    waiting_for_add_user_desired_bio = State()
    waiting_for_add_user_rel_type = State()

class SearchState(StatesGroup):
    waiting_for_search_id = State()

class ReportState(StatesGroup):
    waiting_for_report_reason = State()

class MatchState(StatesGroup):
    waiting_for_match_accept = State()

class EditProfile(StatesGroup):
    waiting_for_name = State()
    waiting_for_age = State()
    waiting_for_location = State()
    waiting_for_bio = State()
    waiting_for_photo = State()
    waiting_for_relationship_type = State()
print("DEBUG: Inside states.py - End")
