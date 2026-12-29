"""Create or reset a dashboard account: python scripts/create_admin.py you@example.com"""
import getpass, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sqlalchemy import delete, select
from app import registry, security
from app.models import Session_, SessionLocal, User

if len(sys.argv) != 2 or "@" not in sys.argv[1]:
    raise SystemExit(__doc__)
password = getpass.getpass("Password (10+ characters): ")
if len(password) < 10 or password != getpass.getpass("Again: "):
    raise SystemExit("Passwords must match and have at least 10 characters.")
registry.sync()
with SessionLocal.begin() as db:
    h = security.lookup_hash(sys.argv[1])
    user = db.scalar(select(User).where(User.email_hash == h)) or User(email_hash=h, email_enc=security.encrypt(sys.argv[1]))
    user.role, user.password_hash = "admin", security.hash_password(password)
    db.add(user)
    db.flush()
    db.execute(delete(Session_).where(Session_.user_id == user.id))
print("Dashboard account ready.")
