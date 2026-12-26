from flask import Blueprint, render_template

from critiquebrainz.db import users as db_users

moderators_bp = Blueprint('moderators', __name__)


@moderators_bp.route('/')
def mods_list():
    mods_data = db_users.get_moderators()
    mods = [
        {
            'critiquebrainz_id': mod['id'],
            'musicbrainz_username': mod['musicbrainz_username'],
        }
        for mod in mods_data
    ]
    mods = sorted(mods, key=lambda k: k['musicbrainz_username'].lower())
    return render_template('moderators/moderators.html', moderators=mods)