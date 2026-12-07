"""Обработка пакета: сборка промптов, стратегия длинного входа, concurrency"""
import asyncio, time
from check_metrics import Card


CARD_SCHEMA = Card.model_json_schema()

def card_response_format(product_id):
    """response_format для запроса по одному товару.

    product_id зафиксирован через const: модель физически не сможет написать чужой id.
    additionalProperties=False не даёт тратить токены на лишние поля (в проверке они не брак).
    Число предложений схемой не выражается — его по-прежнему ловит Card.check_text.
    """
    schema = {
        **CARD_SCHEMA,
        "properties": {**CARD_SCHEMA["properties"], "product_id": {"type": "string", "const": product_id}},
        "additionalProperties": False,
    }
    return {"type": "json_schema", "json_schema": {"name": "card", "schema": schema}}


# Повтор при браке: в диалог добавляется ответ модели и это сообщение со списком ошибок из Card.check_text
RETRY_PROMPT = """Карточка не прошла проверку:
{errors}
Исправь эти ошибки и верни карточку целиком, только JSON."""

# Длинный вход. Вводные фразы, с которыми в данных повторяются одни и те же отзывы
REVIEW_FILLERS = (
    "Заказывал на подарок. ", "Коротко: ", "Пользуюсь месяц. ", "Пользуюсь каждый день. ",
    "Пользуюсь пару недель. ", "В целом ", "Купил на замену старому. ", "Что могу сказать: ",
    "Брал для себя. ",
)

def clean_reviews(reviews):
    """Срезает вводные фразы и убирает дубли. Порядок первого появления сохраняется."""
    cores = []
    for text in reviews:
        text = text.strip()
        for filler in REVIEW_FILLERS:
            if text.startswith(filler):
                text = text[len(filler):]
                break
        if text:
            cores.append(text)
    return list(dict.fromkeys(cores))


async def run_concurrent(items, concurrency, generate_one):
    """Отправляет запросы параллельно, не больше `concurrency` одновременно.

    generate_one — ваша асинхронная функция, принимает один товар и возвращает
    словарь с результатом. Возвращает список результатов и общее время прогона.
    """
    sem = asyncio.Semaphore(concurrency)

    async def wrapped(item):
        async with sem:
            return await generate_one(item)

    started = time.perf_counter()
    results = await asyncio.gather(*[wrapped(it) for it in items])
    return results, time.perf_counter() - started

