
from django.core.management.base import BaseCommand
from django.db import transaction

from users.models import User
from catalog.models import Course


class Command(BaseCommand):
    help = "Buat dataset Course performa tanpa duplikasi"

    def handle(self, *args, **options):

        # ==========================================
        # 1. MENCARI DOSEN YANG SUDAH TERSEDIA
        # ==========================================
        lecturer = User.objects.filter(
            role="LECTURER"
        ).first()

        if lecturer is None:
            self.stderr.write(
                "Buat minimal satu User dengan role LECTURER terlebih dahulu."
            )
            return

        # ==========================================
        # 2. MENGAMBIL KODE COURSE YANG SUDAH ADA
        # ==========================================
        existing = set(
            Course.objects.filter(
                code__startswith="PERF"
            ).values_list("code", flat=True)
        )

        # ==========================================
        # 3. MENYIAPKAN 10.000 COURSE
        # ==========================================
        rows = [
            Course(
                code=f"PERF{i:05d}",
                title=f"Performance Course {i}",
                lecturer=lecturer,
                is_active=(i % 5 != 0),
            )
            for i in range(10000)
            if f"PERF{i:05d}" not in existing
        ]

        # ==========================================
        # 4. MENYIMPAN DATA SECARA BATCH
        # ==========================================
        with transaction.atomic():
            Course.objects.bulk_create(
                rows,
                batch_size=500,
            )

        # ==========================================
        # 5. MENAMPILKAN HASIL
        # ==========================================
        self.stdout.write(
            self.style.SUCCESS(
                f"Course baru: {len(rows)}; "
                f"total Course: {Course.objects.count()}"
            )
        )
