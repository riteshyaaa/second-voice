"""A restored legacy database must not quietly revive revoked audio references."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app import models
from app.core.database import Base
from app.services.audio_service import assert_storage_consent_integrity


def test_restored_false_consent_references_fail_closed(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        user = models.User(email="restore-guard@example.invalid", password_hash="unused")
        session = models.CommSession(user=user)
        asset = models.AudioAsset(session=session, file_path="", consent_stored=False)
        db.add(asset)
        db.commit()
        assert_storage_consent_integrity(db)

        asset.file_path = "legacy-audio.wav"
        db.commit()
        with pytest.raises(RuntimeError, match="Audio consent integrity check failed"):
            assert_storage_consent_integrity(db)

        from app import main

        monkeypatch.setattr(main, "init_db", lambda: None)
        monkeypatch.setattr(main, "SessionLocal", sessionmaker(bind=engine))
        with pytest.raises(RuntimeError, match="Audio consent integrity check failed"):
            main.startup()

        asset.file_path = ""
        derivative = models.AudioDerivative(parent=asset, file_path="legacy-derivative.wav")
        db.add(derivative)
        db.commit()
        with pytest.raises(RuntimeError, match="Audio consent integrity check failed"):
            assert_storage_consent_integrity(db)

        derivative.file_path = ""
        db.commit()
        assert_storage_consent_integrity(db)
