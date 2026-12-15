
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from users.models import User


class AuthenticationTests(APITestCase):

    def setUp(self):
        """
        Create a test user before every test function.
        """

        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="Test@12345",
            phone="9876543210",
            role="CUSTOMER"
        )

        self.login_url = reverse('token_obtain_pair')

    def test_valid_login(self):
        """
        Verify login with valid credentials.
        """

        response = self.client.post(
            self.login_url,
            {
                "username": "testuser",
                "password": "Test@12345"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertIn("user", response.data)

        self.assertEqual(
            response.data["user"]["username"],
            "testuser"
        )

        self.assertEqual(
            response.data["user"]["role"],
            "CUSTOMER"
        )

        self.assertIsNone(response.data["user"]["branch"])

    def test_invalid_password(self):
        """
        Verify login with an incorrect password.
        """

        response = self.client.post(
            self.login_url,
            {
                "username": "testuser",
                "password": "WrongPassword123"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_username(self):
        """
        Verify login with a username that does not exist.
        """

        response = self.client.post(
            self.login_url,
            {
                "username": "unknownuser",
                "password": "Test@12345"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_password(self):
        """
        Verify login without providing a password.
        """

        response = self.client.post(
            self.login_url,
            {
                "username": "testuser"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_username(self):
        """
        Verify login without providing a username.
        """

        response = self.client.post(
            self.login_url,
            {
                "password": "Test@12345"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
