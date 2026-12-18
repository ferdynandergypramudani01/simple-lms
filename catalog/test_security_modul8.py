from django.test import TestCase
from django.utils import timezone

from catalog.models import (
    Assignment,
    Course,
    Enrollment,
    Lesson,
    Submission,
)
from users.models import User
from users.security import create_access_token


class Modul8SecurityTest(TestCase):
    def setUp(self):
        def user(name, role):
            return User.objects.create_user(
                username=name,
                password="TestPass123!",
                role=role,
            )

        self.a = user("dosen_a", "LECTURER")
        self.b = user("dosen_b", "LECTURER")
        self.s1 = user("student_a", "STUDENT")
        self.s2 = user("student_b", "STUDENT")
        self.course = Course.objects.create(
            code="M8",
            title="Modul 8",
            lecturer=self.a,
        )
        Enrollment.objects.create(student=self.s1, course=self.course)
        self.lesson = Lesson.objects.create(
            course=self.course,
            title="Lesson",
            content="Materi",
            order=1,
        )
        self.task = Assignment.objects.create(
            course=self.course,
            title="Tugas",
            deadline=timezone.now(),
        )
        self.sub = Submission.objects.create(
            assignment=self.task,
            student=self.s1,
            content="Jawaban",
        )

    def auth(self, user):
        return {"HTTP_AUTHORIZATION": "Bearer " + create_access_token(user)}

    def test_enroll_other(self):
        r = self.client.post(
            "/api/enrollments",
            data={
                "student_id": self.s2.pk,
                "course_id": self.course.pk,
            },
            content_type="application/json",
            **self.auth(self.s1),
        )
        self.assertEqual(r.status_code, 403)

    def test_lesson_nonmember(self):
        r = self.client.get(
            f"/api/lessons/{self.lesson.pk}",
            **self.auth(self.s2),
        )
        self.assertEqual(r.status_code, 403)

    def test_assignment_other_lecturer(self):
        r = self.client.patch(
            f"/api/assignments/{self.task.pk}",
            data={"title": "Baru"},
            content_type="application/json",
            **self.auth(self.b),
        )
        self.assertEqual(r.status_code, 403)

    def test_student_cannot_grade(self):
        r = self.client.patch(
            f"/api/submissions/{self.sub.pk}",
            data={"grade": 90},
            content_type="application/json",
            **self.auth(self.s1),
        )
        self.assertEqual(r.status_code, 403)
        self.sub.refresh_from_db()
        self.assertIsNone(self.sub.grade)