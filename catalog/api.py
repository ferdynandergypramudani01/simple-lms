from ninja import NinjaAPI
from ninja import Schema
from django.shortcuts import get_object_or_404
from catalog.models import Course
from catalog.models import Lesson
from django.db import IntegrityError, transaction
from ninja.errors import HttpError
from users.models import User
from typing import Optional

api = NinjaAPI(title="Simple LMS API", version="1.0")

@api.get("/hello")
def hello(request):
    return {"message": "Selamat datang di Simple LMS API"}

class CourseOut(Schema):
    id: int
    code: str
    title: str
    is_active: bool
    lecturer_username: str


def to_course_out(course):
    return {
        "id": course.id,
        "code": course.code,
        "title": course.title,
        "is_active": course.is_active,
        "lecturer_username": course.lecturer.username,
    }


@api.get("/courses", response=list[CourseOut])
def list_courses(request, limit: int = 20):
    limit = max(1, min(limit, 100))
    courses = Course.objects.select_related("lecturer").order_by("code")[:limit]
    return [to_course_out(course) for course in courses]


@api.get("/courses/{course_id}", response=CourseOut)
def detail_course(request, course_id: int):
    course = get_object_or_404(
        Course.objects.select_related("lecturer"),
        pk=course_id,
    )
    return to_course_out(course)


@api.get("/courses/{course_id}/lessons")
def course_lessons(request, course_id: int):
    course = get_object_or_404(
        Course.objects.prefetch_related("lessons"),
        pk=course_id,
    )
    return {
        "course_code": course.code,
        "lessons": [
            {"id": lesson.id, "title": lesson.title, "order": lesson.order}
            for lesson in course.lessons.all()
        ],
    }



class CourseIn(Schema):
    code: str
    title: str
    lecturer_id: int
    description: str = ""


@api.post("/courses", response={201: CourseOut})
def create_course(request, payload: CourseIn):
    if not payload.code.strip() or not payload.title.strip():
        raise HttpError(400, "Kode dan judul wajib diisi")

    lecturer = User.objects.filter(
        id=payload.lecturer_id,
        role="LECTURER",
    ).first()
    if lecturer is None:
        raise HttpError(400, "Lecturer tidak ditemukan")

    try:
        with transaction.atomic():
            course = Course.objects.create(
                code=payload.code.strip(),
                title=payload.title.strip(),
                description=payload.description,
                lecturer=lecturer,
            )
    except IntegrityError:
        raise HttpError(400, "Kode Course sudah digunakan")

    return 201, to_course_out(course)


class CourseUpdate(Schema):
    code: str
    title: str
    lecturer_id: int
    description: str
    is_active: bool


class CoursePatch(Schema):
    code: Optional[str] = None
    title: Optional[str] = None
    lecturer_id: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    
    

@api.put("/courses/{course_id}", response=CourseOut)
def update_course(request, course_id: int, payload: CourseUpdate):
    course = get_object_or_404(Course, pk=course_id)

    if not payload.code.strip() or not payload.title.strip():
        raise HttpError(400, "Kode dan judul wajib diisi")

    lecturer = User.objects.filter(
        id=payload.lecturer_id,
        role="LECTURER",
    ).first()
    if lecturer is None:
        raise HttpError(400, "Lecturer tidak ditemukan")

    course.code = payload.code.strip()
    course.title = payload.title.strip()
    course.description = payload.description
    course.lecturer = lecturer
    course.is_active = payload.is_active

    try:
        with transaction.atomic():
            course.save()
    except IntegrityError:
        raise HttpError(400, "Kode Course sudah digunakan")

    return to_course_out(course)



@api.patch("/courses/{course_id}", response=CourseOut)
def patch_course(request, course_id: int, payload: CoursePatch):
    course = get_object_or_404(Course, pk=course_id)
    data = payload.dict(exclude_unset=True)

    if not data:
        raise HttpError(400, "Tidak ada data yang diperbarui")

    if "code" in data:
        if not data["code"].strip():
            raise HttpError(400, "Kode tidak boleh kosong")
        course.code = data["code"].strip()

    if "title" in data:
        if not data["title"].strip():
            raise HttpError(400, "Judul tidak boleh kosong")
        course.title = data["title"].strip()

    if "description" in data:
        course.description = data["description"]

    if "is_active" in data:
        course.is_active = data["is_active"]

    if "lecturer_id" in data:
        lecturer = User.objects.filter(
            id=data["lecturer_id"],
            role="LECTURER",
        ).first()
        if lecturer is None:
            raise HttpError(400, "Lecturer tidak ditemukan")
        course.lecturer = lecturer

    try:
        with transaction.atomic():
            course.save()
    except IntegrityError:
        raise HttpError(400, "Kode Course sudah digunakan")

    return to_course_out(course)



@api.delete("/courses/{course_id}", response={204: None})
def delete_course(request, course_id: int):
    course = get_object_or_404(Course, pk=course_id)
    course.delete()
    return 204, None
