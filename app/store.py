from dataclasses import dataclass, field


@dataclass
class Expense:
    id: int
    trip_id: int
    title: str
    category: str
    amount: float


@dataclass
class Trip:
    id: int
    title: str
    budget: float
    expenses: list[Expense] = field(default_factory=list)

    @property
    def spent(self) -> float:
        return round(sum(item.amount for item in self.expenses), 2)

    @property
    def remaining(self) -> float:
        return round(self.budget - self.spent, 2)

    @property
    def is_over_budget(self) -> bool:
        return self.spent > self.budget


class BudgetStore:
    def __init__(self) -> None:
        self._trips: dict[int, Trip] = {}
        self._trip_seq = 0
        self._expense_seq = 0

    def create_trip(self, title: str, budget: float) -> Trip:
        self._trip_seq += 1
        trip = Trip(id=self._trip_seq, title=title.strip(), budget=round(budget, 2))
        self._trips[trip.id] = trip
        return trip

    def list_trips(self) -> list[Trip]:
        return list(self._trips.values())

    def get_trip(self, trip_id: int) -> Trip | None:
        return self._trips.get(trip_id)

    def increase_budget(self, trip_id: int, new_budget: float) -> Trip:
        trip = self._trips.get(trip_id)
        if trip is None:
            raise KeyError("TRIP_NOT_FOUND")
        rounded = round(new_budget, 2)
        if rounded <= trip.budget:
            raise ValueError("BUDGET_MUST_INCREASE")
        trip.budget = rounded
        return trip

    def add_expense(self, trip_id: int, title: str, category: str, amount: float) -> Expense:
        trip = self._trips.get(trip_id)
        if trip is None:
            raise KeyError("TRIP_NOT_FOUND")
        expense = Expense(
            id=self._next_expense_id(),
            trip_id=trip_id,
            title=title.strip(),
            category=category,
            amount=round(amount, 2),
        )
        trip.expenses.append(expense)
        return expense

    def delete_expense(self, expense_id: int) -> None:
        for trip in self._trips.values():
            for idx, exp in enumerate(trip.expenses):
                if exp.id == expense_id:
                    trip.expenses.pop(idx)
                    return
        raise KeyError("EXPENSE_NOT_FOUND")

    def _next_expense_id(self) -> int:
        self._expense_seq += 1
        return self._expense_seq