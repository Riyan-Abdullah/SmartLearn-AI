"""
Automated tests for SmartLearn AI Phase 4: Handwritten Word Recognition.

Covers all 18 required test scenarios without retraining the full IAM model
during Django unit tests. Uses temporary controlled tiny CRNN checkpoints and
mocks where appropriate.
"""

import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from academics.models import AcademicRecord
from accounts.models import CustomUser
from deep_learning.decoder import Vocabulary, ctc_greedy_decode_batch
from deep_learning.model import CRNN, CRNNConfig
from deep_learning.preprocessing import (
    DEFAULT_PREPROCESSING_CONFIG,
    compute_ctc_input_length,
    preprocess_image,
)
from .models import HandwritingSubmission
from .services.recognition_service import (
    UNAVAILABLE_MESSAGE,
    clear_recognition_cache,
    get_model_status,
    load_recognition_model,
    process_submission,
    recognize_word,
)


def _make_word_image(name="word.png", size=(140, 48), fmt="PNG"):
    """Create a valid grayscale/RGB handwritten-style test image in memory."""
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(255, 255, 255))
    img.save(buf, format=fmt)
    buf.seek(0)
    content_type = f"image/{'jpeg' if fmt.upper() == 'JPEG' else fmt.lower()}"
    return SimpleUploadedFile(name, buf.read(), content_type=content_type)


def _save_tiny_test_artifacts(target_dir: Path):
    """Create a valid, tiny CRNN checkpoint + configs inside a temp directory."""
    target_dir = Path(target_dir)
    vocab = Vocabulary(["a", "b", "c", "h", "i"])
    vocab.save(target_dir / "vocabulary.json")

    prep_cfg = DEFAULT_PREPROCESSING_CONFIG
    (target_dir / "preprocessing_config.json").write_text(
        json.dumps(prep_cfg.to_dict()), encoding="utf-8"
    )
    model_cfg = CRNNConfig(
        in_channels=1,
        img_height=prep_cfg.target_height,
        num_classes=vocab.num_classes,
        cnn_out_channels=64,
        lstm_hidden_size=32,
        lstm_num_layers=1,
        dropout=0.0,
    )
    (target_dir / "model_config.json").write_text(
        json.dumps(model_cfg.to_dict()), encoding="utf-8"
    )
    model = CRNN(model_cfg)
    torch.save(model.state_dict(), target_dir / "handwriting_crnn_best.pth")
    (target_dir / "training_metadata.json").write_text(
        json.dumps({"training": {"best_epoch": 1}}), encoding="utf-8"
    )
    return vocab, model_cfg


