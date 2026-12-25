
from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

class AuthTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='Current!Password2026'
        )

    def authenticate_user(self):
        refresh = RefreshToken.for_user(self.user)
        self.refresh_token = str(refresh)

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}'
        )

        return refresh

    def test_register_success(self):
        response = self.client.post('/api/auth/register/', {
            'username': 'newuser',
            'email': 'new@example.com',
            'password': 'Very!StrongPass2026',
            'password2': 'Very!StrongPass2026',
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertNotIn('token', response.data)

        self.assertTrue(
            User.objects.filter(username='newuser').exists()
        )

    def test_register_password_mismatch(self):
        response = self.client.post('/api/auth/register/', {
            'username': 'newuser2',
            'email': 'new2@example.com',
            'password': 'Very!StrongPass2026',
            'password2': 'Different!Pass2026',
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_register_rejects_numeric_password(self):
        response = self.client.post('/api/auth/register/', {
            'username': 'numericuser',
            'email': 'numeric@example.com',
            'password': '12345678',
            'password2': '12345678',
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_login_success(self):
        response = self.client.post('/api/auth/login/', {
            'username': 'testuser',
            'password': 'Current!Password2026',
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertNotIn('token', response.data)

    def test_login_wrong_password(self):
        response = self.client.post('/api/auth/login/', {
            'username': 'testuser',
            'password': 'incorrectpass123',
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_refresh_returns_rotated_tokens(self):
        refresh = RefreshToken.for_user(self.user)
        original_refresh = str(refresh)

        response = self.client.post('/api/auth/refresh/', {
            'refresh': original_refresh,
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

        self.assertNotEqual(
            response.data['refresh'],
            original_refresh
        )

        replay_response = self.client.post('/api/auth/refresh/', {
            'refresh': original_refresh,
        }, format='json')

        self.assertIn(
            replay_response.status_code,
            [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_401_UNAUTHORIZED
            ]
        )

    def test_logout_requires_authentication(self):
        refresh = RefreshToken.for_user(self.user)

        response = self.client.post('/api/auth/logout/', {
            'refresh': str(refresh),
        }, format='json')

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN
            ]
        )

    def test_logout_blacklists_refresh_token(self):
        refresh = self.authenticate_user()

        response = self.client.post('/api/auth/logout/', {
            'refresh': self.refresh_token,
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        refresh_response = self.client.post(
            '/api/auth/refresh/',
            {'refresh': self.refresh_token},
            format='json'
        )

        self.assertIn(
            refresh_response.status_code,
            [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_401_UNAUTHORIZED
            ]
        )

    def test_logout_rejects_another_users_refresh_token(self):
        another_user = User.objects.create_user(
            username='anotheruser',
            password='Another!Password2026'
        )

        self.authenticate_user()

        other_refresh = RefreshToken.for_user(another_user)

        response = self.client.post('/api/auth/logout/', {
            'refresh': str(other_refresh),
        }, format='json')

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_profile_requires_authentication(self):
        response = self.client.get('/api/auth/me/')

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN
            ]
        )

    def test_authenticated_user_can_view_profile(self):
        self.authenticate_user()

        response = self.client.get('/api/auth/me/')

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['username'],
            'testuser'
        )

    def test_profile_can_be_updated(self):
        self.authenticate_user()

        response = self.client.patch(
            '/api/auth/me/',
            {
                'username': 'updateduser',
                'email': 'updated@example.com',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.user.refresh_from_db()

        self.assertEqual(self.user.username, 'updateduser')
        self.assertEqual(self.user.email, 'updated@example.com')

    def test_change_password_success(self):
        self.authenticate_user()

        response = self.client.post(
            '/api/auth/change-password/',
            {
                'current_password': 'Current!Password2026',
                'new_password': 'Different!Password2027',
                'confirm_password': 'Different!Password2027',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password('Different!Password2027')
        )

        refresh_response = self.client.post(
            '/api/auth/refresh/',
            {'refresh': self.refresh_token},
            format='json'
        )

        self.assertIn(
            refresh_response.status_code,
            [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_401_UNAUTHORIZED
            ]
        )

    def test_change_password_rejects_weak_password(self):
        self.authenticate_user()

        response = self.client.post(
            '/api/auth/change-password/',
            {
                'current_password': 'Current!Password2026',
                'new_password': '12345678',
                'confirm_password': '12345678',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_change_password_rejects_wrong_current_password(self):
        self.authenticate_user()

        response = self.client.post(
            '/api/auth/change-password/',
            {
                'current_password': 'Wrong!Password2026',
                'new_password': 'Different!Password2027',
                'confirm_password': 'Different!Password2027',
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )