"""
Comprehensive automated tests for SmartLearn AI Phase 2:
Authentication, Role-Based Access Control, Dashboards, Approval Workflow, and Profile Editing.
"""

import io
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .models import CustomUser


def _make_test_image(name="avatar.png", fmt="PNG", size=(64, 64)):
    """Create a valid in-memory image upload for profile testing."""
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(30, 58, 95))
    img.save(buf, format=fmt)
    buf.seek(0)
    content_type = f"image/{'jpeg' if fmt.upper() == 'JPEG' else fmt.lower()}"
    return SimpleUploadedFile(name, buf.read(), content_type=content_type)


class AuthenticationAndRBACTests(TestCase):
    """Covers all Phase 2 authentication, authorization, and profile scenarios."""

    def setUp(self):
        self.register_url = reverse("accounts:register")
        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.student_dashboard_url = reverse("accounts:student_dashboard")
        self.teacher_dashboard_url = reverse("accounts:teacher_dashboard")
        self.approval_pending_url = reverse("accounts:approval_pending")
        self.profile_url = reverse("accounts:profile")
        self.strong_password = "SafePassword!2026"

    def _create_student(self, username="student1", email="student1@smartlearn.edu"):
        return CustomUser.objects.create_user(
            username=username,
            email=email,
            password=self.strong_password,
            first_name="Amina",
            last_name="Khan",
            role=CustomUser.Role.STUDENT,
        )

    def _create_teacher(
        self,
        username="teacher1",
        email="teacher1@smartlearn.edu",
        approved=False,
    ):
        status = (
            CustomUser.ApprovalStatus.APPROVED
            if approved
            else CustomUser.ApprovalStatus.PENDING
        )
        return CustomUser.objects.create_user(
            username=username,
            email=email,
            password=self.strong_password,
            first_name="Bilal",
            last_name="Ahmed",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=status,
        )

    # 1. Student registration
    def test_student_registration(self):
        response = self.client.post(
            self.register_url,
            {
                "first_name": "Sara",
                "last_name": "Ali",
                "username": "sara_ali",
                "email": "Sara.Ali@SmartLearn.edu",
                "role": CustomUser.Role.STUDENT,
                "password1": self.strong_password,
                "password2": self.strong_password,
            },
        )
        self.assertRedirects(response, self.student_dashboard_url)
        user = CustomUser.objects.get(username="sara_ali")
        self.assertEqual(user.email, "sara.ali@smartlearn.edu")
        self.assertEqual(user.role, CustomUser.Role.STUDENT)
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(
            user.teacher_approval_status, CustomUser.ApprovalStatus.NOT_APPLICABLE
        )
        # Ensure password is hashed, never stored in plaintext
        self.assertNotEqual(user.password, self.strong_password)
        self.assertTrue(user.check_password(self.strong_password))

    # 2. Teacher registration
    def test_teacher_registration_pending_approval(self):
        response = self.client.post(
            self.register_url,
            {
                "first_name": "Dr. Tariq",
                "last_name": "Mahmood",
                "username": "dr_tariq",
                "email": "tariq@smartlearn.edu",
                "role": CustomUser.Role.TEACHER,
                "teacher_approval_status": CustomUser.ApprovalStatus.APPROVED,  # Tamper attempt
                "is_staff": "true",  # Tamper attempt
                "password1": self.strong_password,
                "password2": self.strong_password,
            },
        )
        self.assertRedirects(response, self.approval_pending_url)
        user = CustomUser.objects.get(username="dr_tariq")
        self.assertEqual(user.role, CustomUser.Role.TEACHER)
        self.assertEqual(
            user.teacher_approval_status, CustomUser.ApprovalStatus.PENDING
        )
        self.assertFalse(user.is_approved_teacher)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    # 3. Duplicate email and username rejection
    def test_duplicate_email_and_username_rejected(self):
        self._create_student(username="dupuser", email="dup@smartlearn.edu")
        response = self.client.post(
            self.register_url,
            {
                "first_name": "Test",
                "last_name": "User",
                "username": "DUPUSER",
                "email": "DUP@smartlearn.edu",
                "role": CustomUser.Role.STUDENT,
                "password1": self.strong_password,
                "password2": self.strong_password,
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("username", form.errors)
        self.assertIn("email", form.errors)
        self.assertEqual(CustomUser.objects.count(), 1)

    # 4. Password mismatch rejection
    def test_password_mismatch_rejected(self):
        response = self.client.post(
            self.register_url,
            {
                "first_name": "Mismatch",
                "last_name": "Case",
                "username": "mismatch_user",
                "email": "mismatch@smartlearn.edu",
                "role": CustomUser.Role.STUDENT,
                "password1": self.strong_password,
                "password2": "DifferentPassword!999",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("password2", response.context["form"].errors)
        self.assertFalse(CustomUser.objects.filter(username="mismatch_user").exists())

    # 5. Student login (with email AND remember me)
    def test_student_login_with_email_and_remember_me(self):
        self._create_student()
        response = self.client.post(
            self.login_url,
            {
                "identifier": "STUDENT1@SMARTLEARN.EDU",
                "password": self.strong_password,
                "remember_me": "on",
            },
        )
        self.assertRedirects(response, self.student_dashboard_url)
        self.assertGreater(self.client.session.get_expiry_age(), 60 * 60 * 24)

    # 6. Teacher login (approved)
    def test_approved_teacher_login(self):
        self._create_teacher(approved=True)
        response = self.client.post(
            self.login_url,
            {
                "identifier": "teacher1",
                "password": self.strong_password,
            },
        )
        self.assertRedirects(response, self.teacher_dashboard_url)

    # 7. Invalid login
    def test_invalid_login_rejected(self):
        self._create_student()
        response = self.client.post(
            self.login_url,
            {
                "identifier": "student1",
                "password": "WrongPassword!123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    # 8. Student dashboard access
    def test_student_dashboard_access_and_honest_metrics(self):
        student = self._create_student()
        self.client.force_login(student)
        response = self.client.get(self.student_dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Amina Khan")
        self.assertContains(response, "Not available yet")
        self.assertContains(response, "Coming Soon")

    # 9. Teacher dashboard access (shows live DB count of students)
    def test_approved_teacher_dashboard_access_and_student_count(self):
        self._create_student(username="s1", email="s1@smartlearn.edu")
        self._create_student(username="s2", email="s2@smartlearn.edu")
        teacher = self._create_teacher(approved=True)
        self.client.force_login(teacher)
        response = self.client.get(self.teacher_dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_students"], 2)
        self.assertContains(response, "Bilal Ahmed")
        self.assertContains(response, "Coming Soon")

    # 10. Student attempting teacher dashboard access
    def test_student_cannot_access_teacher_dashboard(self):
        student = self._create_student()
        self.client.force_login(student)
        response = self.client.get(self.teacher_dashboard_url)
        self.assertEqual(response.status_code, 403)

    # 11. Teacher attempting student dashboard access
    def test_teacher_cannot_access_student_dashboard(self):
        teacher = self._create_teacher(approved=True)
        self.client.force_login(teacher)
        response = self.client.get(self.student_dashboard_url)
        self.assertEqual(response.status_code, 403)

    # 12. Unapproved teacher access restriction
    def test_unapproved_teacher_redirected_to_approval_pending(self):
        teacher = self._create_teacher(approved=False)
        self.client.force_login(teacher)
        response = self.client.get(self.teacher_dashboard_url)
        self.assertRedirects(response, self.approval_pending_url)
        pending_page = self.client.get(self.approval_pending_url)
        self.assertEqual(pending_page.status_code, 200)
        self.assertContains(pending_page, "awaiting review")

    # 13. Profile update (safe fields allowed; email/role tampering ignored; valid image accepted)
    def test_profile_update_and_tamper_protection(self):
        student = self._create_student()
        self.client.force_login(student)

        image = _make_test_image()
        response = self.client.post(
            self.profile_url,
            {
                "first_name": "AminaUpdated",
                "last_name": "KhanUpdated",
                "username": "amina_new",
                "phone_number": "+92 300 1234567",
                "profile_image": image,
                # Attempted tampering on locked fields:
                "email": "hacked@evil.com",
                "role": CustomUser.Role.TEACHER,
                "teacher_approval_status": CustomUser.ApprovalStatus.APPROVED,
            },
        )
        self.assertRedirects(response, self.profile_url)
        student.refresh_from_db()
        self.assertEqual(student.first_name, "AminaUpdated")
        self.assertEqual(student.last_name, "KhanUpdated")
        self.assertEqual(student.username, "amina_new")
        self.assertEqual(student.phone_number, "+92 300 1234567")
        self.assertTrue(bool(student.profile_image.name))
        # Protected fields remain unchanged
        self.assertEqual(student.email, "student1@smartlearn.edu")
        self.assertEqual(student.role, CustomUser.Role.STUDENT)
        self.assertEqual(
            student.teacher_approval_status, CustomUser.ApprovalStatus.NOT_APPLICABLE
        )
        # Clean up test uploaded image file
        if student.profile_image:
            student.profile_image.delete(save=False)

    # 13b. Spoofed invalid profile image rejected
    def test_invalid_profile_image_rejected(self):
        student = self._create_student()
        self.client.force_login(student)
        fake_image = SimpleUploadedFile(
            "bad.jpg", b"not-a-real-image", content_type="image/jpeg"
        )
        response = self.client.post(
            self.profile_url,
            {
                "first_name": "Amina",
                "last_name": "Khan",
                "username": "student1",
                "profile_image": fake_image,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("profile_image", response.context["form"].errors)

    # 14. Logout (POST required; GET rejected with 405)
    def test_logout_requires_post(self):
        student = self._create_student()
        self.client.force_login(student)

        get_response = self.client.get(self.logout_url)
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(self.logout_url)
        self.assertRedirects(post_response, self.login_url)
        # Verify user is logged out
        self.assertRedirects(
            self.client.get(self.student_dashboard_url),
            self.login_url,
        )

    # 15. Anonymous dashboard access restriction
    def test_anonymous_dashboard_and_profile_access_redirected(self):
        self.assertRedirects(
            self.client.get(self.student_dashboard_url), self.login_url
        )
        self.assertRedirects(
            self.client.get(self.teacher_dashboard_url), self.login_url
        )
        self.assertRedirects(
            self.client.get(self.approval_pending_url), self.login_url
        )
        self.assertRedirects(
            self.client.get(self.profile_url),
            f"{self.login_url}?next={self.profile_url}",
        )

    # 16. Login page includes Forgot Password link and direct password change works
    def test_forgot_password_link_and_reset_flow(self):
        student = self._create_student(username="reset_user", email="reset@smartlearn.edu")
        login_page = self.client.get(self.login_url)
        self.assertEqual(login_page.status_code, 200)
        forgot_url = reverse("accounts:password_reset")
        self.assertContains(login_page, forgot_url)

        reset_page = self.client.get(forgot_url)
        self.assertEqual(reset_page.status_code, 200)

        # Mismatched passwords are rejected
        bad_post = self.client.post(
            forgot_url,
            {
                "identifier": "reset@smartlearn.edu",
                "new_password1": "BrandNewPassword!2026",
                "new_password2": "DifferentPassword!2026",
            },
        )
        self.assertEqual(bad_post.status_code, 200)
        self.assertIn("new_password2", bad_post.context["form"].errors)

        # Unknown account is rejected
        missing_post = self.client.post(
            forgot_url,
            {
                "identifier": "unknown_user@smartlearn.edu",
                "new_password1": "BrandNewPassword!2026",
                "new_password2": "BrandNewPassword!2026",
            },
        )
        self.assertEqual(missing_post.status_code, 200)
        self.assertIn("identifier", missing_post.context["form"].errors)

        # Valid direct password update works and hashes password
        new_password = "BrandNewPassword!2026"
        good_post = self.client.post(
            forgot_url,
            {
                "identifier": "reset_user",
                "new_password1": new_password,
                "new_password2": new_password,
            },
        )
        self.assertRedirects(good_post, self.login_url)
        student.refresh_from_db()
        self.assertTrue(student.check_password(new_password))

        # Verify student can immediately log in with new password
        login_ok = self.client.post(
            self.login_url,
            {"identifier": "reset@smartlearn.edu", "password": new_password},
        )
        self.assertRedirects(login_ok, self.student_dashboard_url)

    # 17. Admin/superuser login routes to Admin Dashboard instead of Student Dashboard
    def test_admin_user_redirects_to_admin_portal_not_student_dashboard(self):
        admin_user = CustomUser.objects.create_superuser(
            username="admin_qa",
            email="admin_qa@smartlearn.edu",
            password=self.strong_password,
        )
        admin_dashboard_url = reverse("accounts:admin_dashboard")

        response = self.client.post(
            self.login_url,
            {"identifier": "admin_qa", "password": self.strong_password},
        )
        self.assertRedirects(response, admin_dashboard_url)

        self.client.force_login(admin_user)
        dash_response = self.client.get(reverse("accounts:dashboard"))
        self.assertRedirects(dash_response, admin_dashboard_url)

        student_dash_response = self.client.get(self.student_dashboard_url)
        self.assertRedirects(student_dash_response, admin_dashboard_url)

        admin_page = self.client.get(admin_dashboard_url)
        self.assertEqual(admin_page.status_code, 200)
        self.assertContains(admin_page, "Admin Control Center")

        # Ordinary students cannot access Admin Dashboard or approve teachers
        pending_teacher = self._create_teacher(approved=False)
        student = self._create_student(username="non_admin_s", email="non_admin_s@smartlearn.edu")
        self.client.force_login(student)
        self.assertEqual(self.client.get(admin_dashboard_url).status_code, 403)
        self.assertEqual(
            self.client.post(
                reverse("accounts:admin_teacher_decision", kwargs={"pk": pending_teacher.pk}),
                {"decision": "APPROVE"},
            ).status_code,
            403,
        )
        pending_teacher.refresh_from_db()
        self.assertFalse(pending_teacher.is_approved_teacher)

        # Admin can approve pending teacher directly from Admin Dashboard
        self.client.force_login(admin_user)
        approve_resp = self.client.post(
            reverse("accounts:admin_teacher_decision", kwargs={"pk": pending_teacher.pk}),
            {"decision": "APPROVE"},
        )
        self.assertRedirects(approve_resp, admin_dashboard_url)
        pending_teacher.refresh_from_db()
        self.assertTrue(pending_teacher.is_approved_teacher)
