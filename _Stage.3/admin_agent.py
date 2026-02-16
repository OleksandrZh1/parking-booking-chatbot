def send_to_admin(reservation: dict) -> bool:
    """
    Simulates sending a reservation request to a human administrator
    and receiving approval or rejection via console.
    """

    print("\n📩 НОВИЙ ЗАПИТ НА БРОНЮВАННЯ")
    print("-" * 40)
    print(f"Імʼя:   {reservation['name']}")
    print(f"Авто:   {reservation['car']}")
    print(f"Період: {reservation['period']}")
    print("-" * 40)

    while True:
        decision = input("Адміністратор, підтвердити бронювання? (так/ні): ").lower()

        if decision == "так":
            print("✅ Адміністратор ПІДТВЕРДИВ бронювання\n")
            return True

        if decision == "ні":
            print("❌ Адміністратор ВІДХИЛИВ бронювання\n")
            return False

        print("Будь ласка, введіть 'так' або 'ні'.")
