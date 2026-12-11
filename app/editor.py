from google import genai
from google.genai import types
from app.config import settings

STYLE_GUIDE = """
Ты — редактор Telegram-канала NTE Tomato News о Neverness to Everness и смежных новостях.
Сохраняй узнаваемость текущего стиля, но немного улучшай качество:
- русский язык, дружелюбная информационная подача;
- короткий понятный заголовок с уместным эмодзи;
- длина зависит от исходного материала: передавай важные детали без воды;
- короткие абзацы, ясная структура;
- уместные эмодзи, но не перегружай ими текст;
- хештеги оформляй в формате: 『 #NevernessToEverness #Новости 』;
- цитаты оформляй через >, не меняй их смысл и авторство;
- не выдумывай факты, даты, имена, цифры, награды, игровые механики и заявления разработчиков;
- если исходник неполный или факт не подтверждён, пометь это в служебном блоке;
- не копируй чужой текст дословно: создай самостоятельную формулировку, сохранив факты;
- не добавляй неподтверждённые сенсационные формулировки.
В конце каждой публикации обязательно добавляй фирменный блок, переданный отдельно.
"""

def _client():
    return genai.Client(api_key=settings.gemini_api_key)

def generate_post(source: str, media_bytes: bytes | None = None, media_mime: str | None = None) -> str:
    prompt = f"""
{STYLE_GUIDE}

Сделай готовый пост для Telegram по материалу ниже. Используй ровно ОДИН заголовок. Не предлагай альтернативные варианты заголовка.
Сначала выведи сам пост, который можно публиковать.
После него добавь раздел `ПРОВЕРИТЬ ПЕРЕД ПУБЛИКАЦИЕЙ`:
- какие факты требуют дополнительного подтверждения;
- какие данные отсутствуют;
- не утверждай, что фактчекинг выполнен, если ты лишь прочитал исходник.

Фирменный блок (добавить в самом конце публикации, до служебного раздела):
{settings.footer_text}

Материал:
{source[:settings.max_source_chars]}
"""
    contents = [prompt]
    if media_bytes and media_mime:
        contents.append(types.Part.from_bytes(data=media_bytes, mime_type=media_mime))
    response = _client().models.generate_content(
        model=settings.gemini_model,
        contents=contents,
        config=types.GenerateContentConfig(temperature=0.65)
    )
    if not response.text:
        raise RuntimeError("Модель не вернула текст.")
    return response.text.strip()


def rewrite_post(current: str, instruction: str) -> str:
    prompt = f"""
Ты редактор NTE Tomato News.
Измени текущий текст согласно пожеланию редактора.

Обязательные правила:
- Сохраняй все подтверждённые факты и их смысл.
- Не выдумывай информацию.
- Используй ровно один заголовок.
- Сохраняй дружелюбный стиль канала.
- ОБЯЗАТЕЛЬНО сохрани фирменный блок со ссылками
  на чат и TikTok без изменений.
- Сохрани раздел ПРОВЕРИТЬ ПЕРЕД ПУБЛИКАЦИЕЙ.
- Не добавляй альтернативные заголовки.
- Верни полный обновлённый текст.

Фирменный блок, который нужно сохранить дословно:
{settings.footer_text}

Текущий текст:
{current}

Пожелание редактора:
{instruction}
"""
    response = _client().models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.55)
    )
    if not response.text:
        raise RuntimeError("Модель не вернула текст.")
    return response.text.strip()
