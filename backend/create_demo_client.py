
from app.database import SessionLocal
from app.models.client import Client


def create_demo_client():
    db = SessionLocal()

    try:
        existing = db.query(Client).filter(
            Client.email == "demo@gstinvoicebox.test"
        ).first()

        if existing:
            print("Demo client already exists.")
            print("Client ID:", existing.id)
            return

        client = Client(
            name="Demo CA Firm",
            legal_name="Demo CA Firm Testing Unit",
            gstin="27ABCDE1234F1Z5",
            email="demo@gstinvoicebox.test",
            phone="9000000000",
            address="Pune, Maharashtra, India",
            state_code="27",
            financial_year="2026-27",
            is_active=True
        )

        db.add(client)
        db.commit()
        db.refresh(client)

        print("Demo client created successfully!")
        print("Client ID:", client.id)
        print("Client name:", client.name)
        print("GSTIN:", client.gstin)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_demo_client()
