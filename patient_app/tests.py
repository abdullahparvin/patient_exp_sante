from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from openai import OpenAIError

from .models import UserInfo

User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False, OPENAI_API_KEY="")
class AccountTests(TestCase):
    def test_public_pages_render(self):
        for name in ("home", "about", "contact", "login", "register"):
            with self.subTest(route=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_anonymous_users_cannot_read_or_write_profile_or_chat(self):
        for name in ("info", "ask"):
            url = reverse(name)
            for method in (self.client.get, self.client.post):
                with self.subTest(route=name, method=method.__name__):
                    self.assertRedirects(method(url), f"{reverse('login')}?next={url}")

    def test_registration_profile_validation_and_login(self):
        password = "synthetic-password-491!"
        self.assertRedirects(self.client.post(reverse("register"), {
            "username": "test-member", "password1": password, "password2": password,
        }), reverse("info"))
        self.assertRedirects(self.client.get(reverse("ask")), reverse("info"))
        invalid = self.client.post(reverse("info"), {"age": -1, "sex": "invalid"})
        self.assertContains(invalid, "greater than or equal to 0")
        self.assertFalse(UserInfo.objects.exists())
        self.assertRedirects(self.client.post(reverse("info"), {
            "age": 28, "sex": "f", "health": "",
        }), reverse("ask"))
        self.assertEqual(UserInfo.objects.get().age, 28)
        self.assertContains(self.client.get(reverse("info")), 'value="28"')

        self.client.post(reverse("logout"))
        self.assertContains(self.client.post(reverse("login"), {
            "username": "test-member", "password": "invalid",
        }), "Invalid username or password")
        self.assertRedirects(self.client.post(reverse("login"), {
            "username": "test-member", "password": password,
        }), reverse("ask"))

    def test_profile_update_is_scoped_to_current_user(self):
        own = User.objects.create_user("own")
        other = User.objects.create_user("other")
        UserInfo.objects.create(user=own, age=18, sex="m", name="Legacy name")
        UserInfo.objects.create(user=other, age=50, sex="f", health="Private marker")
        self.client.force_login(own)
        self.assertNotContains(self.client.get(reverse("info")), "Private marker")
        self.assertRedirects(self.client.post(reverse("info"), {
            "user": other.pk, "age": 19, "sex": "m", "health": "",
        }), reverse("ask"))
        profile = UserInfo.objects.get(user=own)
        self.assertEqual((profile.age, profile.name), (19, "Legacy name"))
        self.assertEqual(UserInfo.objects.get(user=other).age, 50)

    def test_private_posts_require_csrf_and_logout_requires_post(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(User.objects.create_user("csrf-test"))
        self.assertEqual(client.get(reverse("logout")).status_code, 405)
        for name in ("info", "ask", "logout"):
            with self.subTest(route=name):
                self.assertEqual(client.post(reverse(name)).status_code, 403)
        self.assertIn("_auth_user_id", client.session)
        client.get(reverse("info"))
        token = client.cookies["csrftoken"].value
        self.assertRedirects(client.post(reverse("logout"), {
            "csrfmiddlewaretoken": token,
        }), reverse("home"))
        self.assertNotIn("_auth_user_id", client.session)


@override_settings(SECURE_SSL_REDIRECT=False, OPENAI_API_KEY="mock-credential")
@patch("patient_app.views.OpenAI")
class ChatTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("chat-member")
        self.other = User.objects.create_user("other-member")
        for user in (self.user, self.other):
            UserInfo.objects.create(
                user=user, name="Name marker", location="Location marker",
                age=42, sex="f", health="Health marker",
            )
        self.client.force_login(self.user)
        self.url = reverse("ask")

    def completion(self, sdk):
        create = sdk.return_value.__enter__.return_value.chat.completions.create
        create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="<script>Mock reply</script>"))]
        )
        return create

    def test_chat_retains_context_and_escapes_output(self, sdk):
        create = self.completion(sdk)
        self.assertRedirects(self.client.post(self.url, {"message": "First question"}), self.url)
        page = self.client.get(self.url)
        self.assertContains(page, "First question")
        self.assertContains(page, "&lt;script&gt;Mock reply&lt;/script&gt;")
        self.assertIn("no-store", page.headers["Cache-Control"])
        self.client.post(self.url, {"message": "Second question"})
        prompt = create.call_args.kwargs["messages"]
        self.assertEqual([item["content"] for item in prompt[1::2]], ["First question", "Second question"])
        self.assertFalse(create.call_args.kwargs["store"])
        self.assertEqual(sum(item["content"] == "Second question" for item in prompt), 1)

    def test_profile_context_requires_opt_in_and_excludes_identifiers(self, sdk):
        create = self.completion(sdk)
        self.client.post(self.url, {"message": "Question"})
        self.assertNotIn("Health marker", str(create.call_args))
        self.client.post(self.url, {"message": "Follow-up", "include_profile": "on"})
        self.assertIn("Health marker", str(create.call_args))
        self.assertNotIn("Name marker", str(create.call_args))
        self.assertNotIn("Location marker", str(create.call_args))
        self.client.post(self.url, {"message": "New follow-up"})
        self.assertNotIn("Health marker", str(create.call_args))

    def test_other_accounts_cannot_see_or_send_previous_history(self, sdk):
        create = self.completion(sdk)
        self.client.post(self.url, {"message": "Private test question"})
        other_client = Client()
        other_client.force_login(self.other)
        self.assertNotContains(other_client.get(self.url), "Private test question")
        other_client.post(self.url, {"message": "Another account"})
        self.assertNotIn("Private test question", str(create.call_args))
        self.assertContains(self.client.get(self.url), "Private test question")
        self.client.post(reverse("logout"))
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(self.url), "Private test question")

    def test_history_is_bounded(self, sdk):
        create = self.completion(sdk)
        for number in range(7):
            self.client.post(self.url, {"message": f"Question number {number}"})
        self.assertNotContains(self.client.get(self.url), "Question number 0")
        self.assertEqual(len(create.call_args.kwargs["messages"]), 12)

    def test_invalid_questions_never_call_api(self, sdk):
        for text in ("", " ", "x" * 501):
            self.assertEqual(self.client.post(self.url, {"message": text}).status_code, 400)
        sdk.assert_not_called()

    def test_api_failure_preserves_successful_history(self, sdk):
        create = self.completion(sdk)
        self.client.post(self.url, {"message": "Earlier question"})
        create.side_effect = OpenAIError("Provider details")
        response = self.client.post(self.url, {"message": "Failed question"})
        self.assertContains(response, "could not reply", status_code=503)
        self.assertNotContains(response, "Provider details", status_code=503)
        page = self.client.get(self.url)
        self.assertContains(page, "Earlier question")
        self.assertNotContains(page, "Failed question")

    @override_settings(OPENAI_API_KEY="")
    def test_missing_key_reports_unavailable(self, sdk):
        response = self.client.post(self.url, {"message": "Valid question"})
        self.assertContains(response, "has not been configured", status_code=503)
        sdk.assert_not_called()
