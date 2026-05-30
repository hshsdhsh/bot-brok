from datetime import datetime
from sqlalchemy import BigInteger, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=True, unique=True)
    email: Mapped[str] = mapped_column(String(255), nullable=True, unique=True)
    residence_country: Mapped[str] = mapped_column(String(100), nullable=True)
    
    # Onboarding details
    kyc_status: Mapped[str] = mapped_column(String(50), default="Not Started")  # Not Started, Pending, Approved, Rejected
    kyc_link: Mapped[str] = mapped_column(String(512), nullable=True)
    
    # Auth & Trading cabinet link
    client_id: Mapped[str] = mapped_column(String(100), nullable=True, unique=True) # Linked broker client ID
    is_authorized: Mapped[bool] = mapped_column(Boolean, default=False)             # Has passed 2FA authorization
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    accounts: Mapped[list["Account"]] = relationship(back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User {self.telegram_id} - {self.full_name or 'New'}>"


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.telegram_id", ondelete="CASCADE"))
    
    account_number: Mapped[str] = mapped_column(String(50), unique=True)  # MT4/MT5 Login
    account_type: Mapped[str] = mapped_column(String(50))                 # Demo, Real Retail, Real Professional
    
    # Meta (cached from API)
    balance: Mapped[float] = mapped_column(default=0.0)
    equity: Mapped[float] = mapped_column(default=0.0)
    free_margin: Mapped[float] = mapped_column(default=0.0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="accounts")

    def __repr__(self) -> str:
        return f"<Account {self.account_number} ({self.account_type})>"