class HandwritingTests(TestCase):
    """Covers all 18 Phase 4 verification requirements."""

    def setUp(self):
        clear_recognition_cache()
        self.pw = "SafePassword!2026"
        self.student_a = CustomUser.objects.create_user(
            username="hw_student_a",
            email="hw_a@smartlearn.edu",
            password=self.pw,
            first_name="Areeba",
            last_name="Tariq",
            role=CustomUser.Role.STUDENT,
        )
        self.student_b = CustomUser.objects.create_user(
            username="hw_student_b",
            email="hw_b@smartlearn.edu",
            password=self.pw,
            first_name="Usman",
            last_name="Ali",
            role=CustomUser.Role.STUDENT,
        )
        self.teacher_ok = CustomUser.objects.create_user(
            username="hw_teacher_ok",
            email="hw_t@smartlearn.edu",
            password=self.pw,
            first_name="Sadia",
            last_name="Noor",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
        )
        self.teacher_other = CustomUser.objects.create_user(
            username="hw_teacher_other",
            email="hw_t2@smartlearn.edu",
            password=self.pw,
            first_name="Kamran",
            last_name="Zaidi",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
        )
        self.teacher_pending = CustomUser.objects.create_user(
            username="hw_teacher_pending",
            email="hw_tp@smartlearn.edu",
            password=self.pw,
            first_name="Pending",
            last_name="Teacher",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.PENDING,
        )
        # Authorize teacher_ok for student_a ONLY via AcademicRecord
        AcademicRecord.objects.create(
            student=self.student_a,
            teacher=self.teacher_ok,
            study_time_category=2,
            attendance_percentage=90,
            assignment_score=80,
            absences=1,
            past_failures=0,
        )

    def tearDown(self):
        # Clean up uploaded test files so media/ stays tidy
        for sub in HandwritingSubmission.objects.all():
            if sub.image:
                sub.image.delete(save=False)

    # 1. HandwritingSubmission creation
    def test_submission_creation(self):
        sub = HandwritingSubmission.objects.create(
            student=self.student_a,
            image=_make_word_image(),
            processing_status=HandwritingSubmission.Status.PENDING,
        )
        self.assertEqual(sub.student, self.student_a)
        self.assertEqual(sub.processing_status, HandwritingSubmission.Status.PENDING)
        self.assertEqual(sub.recognized_text, "")

    # 2. Valid image upload
    @patch("handwriting.views.process_submission")
    def test_valid_image_upload(self, mock_process):
        self.client.force_login(self.student_a)
        response = self.client.post(
            reverse("handwriting:upload"),
            {"image": _make_word_image(name="sample.png", fmt="PNG")},
        )
        self.assertEqual(HandwritingSubmission.objects.count(), 1)
        sub = HandwritingSubmission.objects.first()
        self.assertRedirects(response, reverse("handwriting:detail", kwargs={"pk": sub.pk}))
        mock_process.assert_called_once()

    # 3. Invalid image rejection
    def test_invalid_image_rejected(self):
        self.client.force_login(self.student_a)
        bad_file = SimpleUploadedFile("not_image.png", b"corrupt-data", content_type="image/png")
        resp = self.client.post(reverse("handwriting:upload"), {"image": bad_file})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("image", resp.context["form"].errors)
        self.assertEqual(HandwritingSubmission.objects.count(), 0)

    # 4. Oversized image rejection (> 5 MB)
    def test_oversized_image_rejected(self):
        self.client.force_login(self.student_a)
        huge = SimpleUploadedFile("big.png", b"x" * (5 * 1024 * 1024 + 10), content_type="image/png")
        resp = self.client.post(reverse("handwriting:upload"), {"image": huge})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("image", resp.context["form"].errors)

    # 5. Student submission ownership
    def test_student_can_view_own_submission(self):
        sub = HandwritingSubmission.objects.create(student=self.student_a, image=_make_word_image())
        self.client.force_login(self.student_a)
        list_resp = self.client.get(reverse("handwriting:list"))
        detail_resp = self.client.get(reverse("handwriting:detail", kwargs={"pk": sub.pk}))
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(detail_resp.status_code, 200)

    # 6. Student cannot access another student's submission
    def test_student_cannot_view_other_students_submission(self):
        sub = HandwritingSubmission.objects.create(student=self.student_a, image=_make_word_image())
        self.client.force_login(self.student_b)
        resp = self.client.get(reverse("handwriting:detail", kwargs={"pk": sub.pk}))
        self.assertEqual(resp.status_code, 403)

    # 7. Unauthorized teacher access rejection (pending & unrelated teacher)
    def test_unauthorized_teacher_rejected(self):
        sub = HandwritingSubmission.objects.create(student=self.student_a, image=_make_word_image())
        # Pending teacher redirected to approval pending
        self.client.force_login(self.teacher_pending)
        resp_p = self.client.get(reverse("handwriting:teacher_list"))
        self.assertRedirects(resp_p, reverse("accounts:approval_pending"))

        # Unrelated approved teacher gets 403
        self.client.force_login(self.teacher_other)
        resp_o = self.client.get(reverse("handwriting:detail", kwargs={"pk": sub.pk}))
        self.assertEqual(resp_o.status_code, 403)

    # 8. Approved authorized teacher access
    def test_approved_authorized_teacher_access(self):
        sub = HandwritingSubmission.objects.create(student=self.student_a, image=_make_word_image())
        self.client.force_login(self.teacher_ok)
        list_resp = self.client.get(reverse("handwriting:teacher_list"))
        detail_resp = self.client.get(reverse("handwriting:detail", kwargs={"pk": sub.pk}))
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(list_resp, "Areeba Tariq")

    # 9. Model loading (controlled tiny checkpoint)
    def test_model_loading_from_temp_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            _save_tiny_test_artifacts(Path(tmp))
            clear_recognition_cache()
            bundle = load_recognition_model(models_dir=Path(tmp))
            self.assertIsNotNone(bundle)
            self.assertEqual(bundle["model_version"], "CRNN-epoch1")
            self.assertFalse(bundle["model"].training)  # eval mode enforced

    # 10. Missing model checkpoint handling
    def test_missing_model_checkpoint_handled_gracefully(self):
        with tempfile.TemporaryDirectory() as empty:
            clear_recognition_cache()
            status = get_model_status(models_dir=Path(empty))
            self.assertFalse(status["available"])
            self.assertEqual(status["message"], UNAVAILABLE_MESSAGE)
            res = recognize_word(_make_word_image(), models_dir=Path(empty))
            self.assertFalse(res["success"])
            self.assertEqual(res["recognized_text"], "")
            self.assertNotIn(str(empty), res["error_message"])

    # 11. Image preprocessing
    def test_image_preprocessing_preserves_aspect_and_divisibility(self):
        img = Image.new("RGB", (180, 90), color=(255, 255, 255))
        arr, valid_w = preprocess_image(img, DEFAULT_PREPROCESSING_CONFIG)
        self.assertEqual(arr.shape[0], 1)
        self.assertEqual(arr.shape[1], 64)
        self.assertEqual(arr.shape[2] % 4, 0)
        self.assertEqual(valid_w, 128)  # 180 * (64/90) = 128
        self.assertEqual(compute_ctc_input_length(valid_w), 32)
        self.assertTrue(np.isfinite(arr).all())

    # 12. Vocabulary encoding & decoding
    def test_vocabulary_encode_decode_and_unknown(self):
        vocab = Vocabulary(["a", "b", "c"])
        ids, unknown = vocab.encode("abz!")
        self.assertEqual(vocab.decode_indices(ids), "ab")
        self.assertEqual(unknown, ["z", "!"])

    # 13. CTC greedy decoding (collapses repeats & strips blank=0)
    def test_ctc_greedy_decoding(self):
        vocab = Vocabulary(["h", "i", "l"])
        # Sequence with blanks and repeats -> "hi"
        seq = [0, vocab.char_to_idx["h"], vocab.char_to_idx["h"], 0, vocab.char_to_idx["i"], 0]
        self.assertEqual(vocab.ctc_greedy_decode(seq), "hi")

        # Batch decoding respects input_lengths (trailing padded tokens ignored)
        log_probs = torch.full((6, 1, vocab.num_classes), -10.0)
        log_probs[0, 0, vocab.char_to_idx["h"]] = 0.0
        log_probs[1, 0, vocab.char_to_idx["i"]] = 0.0
        log_probs[4, 0, vocab.char_to_idx["l"]] = 0.0  # past valid length=2
        decoded = ctc_greedy_decode_batch(log_probs, vocab, input_lengths=[2])
        self.assertEqual(decoded, ["hi"])

    # 14. Controlled tiny CRNN end-to-end inference
    def test_recognition_service_with_controlled_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            _save_tiny_test_artifacts(Path(tmp))
            clear_recognition_cache()
            img_buf = io.BytesIO()
            Image.new("RGB", (120, 60), color=(255, 255, 255)).save(img_buf, format="PNG")
            img_buf.seek(0)
            res = recognize_word(img_buf, models_dir=Path(tmp))
            self.assertTrue(res["success"])
            self.assertIsInstance(res["recognized_text"], str)
            self.assertEqual(res["model_version"], "CRNN-epoch1")

    # 15. Failed inference handling
    @patch("deep_learning.inference.predict_word_image", side_effect=RuntimeError("boom"))
    def test_failed_inference_handled_safely(self, _mock_pred):
        with tempfile.TemporaryDirectory() as tmp:
            _save_tiny_test_artifacts(Path(tmp))
            clear_recognition_cache()
            res = recognize_word(_make_word_image(), models_dir=Path(tmp))
            self.assertFalse(res["success"])
            self.assertEqual(res["recognized_text"], "")
            self.assertEqual(res["error_message"], UNAVAILABLE_MESSAGE)
            self.assertNotIn("boom", res["error_message"])

    # 16. Submission status transitions (COMPLETED and FAILED)
    def test_submission_status_transitions(self):
        sub = HandwritingSubmission.objects.create(student=self.student_a, image=_make_word_image())
        with tempfile.TemporaryDirectory() as empty:
            clear_recognition_cache()
            process_submission(sub, models_dir=Path(empty))
            sub.refresh_from_db()
            self.assertEqual(sub.processing_status, HandwritingSubmission.Status.FAILED)
            self.assertEqual(sub.error_message, UNAVAILABLE_MESSAGE)
            self.assertIsNotNone(sub.processed_at)

        with tempfile.TemporaryDirectory() as tmp:
            _save_tiny_test_artifacts(Path(tmp))
            clear_recognition_cache()
            process_submission(sub, models_dir=Path(tmp))
            sub.refresh_from_db()
            self.assertEqual(sub.processing_status, HandwritingSubmission.Status.COMPLETED)
            self.assertEqual(sub.model_version, "CRNN-epoch1")

    # 17. Student upload page renders cleanly
    def test_student_upload_page_renders(self):
        self.client.force_login(self.student_a)
        resp = self.client.get(reverse("handwriting:upload"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Upload a Handwritten Word Image")
        self.assertContains(resp, "does not determine academic correctness")

    # 18. Teacher submissions page renders cleanly
    def test_teacher_submissions_page_renders(self):
        self.client.force_login(self.teacher_ok)
        resp = self.client.get(reverse("handwriting:teacher_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Authorized Student Submissions")
