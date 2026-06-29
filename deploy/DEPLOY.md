# Деплой на сервер (Ubuntu/Debian, 24/7 через systemd)

Бот работает в режиме **long polling**, поэтому белый IP/домен и открытые порты
не нужны — достаточно исходящего доступа в интернет.

## 1. Подготовка сервера

```bash
ssh root@<IP>
apt update && apt install -y python3 python3-venv python3-pip git
```

## 2. Получить код

```bash
cd /opt
git clone https://github.com/leonovvladimirhq-svg/tutor_control.git
cd tutor_control
```

## 3. Виртуальное окружение и зависимости

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

## 4. Настроить секреты (.env НЕ в репозитории)

```bash
cp .env.example .env
nano .env        # вставить BOT_TOKEN, при необходимости поменять TZ/время алерта
```

`.env`:
```
BOT_TOKEN=<токен от @BotFather>
TZ=Europe/Moscow
DB_PATH=/opt/tutor_control/tutor.db
DEFAULT_ALERT_TIME=21:00
```

## 5. Проверка запуска вручную

```bash
.venv/bin/python -m bot.main
# в Telegram отправьте боту /start — должно появиться меню. Ctrl+C для остановки.
```

## 6. Автозапуск через systemd

```bash
cp deploy/tutor-bot.service /etc/systemd/system/tutor-bot.service
systemctl daemon-reload
systemctl enable --now tutor-bot
systemctl status tutor-bot          # должно быть active (running)
journalctl -u tutor-bot -f          # живой лог
```

## Обновление версии

```bash
cd /opt/tutor_control
git pull
.venv/bin/pip install -r requirements.txt
systemctl restart tutor-bot
```

## Бэкап базы (вручную, до автоматизации в следующих итерациях)

```bash
cp /opt/tutor_control/tutor.db ~/tutor-backup-$(date +%F).db
```

## Безопасность

- Смените установочный пароль root и по возможности перейдите на SSH-ключ.
- Файл `.env` и `tutor.db` не должны попадать в git (уже в `.gitignore`).
