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
keyboards.students_page(students, 0, action="del")
keyboards.student_card(pid, 0)
keyboards.payment_amounts(pid, 0)
keyboards.student_back(pid, 0)
keyboards.payment_confirm(pid, 1500, 0)
keyboards.manage_menu()
keyboards.del_student_confirm(pid)
keyboards.alerts_menu(True)
keyboards.alerts_menu(False)
keyboards.history_page(db.list_operations(8, 0), 0, 1)
keyboards.op_del_confirm(1, 0)
keyboards.only_back("main")

# --- рендер экранов ---
assert render.main_screen()[0]
assert render.students_screen(0, action="card")[0]
assert render.students_screen(0, action="del")[0]
assert render.student_card_screen(pid, 0)[0]
assert render.student_card_screen(999999, 0) is None
assert render.manage_screen()[0]
assert render.alerts_screen()[0]
assert render.history_screen(0)[0]

# пустой список
for s in db.list_students():
    db.delete_student(s["id"])
assert "пуст" in render.students_screen(0, action="card")[0]
assert "пуст" in render.history_screen(0)[0]

print("SMOKE TEST PASSED")
