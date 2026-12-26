from unittest import TestCase, mock

import critiquebrainz.db.license as db_license
import critiquebrainz.db.review as db_review
import critiquebrainz.db.users as db_users
from critiquebrainz.data.testing import DataTestCase
from critiquebrainz.db import webhook_handlers


class WebhookHandlersTestCase(TestCase):

    @mock.patch("critiquebrainz.db.webhook_handlers.db_users")
    def test_handle_user_updated_updates_username_and_email(self, db_users):
        user = {
            "id": "cb-user-id",
            "display_name": "old_name",
            "musicbrainz_username": "old_name",
            "musicbrainz_row_id": 1,
            "email": "old@example.com",
        }
        updated_user = dict(user, musicbrainz_username="new_name", display_name="new_name")
        db_users.get_by_mb_row_id.return_value = user
        db_users.update_username.return_value = updated_user

        webhook_handlers.handle_user_updated({
            "user_id": 1,
            "new": {
                "name": "new_name",
                "email": "new@example.com",
            },
            "old": {
                "name": "old_name",
                "email": None,
            },
        }, "delivery-id")

        db_users.get_by_mb_row_id.assert_called_once_with(1, "old_name")
        db_users.update_mb_row_id.assert_not_called()
        db_users.update_username.assert_called_once_with(user, "new_name")
        db_users.update.assert_called_once_with("cb-user-id", {"email": "new@example.com"})

    @mock.patch("critiquebrainz.db.webhook_handlers.db_users")
    def test_handle_user_updated_updates_email_only(self, db_users):
        user = {
            "id": "cb-user-id",
            "display_name": "old_name",
            "musicbrainz_username": "old_name",
            "musicbrainz_row_id": 1,
            "email": None,
        }
        db_users.get_by_mb_row_id.return_value = user

        webhook_handlers.handle_user_updated({
            "user_id": 1,
            "new": {
                "email": "new@example.com",
            },
            "old": {
                "email": None,
            },
        }, "delivery-id")

        db_users.get_by_mb_row_id.assert_called_once_with(1, None)
        db_users.update_username.assert_not_called()
        db_users.update.assert_called_once_with("cb-user-id", {"email": "new@example.com"})

    @mock.patch("critiquebrainz.db.webhook_handlers.db_users")
    def test_handle_user_updated_returns_when_no_relevant_changes(self, db_users):
        webhook_handlers.handle_user_updated({
            "user_id": 1,
            "new": {
                "irrelevant": "value",
            },
        }, "delivery-id")

        db_users.get_by_mb_row_id.assert_not_called()
        db_users.update_username.assert_not_called()
        db_users.update.assert_not_called()

    @mock.patch("critiquebrainz.db.webhook_handlers.db_users")
    def test_handle_user_updated_returns_when_user_is_missing(self, db_users):
        db_users.get_by_mb_row_id.return_value = None

        webhook_handlers.handle_user_updated({
            "user_id": 1,
            "new": {
                "name": "new_name",
            },
        }, "delivery-id")

        db_users.get_by_mb_row_id.assert_called_once_with(1, None)
        db_users.update_username.assert_not_called()
        db_users.update.assert_not_called()

    @mock.patch("critiquebrainz.db.webhook_handlers.db_users")
    def test_handle_user_updated_stores_row_id_of_user_found_by_old_name(self, db_users):
        user = {
            "id": "cb-user-id",
            "display_name": "old_name",
            "musicbrainz_username": "old_name",
            "musicbrainz_row_id": None,
        }
        user_with_row_id = dict(user, musicbrainz_row_id=1)
        db_users.get_by_mb_row_id.return_value = user
        db_users.update_mb_row_id.return_value = user_with_row_id

        webhook_handlers.handle_user_updated({
            "user_id": 1,
            "new": {
                "name": "new_name",
            },
            "old": {
                "name": "old_name",
            },
        }, "delivery-id")

        db_users.get_by_mb_row_id.assert_called_once_with(1, "old_name")
        db_users.update_mb_row_id.assert_called_once_with(user, 1)
        db_users.update_username.assert_called_once_with(user_with_row_id, "new_name")

    @mock.patch("critiquebrainz.db.webhook_handlers.db_users")
    def test_handle_user_deleted_deletes_user(self, db_users):
        db_users.get_by_mb_row_id.return_value = {"id": "cb-user-id"}

        webhook_handlers.handle_user_deleted({"user_id": 1}, "delivery-id")

        db_users.get_by_mb_row_id.assert_called_once_with(1)
        db_users.delete.assert_called_once_with("cb-user-id")

    @mock.patch("critiquebrainz.db.webhook_handlers.db_users")
    def test_handle_user_deleted_returns_when_user_is_missing(self, db_users):
        db_users.get_by_mb_row_id.return_value = None

        webhook_handlers.handle_user_deleted({"user_id": 1}, "delivery-id")

        db_users.get_by_mb_row_id.assert_called_once_with(1)
        db_users.delete.assert_not_called()


class WebhookHandlersDataTestCase(DataTestCase):

    def test_handle_user_updated_renames_user_without_row_id(self):
        user = db_users.create(display_name="old_name", musicbrainz_username="old_name")
        license = db_license.create(id="Test", full_name="Test License")
        review = db_review.create(
            entity_id="e7aad618-fa86-3983-9e77-405e21796eca",
            entity_type="release_group",
            text="Testing!",
            user_id=user["id"],
            is_draft=False,
            license_id=license["id"],
        )

        webhook_handlers.handle_user_updated({
            "user_id": 42,
            "new": {
                "name": "new_name",
            },
            "old": {
                "name": "old_name",
            },
        }, "delivery-id")

        self.assertIsNone(db_users.get_by_mbid("old_name"))
        renamed = db_users.get_by_mbid("new_name")
        self.assertEqual(renamed["id"], user["id"])
        self.assertEqual(renamed["musicbrainz_row_id"], 42)
        self.assertEqual(renamed["display_name"], "new_name")
        self.assertEqual([r["id"] for r in db_users.reviews(renamed["id"])], [review["id"]])

        # Logging in with the new username finds the same user instead of creating a new one
        logged_in = db_users.get_or_create(42, "new_name", new_user_data={
            "display_name": "new_name",
        })
        self.assertEqual(logged_in["id"], user["id"])
