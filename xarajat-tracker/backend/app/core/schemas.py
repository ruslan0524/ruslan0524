import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TxType = Literal["expense", "income"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LinkRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)
    device_name: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class AccountOut(ORM):
    id: uuid.UUID
    type: str
    name: str
    currency: str
    opening_balance: Decimal
    updated_at: datetime
    deleted_at: datetime | None = None


class CategoryOut(ORM):
    id: uuid.UUID
    slug: str
    name: str
    kind: str
    icon: str | None = None
    color: str | None = None
    updated_at: datetime
    deleted_at: datetime | None = None


class TransactionOut(ORM):
    id: uuid.UUID
    account_id: uuid.UUID
    category_id: uuid.UUID
    type: TxType
    amount: Decimal
    currency: str
    note: str | None = None
    source: str
    occurred_at: datetime
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None


class TransactionIn(BaseModel):
    id: uuid.UUID | None = None  # oflayn yaratilgan bo'lsa mijoz beradi
    account_id: uuid.UUID
    category_id: uuid.UUID
    type: TxType
    amount: Decimal = Field(gt=0)
    currency: str = Field(default="UZS", min_length=3, max_length=3)
    note: str | None = None
    occurred_at: datetime | None = None


class TransactionPatch(BaseModel):
    account_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    type: TxType | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    note: str | None = None
    occurred_at: datetime | None = None


class BalanceItem(BaseModel):
    id: uuid.UUID
    type: str
    name: str
    currency: str
    balance: Decimal


class CategoryShare(BaseModel):
    slug: str
    name: str
    icon: str | None = None
    amount: Decimal
    share: float


class PeriodSummary(BaseModel):
    currency: str
    income: Decimal
    expense: Decimal
    net: Decimal
    by_category: list[CategoryShare]


class HomeSummary(BaseModel):
    accounts: list[BalanceItem]
    totals: dict[str, Decimal]
    today: PeriodSummary
    month: PeriodSummary


class SyncTransaction(TransactionIn):
    id: uuid.UUID
    updated_at: datetime
    deleted_at: datetime | None = None


class SyncPush(BaseModel):
    transactions: list[SyncTransaction] = []


class SyncResult(BaseModel):
    applied: list[uuid.UUID]
    skipped: list[uuid.UUID]
    server_time: datetime


class SyncPull(BaseModel):
    server_time: datetime
    accounts: list[AccountOut]
    categories: list[CategoryOut]
    transactions: list[TransactionOut]
