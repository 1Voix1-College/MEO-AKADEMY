from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable


DATE_FORMAT = "%Y-%m-%d"


class ValidationError(ValueError):
    """Raised when user input cannot be converted to a valid expense."""


@dataclass(frozen=True)
class Expense:
    amount: float
    category: str
    date: date

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["date"] = self.date.strftime(DATE_FORMAT)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Expense":
        try:
            return cls(
                amount=parse_amount(data.get("amount", "")),
                category=parse_category(data.get("category", "")),
                date=parse_date(data.get("date", "")),
            )
        except AttributeError as exc:
            raise ValidationError("Запись расхода должна быть объектом") from exc


def parse_amount(value: object) -> float:
    text = str(value).replace(",", ".").strip()
    try:
        amount = float(text)
    except ValueError as exc:
        raise ValidationError("Сумма должна быть числом") from exc

    if amount <= 0:
        raise ValidationError("Сумма должна быть больше нуля")
    return round(amount, 2)


def parse_category(value: object) -> str:
    category = str(value).strip()
    if not category:
        raise ValidationError("Категория обязательна")
    return category


def parse_date(value: object) -> date:
    text = str(value).strip()
    try:
        return datetime.strptime(text, DATE_FORMAT).date()
    except ValueError as exc:
        raise ValidationError("Дата должна быть в формате YYYY-MM-DD") from exc


def make_expense(amount: object, category: object, expense_date: object) -> Expense:
    return Expense(
        amount=parse_amount(amount),
        category=parse_category(category),
        date=parse_date(expense_date),
    )


class ExpenseBook:
    def __init__(self, expenses: Iterable[Expense] | None = None) -> None:
        self.expenses: list[Expense] = list(expenses or [])

    def add(self, amount: object, category: object, expense_date: object) -> Expense:
        expense = make_expense(amount, category, expense_date)
        self.expenses.append(expense)
        return expense

    def clear(self) -> None:
        self.expenses.clear()

    def remove(self, expense: Expense) -> None:
        self.expenses.remove(expense)

    def categories(self) -> list[str]:
        return sorted({expense.category for expense in self.expenses}, key=str.casefold)

    def filter(
        self,
        category: str = "",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[Expense]:
        category = category.strip()
        result = self.expenses

        if category:
            result = [
                expense
                for expense in result
                if expense.category.casefold() == category.casefold()
            ]
        if start_date:
            result = [expense for expense in result if expense.date >= start_date]
        if end_date:
            result = [expense for expense in result if expense.date <= end_date]

        return sorted(result, key=lambda expense: (expense.date, expense.category))

    def total(
        self,
        category: str = "",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> float:
        return round(
            sum(
                expense.amount
                for expense in self.filter(
                    category=category,
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            2,
        )

    def save_json(self, path: str | Path) -> None:
        file_path = Path(path)
        payload = [expense.to_dict() for expense in self.expenses]
        file_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load_json(cls, path: str | Path) -> "ExpenseBook":
        file_path = Path(path)
        try:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValidationError("JSON-файл некорректен") from exc

        if not isinstance(payload, list):
            raise ValidationError("JSON-файл должен содержать список расходов")

        return cls(Expense.from_dict(item) for item in payload)
