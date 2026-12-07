"""Ваш подсчёт метрик: валидация формата, скорость, стоимость"""
import re
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, ValidationError, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError

# Пороги из таблицы правил валидности

DESCRIPTION_MIN_CHARS, DESCRIPTION_MAX_CHARS = 120, 700
SENTENCES_MIN, SENTENCES_MAX = 2, 5
PROS_MIN, PROS_MAX = 2, 5
CONS_MIN, CONS_MAX = 1, 3
TAGS_MIN, TAGS_MAX = 3, 8

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class Card(BaseModel):
    product_id: str
    description: str = Field(min_length=DESCRIPTION_MIN_CHARS, max_length=DESCRIPTION_MAX_CHARS)
    pros: list[NonEmptyStr] = Field(min_length=PROS_MIN, max_length=PROS_MAX)
    cons: list[NonEmptyStr] = Field(min_length=CONS_MIN, max_length=CONS_MAX)
    tags: list[NonEmptyStr] = Field(min_length=TAGS_MIN, max_length=TAGS_MAX)

    @field_validator("product_id")
    @classmethod
    def check_product_id(cls, value: str, info: ValidationInfo) -> str:
        if not info.context or "product_id" not in info.context:
            raise RuntimeError('Card: передайте context={"product_id": ...} в model_validate_json')

        expected = info.context["product_id"]

        if value != expected:
            raise PydanticCustomError(
                "product_id_mismatch",
                "product_id must be {expected}, not {got}",
                {"expected": expected, "got": value},
            )
        return value

    @field_validator("description")
    @classmethod
    def check_sentences(cls, value: str) -> str:
        n = count_sentences(value)
        if not SENTENCES_MIN <= n <= SENTENCES_MAX:
            raise PydanticCustomError(
                "sentences_count",
                "Description should have {min} to {max} sentences, not {n}",
                {"n": n, "min": SENTENCES_MIN, "max": SENTENCES_MAX},
            )
        return value

    @classmethod
    def check_text(cls, text: str, product_id: str) -> tuple["Card | None", dict[str, str]]:
        try:
            return cls.model_validate_json(text, context={"product_id": product_id}), {}
        except ValidationError as e:
            errors = {}
            for err in e.errors():
                reason = f"{err['loc'][0]}: {err['type']}" if err["loc"] else err["type"]
                errors.setdefault(reason, err["msg"])
            return None, errors


def count_sentences(text):
    """Число предложений в тексте. Точка внутри числа концом предложения не считается."""
    return len([s for s in re.split(r"[.!?]+(?!\d)", text) if s.strip()])