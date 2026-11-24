
from app.db import (
    create_user_with_token,
    get_user_by_token
)


def test_token():

    # Opret en testbruger og generer et token
    user_id, token = create_user_with_token(
        "token_test_user",
        "user"
    )

    print("Bruger oprettet!")
    print("Bruger ID:", user_id)
    print("Token:", token)

    # Kontroller det rigtige token
    user = get_user_by_token(token)

    print("\nResultat af tokenkontrol:")
    print(user)

    # Kontroller et forkert token
    invalid_user = get_user_by_token("forkert_token")

    print("\nTest af ugyldigt token:")
    print(invalid_user)


if __name__ == "__main__":
    test_token()
