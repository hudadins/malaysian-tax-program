"""
main.py - Malaysian Tax Input Program (YA 2026)
SQITK 3073 Business Analytics Programming - Individual Project
"""

import pandas as pd

import functions as fn

MAX_LOGIN_ATTEMPTS = 3

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)


def ask_yes_no(prompt):
    """Keep asking until the user answers y or n. Returns True for yes."""
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("  Please answer 'y' or 'n'.")


def register_flow():
    """
    Register a new user (User ID + 12-digit IC).
    Returns the User ID if registration succeeds (the user then goes
    straight to the tax menu), otherwise None.
    """
    print("\n--- REGISTER ---")
    user_id = input("Choose a User ID: ").strip()
    ic_number = input("Enter 12-digit IC number (no dashes): ").strip()
    success, message = fn.register_user(user_id, ic_number)
    print(("  [OK] " if success else "  [ERROR] ") + message)
    if success:
        print("  Your password is the LAST 4 digits of your IC number.")
        print(f"  Welcome, {user_id}. Going to the tax menu...")
        return user_id
    return None


def login_flow():
    """Login with a limited number of attempts. Returns User ID or None."""
    print("\n--- LOGIN ---")
    for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
        user_id = input("User ID: ").strip()
        password = input("Password (last 4 digits of IC): ").strip()
        success, message = fn.authenticate_user(user_id, password)
        if success:
            print(f"  [OK] {message} Welcome, {user_id}.")
            return user_id
        remaining = MAX_LOGIN_ATTEMPTS - attempt
        print(f"  [ERROR] {message} ({remaining} attempt(s) left)")
    print("  Too many failed attempts. Returning to the main menu.")
    return None


def show_data_stages(record_list, record, list_of_dicts, df):
    """Print each stage of the list -> dict -> list of dicts -> DataFrame chain."""
    print("\n--- DATA PROCESSING SEQUENCE ---")
    print("STEP 1  List:")
    print("  ", record_list)
    print("STEP 2  Dictionary (meaningful keys):")
    print("  ", record)
    print("STEP 3  List of dictionaries:")
    print("  ", list_of_dicts)
    print("STEP 4  pandas DataFrame:")
    print(df.to_string(index=False))


def calculation_flow(user_id):
    """Ask for income and relief, calculate, show, and optionally save."""
    print("\n--- NEW TAX CALCULATION (YA {}) ---".format(fn.YEAR_OF_ASSESSMENT))
    annual_income = fn.get_valid_number("Annual income (RM): ")
    total_relief = fn.get_valid_number(
        "Total eligible tax relief (RM, include RM9,000 individual relief if applicable): ")

    if total_relief > annual_income:
        print("  Note: relief is more than income, so chargeable income is set to RM0.00.")

    record_list = fn.build_record_list(user_id, annual_income, total_relief)
    record = fn.record_list_to_dict(record_list)
    list_of_dicts = [record]
    df = fn.records_to_dataframe(list_of_dicts)

    fn.display_result(record)
    show_data_stages(record_list, record, list_of_dicts, df)

    if ask_yes_no("\nSave this record to tax_records.csv? (y/n): "):
        if fn.save_records(list_of_dicts):
            print("  [OK] Record saved.")
        else:
            print("  [ERROR] Record was not saved.")
    else:
        print("  Record not saved.")


def view_records_flow(user_id):
    """Retrieve and display this user's saved records from the CSV."""
    print(f"\n--- SAVED RECORDS FOR {user_id} ---")
    fn.display_records(fn.get_user_records(user_id))


def test_cases_flow():
    """Calculate T01-T05, save them, then retrieve and display from the CSV."""
    print("\n--- TAX CALCULATION TEST CASES (T01-T05) ---")
    records = fn.run_test_cases()
    print(fn.records_to_dataframe(records).to_string(index=False))
    saved = fn.load_records()


def display_tax_relief_guide():
    print("\n" + "=" * 55)
    print("            TAX RELIEF REFERENCE GUIDE")
    print("             YEAR OF ASSESSMENT 2026")
    print("=" * 55)

    print("1. Individual Relief       : RM9,000")
    print("2. Spouse Relief           : RM4,000")
    print("3. Child Relief            : RM2,000 / RM8,000")
    print("4. Medical Expenses        : Up to RM10,000")
    print("5. Lifestyle Relief        : Up to RM2,500")
    print("6. Sports Relief           : Up to RM1,000")
    print("7. Education Fees          : Up to RM7,000")
    print("8. Parents' Medical & Care : Up to RM8,000")

    print("-" * 55)
    print("Note:")
    print("- Child relief depends on age and education status.")
    print("- Other reliefs are subject to eligibility conditions.")
    print("=" * 55)


def user_menu(user_id):
    """Menu shown only after successful login."""
    display_tax_relief_guide()
    while True:
        print(f"\n===== TAX MENU (logged in as {user_id}) =====")
        print("1. New tax calculation")
        print("2. View my saved records")
        print("3. Run test cases T01-T05")
        print("4. Logout")
        choice = input("Choose an option (1-4): ").strip()
        if choice == "1":
            calculation_flow(user_id)
        elif choice == "2":
            view_records_flow(user_id)
        elif choice == "3":
            test_cases_flow()
        elif choice == "4":
            print("  Logged out. Exiting the program.")
            return
        else:
            print("  Invalid choice. Please enter 1, 2, 3 or 4.")


def main():
    """Main menu: register or login (then tax menu; logout exits), or exit."""
    print("=" * 44)
    print("  MALAYSIAN TAX INPUT PROGRAM (YA 2026)")
    print("=" * 44)
    while True:
        print("\n===== MAIN MENU =====")
        print("1. Register")
        print("2. Login")
        print("3. Exit")
        choice = input("Choose an option (1-3): ").strip()
        if choice == "1":
            user_id = register_flow()
            if user_id:                 # registered successfully -> tax menu
                user_menu(user_id)
                print("Goodbye.")       # logout from the tax menu ends the program
                break
        elif choice == "2":
            user_id = login_flow()
            if user_id:
                user_menu(user_id)
                print("Goodbye.")       # logout from the tax menu ends the program
                break
        elif choice == "3":
            print("Goodbye.")
            break
        else:
            print("  Invalid choice. Please enter 1, 2 or 3.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram stopped by user.")