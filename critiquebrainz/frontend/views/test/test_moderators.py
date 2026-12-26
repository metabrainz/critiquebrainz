from critiquebrainz.db import users as db_users
from critiquebrainz.frontend.testing import FrontendTestCase


class ModeratorsTestCase(FrontendTestCase):

    def test_moderators(self):
        mod = db_users.create(
            display_name="Mod User",
            musicbrainz_username="mod_user",
            musicbrainz_row_id=101,
        )
        db_users.set_moderator(mod['musicbrainz_username'], True)
        regular = db_users.create(
            display_name="Regular User",
            musicbrainz_username="regular_user",
            musicbrainz_row_id=102,
        )

        response = self.client.get('/moderators/')
        self.assert200(response)
        html = response.data.decode()
        self.assertIn(mod['musicbrainz_username'], html)
        self.assertNotIn(regular['musicbrainz_username'], html)