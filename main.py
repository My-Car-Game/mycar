from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, BigInteger, String, Text
from sqlalchemy.orm import declarative_base, sessionmaker
import json, os

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Для Render: база данных SQLite будет создана в папке /tmp (так как диск эфемерный)
# ВАЖНО: на бесплатном тарифе Render данные могут сбрасываться при перезапуске.
# Для постоянного хранения лучше использовать PostgreSQL (см. примечание в конце).
DATABASE_URL = "sqlite:///./game.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class Player(Base):
    __tablename__ = "players"
    user_id = Column(BigInteger, primary_key=True)
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    state_data = Column(Text, default="{}")

Base.metadata.create_all(bind=engine)

class SaveRequest(BaseModel):
    user_id: int
    username: str = None
    first_name: str = None
    state: dict

class LoadRequest(BaseModel):
    user_id: int

@app.post("/api/save")
def save_game(req: SaveRequest):
    db = SessionLocal()
    try:
        player = db.query(Player).filter(Player.user_id == req.user_id).first()
        if not player:
            player = Player(user_id=req.user_id)
            db.add(player)
        player.username = req.username
        player.first_name = req.first_name
        player.state_data = json.dumps(req.state)
        db.commit()
        return {"status": "ok"}
    finally:
        db.close()

@app.post("/api/load")
def load_game(req: LoadRequest):
    db = SessionLocal()
    try:
        player = db.query(Player).filter(Player.user_id == req.user_id).first()
        if player:
            return {"status": "ok", "state": json.loads(player.state_data)}
        return {"status": "empty", "state": None}
    finally:
        db.close()

@app.get("/")
def health():
    return {"status": "ok"}