from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.store import BudgetStore, Trip

CategoryType = Literal["transport", "food", "stay", "other"]


class TripCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    budget: float = Field(..., gt=0)


class BudgetIncrease(BaseModel):
    new_budget: float = Field(..., gt=0)


class ExpenseCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    category: CategoryType = "other"
    amount: float = Field(..., gt=0)


class ExpenseOut(BaseModel):
    id: int
    trip_id: int
    title: str
    category: str
    amount: float


class TripOut(BaseModel):
    id: int
    title: str
    budget: float
    spent: float
    remaining: float
    is_over_budget: bool
    expenses: list[ExpenseOut]


def serialize_trip(trip: Trip) -> TripOut:
    return TripOut(
        id=trip.id,
        title=trip.title,
        budget=trip.budget,
        spent=trip.spent,
        remaining=trip.remaining,
        is_over_budget=trip.is_over_budget,
        expenses=[
            ExpenseOut(
                id=e.id,
                trip_id=e.trip_id,
                title=e.title,
                category=e.category,
                amount=e.amount,
            )
            for e in trip.expenses
        ],
    )


app = FastAPI(
    title="Trip Budget API",
    version="1.0.0",
    description="API для учёта бюджета поездки, трат и контроля превышения лимита",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = BudgetStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/trips", response_model=list[TripOut])
def get_trips() -> list[TripOut]:
    return [serialize_trip(t) for t in store.list_trips()]


@app.post("/trips", response_model=TripOut, status_code=201)
def create_trip(payload: TripCreate) -> TripOut:
    if not payload.title.strip():
        raise HTTPException(status_code=422, detail="Название поездки не может быть пустым")
    trip = store.create_trip(title=payload.title, budget=payload.budget)
    return serialize_trip(trip)


@app.get("/trips/{trip_id}", response_model=TripOut)
def get_trip(trip_id: int) -> TripOut:
    trip = store.get_trip(trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Поездка не найдена")
    return serialize_trip(trip)


@app.patch("/trips/{trip_id}/budget", response_model=TripOut)
def update_budget(trip_id: int, payload: BudgetIncrease) -> TripOut:
    try:
        trip = store.increase_budget(trip_id=trip_id, new_budget=payload.new_budget)
        return serialize_trip(trip)
    except KeyError:
        raise HTTPException(status_code=404, detail="Поездка не найдена")
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Новый бюджет должен быть строго больше текущего",
        )


@app.post("/trips/{trip_id}/expenses", response_model=TripOut, status_code=201)
def add_expense(trip_id: int, payload: ExpenseCreate) -> TripOut:
    if not payload.title.strip():
        raise HTTPException(status_code=422, detail="Название траты не может быть пустым")
    try:
        store.add_expense(
            trip_id=trip_id,
            title=payload.title,
            category=payload.category,
            amount=payload.amount,
        )
        trip = store.get_trip(trip_id)
        assert trip is not None
        return serialize_trip(trip)
    except KeyError:
        raise HTTPException(status_code=404, detail="Поездка не найдена")


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int) -> None:
    try:
        store.delete_expense(expense_id=expense_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Расход не найден")