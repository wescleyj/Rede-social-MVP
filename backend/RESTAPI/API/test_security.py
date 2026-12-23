from rest_framework.test import APITestCase

from .models import Post, Report, User


class SecurityTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", email="o@example.com", password="Str0ng-pass-1", name="Owner", is_private=True)
        self.stranger = User.objects.create_user(username="stranger", email="s@example.com", password="Str0ng-pass-1", name="Stranger")
        self.secret = Post.objects.create(author=self.owner, content="private content")

    def test_registration_cannot_grant_superuser(self):
        self.client.post("/api/auth/register/", {"username": "eve", "email": "e@example.com", "password": "Str0ng-pass-1", "name": "Eve", "is_superuser": True}, format="json")
        self.assertFalse(User.objects.get(username="eve").is_superuser)

    def test_registration_rejects_common_password(self):
        response = self.client.post("/api/auth/register/", {"username": "bob", "email": "b@example.com", "password": "password", "name": "Bob"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_stranger_cannot_read_someone_elses_report(self):
        report = Report.objects.create(author=self.owner, reported_id=self.stranger.id, reported_type="user")
        self.client.force_authenticate(self.stranger)
        self.assertIn(self.client.get(f"/api/reports/info/{report.id}/").status_code, (403, 404))

    def test_stranger_cannot_read_private_post_by_commenting(self):
        self.client.force_authenticate(self.stranger)
        response = self.client.post("/api/comments/create/", {"post_id": self.secret.id, "content": "hi"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_stranger_cannot_like_or_repost_private_post(self):
        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.client.post(f"/api/posts/like/{self.secret.id}/").status_code, 403)
        self.assertEqual(self.client.post(f"/api/posts/repost/{self.secret.id}/").status_code, 403)

    def test_stranger_cannot_read_private_post_by_reporting(self):
        self.client.force_authenticate(self.stranger)
        response = self.client.post("/api/reports/create/", {"reported_id": self.secret.id, "reported_type": "post"}, format="json")
        self.assertNotIn("private content", str(response.data))

    def test_admin_can_still_create_admins(self):
        admin = User.objects.create_superuser(username="root", email="r@example.com", password="Str0ng-pass-1", name="Root")
        self.client.force_authenticate(admin)
        self.client.post("/api/auth/register/", {"username": "adm2", "email": "a@example.com", "password": "Str0ng-pass-1", "name": "A", "is_superuser": True}, format="json")
        self.assertTrue(User.objects.get(username="adm2").is_superuser)

    def test_comment_does_not_expose_private_post(self):
        fan = User.objects.create_user(username="fan", email="f@example.com", password="Str0ng-pass-1", name="Fan")
        fan.following.add(self.owner)
        comment = self.secret.comments.create(author=fan, content="ok")
        self.stranger.following.add(fan)
        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.client.get(f"/api/comments/info/{comment.id}/").status_code, 403)
