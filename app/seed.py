"""Create demo users + MOCK alarms/KPIs:  uv run python -m app.seed
Passwords come from env (SEED_ENGINEER_PASSWORD / SEED_AGENT_PASSWORD) with dev defaults."""
import os
import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import Alarm, Kpi, User
from app.security import hash_password

MOCK_ALARMS = [
    ("MME-LAB-01", "MME", "S1-LINK-DOWN", "critical", "S1-MME association lost towards eNB-LAB-07"),
    ("MME-LAB-01", "MME", "ATTACH-FAIL-HIGH", "major", "Attach failure rate above threshold"),
    ("SGW-LAB-02", "SGW", "GTPU-PATH-FAIL", "major", "GTP-U path failure to peer"),
    ("PGW-LAB-01", "PGW", "DIAMETER-GX-DOWN", "critical", "Gx peer unreachable (PCRF-LAB)"),
    ("AMF-LAB-01", "AMF", "NRF-REG-FAIL", "major", "NF registration with NRF failing"),
    ("SMF-LAB-01", "SMF", "PFCP-HB-TIMEOUT", "minor", "PFCP heartbeat timeout to UPF-LAB-01"),
    ("UPF-LAB-01", "UPF", "CPU-HIGH", "warning", "CPU utilisation above 85%"),
]
KPIS = {"attach_success_rate": (95, 99.9), "session_drop_rate": (0.1, 2.0), "cpu_util": (20, 90)}


def run() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for name, role, env in (("engineer1", "noc_engineer", "SEED_ENGINEER_PASSWORD"),
                                ("engineer2", "noc_engineer", "SEED_ENGINEER_PASSWORD"),
                                ("noc-agent", "agent", "SEED_AGENT_PASSWORD")):
            if not db.scalar(select(User).where(User.username == name)):
                db.add(User(username=name, role=role,
                            password_hash=hash_password(os.getenv(env, "dev-password"))))
        if not db.scalar(select(Alarm).limit(1)):
            now = datetime.now(UTC)
            for i, (node, ntype, code, sev, txt) in enumerate(MOCK_ALARMS):
                db.add(Alarm(node=node, node_type=ntype, code=code, severity=sev, text=txt,
                             raised_at=now - timedelta(minutes=5 * i)))
            for node in {a[0] for a in MOCK_ALARMS}:
                for name, (lo, hi) in KPIS.items():
                    for m in range(3):
                        db.add(Kpi(node=node, name=name, value=round(random.uniform(lo, hi), 2),
                                   measured_at=now - timedelta(minutes=15 * m)))
        db.commit()
    print("Seeded users (engineer1, engineer2, noc-agent) and mock alarms/KPIs.")


if __name__ == "__main__":
    run()
