# NTE Tomato AI Editor

Telegram-бот-редактор для NTE Tomato News. Ты вручную пересылаешь ему новости, ссылки, текст, фотографии или небольшие видео. Бот делает черновик в заданном стиле и ждёт твоего одобрения.

## Возможности MVP
- Принимать пересланные посты и обычный текст в личном чате.
- Принимать ссылки и извлекать текст доступных веб-страниц.
- Принимать фотографии и небольшие видео.
- Создавать пост с заголовком, основным текстом, хештегами и фирменным блоком.
- Переписывать черновик по команде.
- Публиковать в канал только после нажатия «Одобрить».
- Хранить черновики в SQLite.

## Бесплатность и ограничения
Gemini API имеет бесплатный тариф с лимитами; доступность моделей меняется. Проверь https://ai.google.dev/gemini-api/docs/pricing и доступность модели в Google AI Studio. Бесплатный тариф может использовать переданные запросы для улучшения продуктов Google. Не отправляй конфиденциальные данные.

Oracle Cloud Always Free может быть доступен не во всех регионах и зависит от наличия ресурсов и проверки аккаунта. Бесплатность и лимиты внешних сервисов не гарантируются навсегда.

## Структура проекта
```text
nte-tomato-ai-editor/
├── app/
│   ├── __init__.py
│   ├── bot.py
│   ├── config.py
│   ├── database.py
│   ├── editor.py
│   └── web_extract.py
├── deploy/nte-editor.service
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 1. Создай Telegram-бота
1. Открой @BotFather.
2. Отправь `/newbot`, придумай имя и username.
3. Сохрани токен в надёжном месте.
4. Открой нового бота и нажми Start.

## 2. Получи Gemini API key
1. Открой https://aistudio.google.com/apikey
2. Создай API key.
3. Не публикуй ключ в GitHub и не отправляй его в чаты.

## 3. Узнай Telegram user ID
Напиши @userinfobot и скопируй числовой ID в `ADMIN_USER_ID`.

## 4. Подготовь канал
Добавь бота администратором в свой канал и дай право публиковать сообщения. Укажи числовой ID канала в `CHANNEL_ID` (обычно начинается с `-100`). Не одобряй публикации, пока не проверишь тестовый запуск.

## 5. Установка на Ubuntu / Oracle Cloud
Подключись к серверу по SSH и выполни:
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
git clone https://github.com/ТВОЙ-АККАУНТ/nte-tomato-ai-editor.git
cd nte-tomato-ai-editor
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
```
Заполни переменные в `.env`. В nano: `Ctrl+O`, Enter, `Ctrl+X`.

Тестовый запуск:
```bash
python -m app.bot
```
Напиши боту `/start`. Для остановки нажми `Ctrl+C`.

## 6. Автозапуск через systemd
Скопируй проект в `/opt/nte-tomato-ai-editor`, затем замени `YOUR_LINUX_USER` в `deploy/nte-editor.service` на имя пользователя Ubuntu:
```bash
sudo mkdir -p /opt/nte-tomato-ai-editor
sudo cp -r . /opt/nte-tomato-ai-editor/
sudo chown -R $USER:$USER /opt/nte-tomato-ai-editor
sudo cp deploy/nte-editor.service /etc/systemd/system/nte-editor.service
sudo systemctl daemon-reload
sudo systemctl enable --now nte-editor
sudo systemctl status nte-editor
```
Логи:
```bash
journalctl -u nte-editor -f
```
Обновление:
```bash
cd /opt/nte-tomato-ai-editor
git pull
source .venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart nte-editor
```

## 7. Фирменный блок
В `.env` замени ссылки-заполнители в `FOOTER_TEXT` на реальные ссылки чата и TikTok. Используй `\n` для новой строки. Пока ссылки не заменены, не публикуй черновики.

## Команды
- `/start` — приветствие.
- `/help` — инструкция.
- `/style` — кратко показать правила стиля.
- `/cancel` — отменить ручное редактирование.

## Ограничения первой версии
- Бот не обходит paywall, защиту от ботов и закрытые сайты.
- Защищённые от пересылки Telegram-посты могут быть недоступны.
- Для видео есть ограничения Telegram Bot API, размера файла и поддержки мультимедиа моделью.
- Автоматическая проверка не гарантирует истинность новости. Сомнительные факты нужно проверять вручную.
- Бот не является системой мониторинга новостей: ты сама выбираешь и отправляешь материалы.
- Видеофайлы отправляются модели как вложения; совместимость зависит от модели и лимитов API.

## Безопасность
- `.env` исключён из Git через `.gitignore`.
- Никогда не загружай токен Telegram или Gemini API key в публичный репозиторий.
- При утечке токена отзови его через BotFather и создай новый.
- Доступ к боту ограничен значением `ADMIN_USER_ID`.
