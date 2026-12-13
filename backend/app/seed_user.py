import argparse
from getpass import getpass

from sqlmodel import Session, select

from app.database import engine
from app.models import User, UserRole, UserStatus
from app.security import hash_password
from app.services.clan_sync import normalize_tag


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed an initial owner/admin/member user.")
    parser.add_argument("--player-tag", required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", help="Defaults to an interactive prompt.")
    parser.add_argument("--role", choices=[role.value for role in UserRole], default=UserRole.OWNER.value)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    player_tag = normalize_tag(args.player_tag)
    password = args.password or getpass("Password: ")
    if len(password) < 8:
        raise SystemExit("Use at least eight characters for the password.")

    with Session(engine) as session:
        existing_user = session.exec(
            select(User).where((User.player_tag == player_tag) | (User.username == args.username))
        ).first()
        if existing_user is not None:
            raise SystemExit("A user with that player tag or username already exists.")

        user = User(
            player_tag=player_tag,
            username=args.username,
            password_hash=hash_password(password),
            role=args.role,
            status=UserStatus.ACTIVE.value,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        print(f"Created {user.role} user {user.username} for {user.player_tag}.")


if __name__ == "__main__":
    main()
