"""Оффлайн-проверка логики без подключения к Telegram.

Проверяет: инициализацию БД, расчёт баланса, удаление операций,
сборку всех клавиатур и рендер всех экранов.
"""
import os
import tempfile

os.environ.setdefault("BOT_TOKEN", "123:TEST")
os.environ.setdefault("TZ", "Europe/Moscow")
db_path = os.path.join(tempfile.gettempdir(), "smoke_tutor.db")
if os.path.exists(db_path):
    os.remove(db_path)
os.environ["DB_PATH"] = db_path

from bot import db, keyboards, render  # noqa: E402
from bot.utils import balance_line, fmt_money, today_iso, valid_time  # noqa: E402

db.init_db()

# --- ученики и баланс ---
pid = db.add_student("Петя", 1200)
db.add_student("Маша", 1500)
assert db.student_balance(pid) == 0

db.add_operation(pid, "payment", 0, 6000, today_iso())
db.add_operation(pid, "lesson", 1, -1200, today_iso())
db.add_operation(pid, "lesson", 2, -2400, today_iso())
assert db.student_balance(pid) == 6000 - 1200 - 2400 == 2400, db.student_balance(pid)

# удаление операции пересчитывает баланс
ops = db.list_operations(50, 0)
last_lesson = next(o for o in ops if o["type"] == "lesson" and o["quantity"] == 2)
db.delete_operation(last_lesson["id"])
assert db.student_balance(pid) == 6000 - 1200 == 4800, db.student_balance(pid)

# отрицательный баланс
nid = db.add_student("Должник", 1000)
db.add_operation(nid, "lesson", 1, -1000, today_iso())
assert db.student_balance(nid) == -1000
assert "🔴" in balance_line(-1000, 1000)
assert "🟢" in balance_line(4800, 1200)

# --- настройки ---
st = db.get_settings()
assert st["alert_time"] == "21:00"
db.set_alert_time("09:30")
assert db.get_settings()["alert_time"] == "09:30"
db.set_alert_enabled(False)
assert db.get_settings()["alert_enabled"] == 0

# --- утилиты ---
assert fmt_money(12000) == "12 000 ₽"
assert fmt_money(-1200) == "−1 200 ₽"
assert valid_time("9:5") == "09:05"
assert valid_time("25:00") is None
assert valid_time("21.00") == "21:00"

# --- клавиатуры ---
students = db.list_students()
keyboards.main_menu()
keyboards.students_page(students, 0, action="card")
keyboards.students_page(students, 0, action="edit")
keyboards.student_card(pid, 0)
keyboards.payment_amounts(pid, 0)
keyboards.student_back(pid, 0)
keyboards.payment_confirm(pid, 1500, 0)
keyboards.manage_menu()
keyboards.del_student_confirm(pid, 0)
keyboards.alerts_menu(True)
keyboards.alerts_menu(False)
keyboards.history_page(db.list_operations(8, 0), 0, 1)
keyboards.op_del_confirm(1, 0)
keyboards.only_back("main")

# --- рендер экранов ---
assert render.main_screen()[0]
assert render.students_screen(0, action="card")[0]
assert render.students_screen(0, action="edit")[0]
assert render.student_card_screen(pid, 0)[0]
assert render.student_card_screen(999999, 0) is None
assert render.manage_screen()[0]
assert render.alerts_screen()[0]
assert render.history_screen(0)[0]

# --- роли и родители (итерация 2) ---
from bot import access  # noqa: E402
from bot.config import config  # noqa: E402

# редактирование ученика
db.update_student_name(pid, "Пётр")
db.update_student_rate(pid, 1300)
assert db.get_student(pid)["name"] == "Пётр"
assert db.get_student(pid)["rate"] == 1300

# привязка родителей (используем не-преподавательские ID)
PARENT_A, PARENT_B = 111111, 222222
assert not access.is_teacher(PARENT_A)
db.add_parent(pid, PARENT_A)
db.add_parent(pid, PARENT_B)
db.add_parent(pid, PARENT_A)  # дубль игнорируется
assert sorted(db.list_parents(pid)) == [PARENT_A, PARENT_B]
assert db.is_parent_of(PARENT_A, pid)
assert not db.is_parent_of(PARENT_A, nid)
assert [s["id"] for s in db.students_for_parent(PARENT_A)] == [pid]

# роли
assert access.role_of(PARENT_A) == "parent"
assert access.role_of(config.teacher_ids[0]) == "teacher"
assert access.role_of(987654321) is None  # посторонний

# статистика для родителя
paid_sum, paid_count = db.payments_total(pid)
assert paid_sum == 6000 and paid_count == 1, (paid_sum, paid_count)
from bot.utils import now  # noqa: E402
_n = now()
month_lessons = db.lessons_in_month(pid, _n.year, _n.month)
assert len(month_lessons) >= 1

# удаление родителя
db.remove_parent(pid, PARENT_B)
assert db.list_parents(pid) == [PARENT_A]

# клавиатуры и экраны новой части
keyboards.manage_menu()
keyboards.add_student_skip()
keyboards.student_edit_card(pid, 0)
keyboards.parents_menu(pid, db.list_parents(pid), 0)
keyboards.del_student_confirm(pid, 0)
keyboards.parent_children(db.students_for_parent(PARENT_A))
keyboards.parent_back()
keyboards.back_to_edit(pid, 0)
keyboards.back_to_parents(pid, 0)
assert render.students_screen(0, action="edit")[0]
assert render.student_edit_screen(pid, 0)[0]
assert render.student_edit_screen(999999, 0) is None
assert render.parents_screen(pid, 0)[0]
assert render.parent_home_screen(PARENT_A)[0]
assert render.parent_child_screen(pid, PARENT_A)[0]
assert render.parent_child_screen(pid, 987654321) is None  # чужой родитель

# каскадное удаление привязок родителей вместе с учеником
db.delete_student(pid)
assert db.list_parents(pid) == []
assert db.students_for_parent(PARENT_A) == []

# пустой список
for s in db.list_students():
    db.delete_student(s["id"])
assert "пуст" in render.students_screen(0, action="card")[0]
assert "пуст" in render.history_screen(0)[0]

print("SMOKE TEST PASSED")
