import json

from sqlalchemy.orm import Session

from .auth import hash_password
from .config import settings
from .models import Lead, Product, Ticket, User
from .rag import ingest_document
from .seed_data import DOCS, PRODUCTS


def seed_all(db: Session) -> None:
    if not db.query(User).filter(User.email == settings.demo_admin_email).first():
        db.add(User(email=settings.demo_admin_email,
                    password_hash=hash_password(settings.demo_admin_password),
                    name="Demo Admin", role="admin"))
    for p in PRODUCTS:
        if not db.get(Product, p["id"]):
            db.add(Product(id=p["id"], name=p["name"], category=p["category"],
                           description=p["description"], price_inr=p["price_inr"],
                           stock=p["stock"], specs=json.dumps(p["specs"])))
    db.commit()
    from .models import Document
    existing_titles = {d.title for d in db.query(Document).all()}
    for title, content in DOCS:
        if title not in existing_titles:
            ingest_document(db, title, content, source="seed-demo")
    if db.query(Ticket).count() == 0:
        db.add(Ticket(subject="Demo ticket: treadmill belt alignment",
                      description="Seeded demo ticket so ticket-status lookup can be tried.",
                      contact="demo@example.com", status="in_progress", priority="normal"))
        db.add(Lead(name="Demo Lead", contact="demo@example.com",
                    interest="Seeded demo lead: home gym starter kit", status="new"))
        db.commit()
