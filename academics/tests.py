"""
Automated tests for SmartLearn AI Phase 3:
AcademicRecord validation, strict role/ownership authorization,
ML inference service safety, missing model handling, and dashboard integration.
"""

import tempfile
from pathlib import Path
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from .models import AcademicRecord
from .services.ml_service import (
    clear_model_cache,
    get_performance_category,
    predict_at_risk,
    predict_final_grade,
    predict_for_record,
)


class AcademicsAndMLTests(TestCase):
    """Covers all 12 required Phase 3 test scenarios."""

    def setUp(self):
        clear_model_cache()
        self.pw = "SafePassword!2026"
        self.student_a = CustomUser.objects.create_user(
            username="student_a",
            email="student_a@smartlearn.edu",
            password=self.pw,
            first_name="Ali",
            last_name="Raza",
            role=CustomUser.Role.STUDENT,
        )
        self.student_b = CustomUser.objects.create_user(
            username="student_b",
            email="student_b@smartlearn.edu",
            password=self.pw,
            first_name="Zara",
            last_name="Malik",
            role=CustomUser.Role.STUDENT,
        )
        self.approved_teacher = CustomUser.objects.create_user(
            username="teacher_ok",
            email="teacher_ok@smartlearn.edu",
            password=self.pw,
            first_name="Nadia",
            last_name="Hussain",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
        )
        self.other_teacher = CustomUser.objects.create_user(
            username="teacher_other",
            email="teacher_other@smartlearn.edu",
            password=self.pw,
            first_name="Omar",
            last_name="Farooq",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
        )
        self.pending_teacher = CustomUser.objects.create_user(
            username="teacher_pending",
            email="teacher_pending@smartlearn.edu",
            password=self.pw,
            first_name="Hassan",
            last_name="Iqbal",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.PENDING,
        )

    def _create_record(self, student=None, teacher=None, g1=14, g2=15, absences=2, failures=0, studytime=2):
        return AcademicRecord.objects.create(
            student=student or self.student_a,
            teacher=teacher or self.approved_teacher,
            study_time_category=studytime,
            study_hours_per_week=6.0,
            attendance_percentage=92.5,
            assignment_score=85.0,
            absences=absences,
            past_failures=failures,
            first_period_grade=g1,
            second_period_grade=g2,
        )

    # 1. AcademicRecord creation
    def test_academic_record_creation_by_approved_teacher(self):
        self.client.force_login(self.approved_teacher)
        response = self.client.post(
            reverse("academics:record_create"),
            {
                "student": self.student_a.pk,
                "study_time_category": 3,
                "study_hours_per_week": "7.5",
                "attendance_percentage": "94.0",
                "assignment_score": "88.5",
                "absences": 1,
                "past_failures": 0,
                "first_period_grade": "15.0",
                "second_period_grade": "16.0",
                "notes": "Consistent progress.",
            },
        )
        self.assertEqual(AcademicRecord.objects.count(), 1)
        record = AcademicRecord.objects.first()
        self.assertEqual(record.teacher, self.approved_teacher)
        self.assertEqual(record.student, self.student_a)
        self.assertRedirects(
            response, reverse("academics:record_detail", kwargs={"pk": record.pk})
        )

    # 2. Invalid grade rejection
    def test_invalid_grade_rejected(self):
        record = AcademicRecord(
            student=self.student_a,
            teacher=self.approved_teacher,
            study_time_category=2,
            attendance_percentage=90,
            assignment_score=80,
            absences=0,
            past_failures=0,
            first_period_grade=25,  # invalid > 20
            second_period_grade=-2,  # invalid < 0
        )
        with self.assertRaises(ValidationError) as ctx:
            record.full_clean()
        self.assertIn("first_period_grade", ctx.exception.message_dict)
        self.assertIn("second_period_grade", ctx.exception.message_dict)

    # 3. Invalid attendance rejection
    def test_invalid_attendance_rejected(self):
        record = AcademicRecord(
            student=self.student_a,
            teacher=self.approved_teacher,
            study_time_category=2,
            attendance_percentage=120,  # invalid > 100
            assignment_score=80,
            absences=0,
            past_failures=0,
            first_period_grade=12,
            second_period_grade=12,
        )
        with self.assertRaises(ValidationError) as ctx:
            record.full_clean()
        self.assertIn("attendance_percentage", ctx.exception.message_dict)

    # 4. Student can view own records
    def test_student_can_view_own_records(self):
        rec = self._create_record(student=self.student_a)
        self.client.force_login(self.student_a)
        list_resp = self.client.get(reverse("academics:student_records"))
        detail_resp = self.client.get(reverse("academics:record_detail", kwargs={"pk": rec.pk}))
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "92.50%")

    # 5. Student cannot view another student's records
    def test_student_cannot_view_other_students_record(self):
        rec_a = self._create_record(student=self.student_a)
        self.client.force_login(self.student_b)
        response = self.client.get(reverse("academics:record_detail", kwargs={"pk": rec_a.pk}))
        self.assertEqual(response.status_code, 403)

    # 6. Teacher access restrictions (cannot view/edit another teacher's record)
    def test_teacher_cannot_view_or_edit_other_teachers_record(self):
        rec = self._create_record(student=self.student_a, teacher=self.approved_teacher)
        self.client.force_login(self.other_teacher)
        detail_resp = self.client.get(reverse("academics:record_detail", kwargs={"pk": rec.pk}))
        edit_resp = self.client.get(reverse("academics:record_edit", kwargs={"pk": rec.pk}))
        self.assertEqual(detail_resp.status_code, 403)
        self.assertEqual(edit_resp.status_code, 403)

    # 7. Unauthorized teacher (pending) & student record creation rejection
    def test_unauthorized_record_creation_rejected(self):
        # Pending teacher redirected to approval pending
        self.client.force_login(self.pending_teacher)
        resp_pending = self.client.get(reverse("academics:record_create"))
        self.assertRedirects(resp_pending, reverse("accounts:approval_pending"))

        # Student forbidden (403)
        self.client.force_login(self.student_a)
        resp_student = self.client.get(reverse("academics:record_create"))
        self.assertEqual(resp_student.status_code, 403)

    # 8. ML prediction service (uses real trained models in ml_models/)
    def test_ml_prediction_service_with_real_models(self):
        features = {
            "studytime": 3,
            "failures": 0,
            "absences": 2,
            "G1": 15,
            "G2": 16,
        }
        grade_res = predict_final_grade(features)
        risk_res = predict_at_risk(features)

        self.assertTrue(grade_res["available"])
        self.assertTrue(0.0 <= grade_res["predicted_grade"] <= 20.0)
        self.assertIn(
            grade_res["category"]["label"],
            {"Low", "Developing", "Good", "Excellent"},
        )
        self.assertTrue(grade_res["is_estimate"])

        self.assertTrue(risk_res["available"])
        self.assertIn(risk_res["label"], {"At Risk", "Not At Risk"})
        self.assertTrue(risk_res["is_estimate"])

        # Category boundary checks
        self.assertEqual(get_performance_category(7)["label"], "Low")
        self.assertEqual(get_performance_category(11)["label"], "Developing")
        self.assertEqual(get_performance_category(15)["label"], "Good")
        self.assertEqual(get_performance_category(18)["label"], "Excellent")

    # 9. Missing model file handling
    def test_missing_model_files_handled_gracefully(self):
        with tempfile.TemporaryDirectory() as empty_dir:
            clear_model_cache()
            res = predict_final_grade(
                {"studytime": 2, "failures": 0, "absences": 4, "G1": 12, "G2": 12},
                models_dir=Path(empty_dir),
            )
            self.assertFalse(res["available"])
            self.assertEqual(res["reason"], "model_unavailable")
            self.assertNotIn(str(empty_dir), res["message"])

    # 10. Insufficient input data handling
    def test_insufficient_input_data_handled_gracefully(self):
        rec = self._create_record(student=self.student_a, g1=None, g2=None)
        result = predict_for_record(rec)
        self.assertFalse(result["available"])
        self.assertEqual(result["reason"], "insufficient_data")
        self.assertEqual(result["message"], "Insufficient academic data for prediction.")

    # 11. Student dashboard integration (shows real record + ML estimate + Chart.js data)
    def test_student_dashboard_integration(self):
        self._create_record(student=self.student_a, g1=14, g2=15)
        self.client.force_login(self.student_a)
        resp = self.client.get(reverse("accounts:student_dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "92.50%")
        self.assertContains(resp, "85.00%")
        self.assertContains(resp, "ML Estimate")
        self.assertContains(resp, "Coming Soon")
        self.assertContains(resp, "student-progress-data")
        self.assertTrue(resp.context["performance_chart_data"]["hasRecords"])
        self.assertEqual(resp.context["performance_chart_data"]["g1Series"], [14.0])
        self.assertEqual(resp.context["performance_chart_data"]["attendanceSeries"], [92.5])

    # 12. Teacher dashboard integration (counts assigned students, records & at-risk)
    def test_teacher_dashboard_integration(self):
        # One strong student, one struggling student likely flagged at risk
        self._create_record(student=self.student_a, teacher=self.approved_teacher, g1=16, g2=17, failures=0, absences=0)
        self._create_record(student=self.student_b, teacher=self.approved_teacher, g1=4, g2=4, failures=3, absences=18, studytime=1)
        self.client.force_login(self.approved_teacher)
        resp = self.client.get(reverse("accounts:teacher_dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["assigned_students_count"], 2)
        self.assertEqual(resp.context["records_count"], 2)
        self.assertGreaterEqual(resp.context["at_risk_count"], 1)
        self.assertContains(resp, "Coming Soon")

    # 13. Approved managing teacher can delete own record via POST; others blocked
    def test_teacher_record_delete_rbac_and_post_required(self):
        rec = self._create_record(student=self.student_a, teacher=self.approved_teacher)
        delete_url = reverse("academics:record_delete", kwargs={"pk": rec.pk})

        # GET rejected with 405 Method Not Allowed
        self.client.force_login(self.approved_teacher)
        get_resp = self.client.get(delete_url)
        self.assertEqual(get_resp.status_code, 405)
        self.assertTrue(AcademicRecord.objects.filter(pk=rec.pk).exists())

        # Student forbidden (403)
        self.client.force_login(self.student_a)
        student_resp = self.client.post(delete_url)
        self.assertEqual(student_resp.status_code, 403)
        self.assertTrue(AcademicRecord.objects.filter(pk=rec.pk).exists())

        # Unapproved teacher redirected
        self.client.force_login(self.pending_teacher)
        pending_resp = self.client.post(delete_url)
        self.assertRedirects(pending_resp, reverse("accounts:approval_pending"))
        self.assertTrue(AcademicRecord.objects.filter(pk=rec.pk).exists())

        # Different approved teacher forbidden (403)
        self.client.force_login(self.other_teacher)
        other_resp = self.client.post(delete_url)
        self.assertEqual(other_resp.status_code, 403)
        self.assertTrue(AcademicRecord.objects.filter(pk=rec.pk).exists())

        # Owning approved teacher succeeds
        self.client.force_login(self.approved_teacher)
        ok_resp = self.client.post(delete_url)
        self.assertRedirects(ok_resp, reverse("academics:teacher_records"))
        self.assertFalse(AcademicRecord.objects.filter(pk=rec.pk).exists())

    # 14. Admin/superuser accounts are never listed or counted as students
    def test_admin_excluded_from_student_dropdown_and_counts(self):
        admin_user = CustomUser.objects.create_superuser(
            username="admin_hidden",
            email="admin_hidden@smartlearn.edu",
            password=self.pw,
        )
        self.assertFalse(admin_user.is_student)

        from .forms import AcademicRecordForm

        form = AcademicRecordForm()
        student_pks = set(form.fields["student"].queryset.values_list("pk", flat=True))
        self.assertIn(self.student_a.pk, student_pks)
        self.assertNotIn(admin_user.pk, student_pks)

        self.client.force_login(self.approved_teacher)
        dash_resp = self.client.get(reverse("accounts:teacher_dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertEqual(dash_resp.context["total_students"], 2)
