import math
import re

import pandas as pd

# 1. CONSTANTS

USERS_FILE = "users.csv"
RECORDS_FILE = "tax_records.csv"

YEAR_OF_ASSESSMENT = 2026
REBATE_AMOUNT = 400.00
REBATE_LIMIT = 35_000.00          

TAX_BANDS = [
    (0,         5_000,        0.00),
    (5_000,     20_000,       0.01),
    (20_000,    35_000,       0.03),
    (35_000,    50_000,       0.06),
    (50_000,    70_000,       0.11),
    (70_000,    100_000,      0.19),
    (100_000,   400_000,      0.25),
    (400_000,   600_000,      0.26),
    (600_000,   2_000_000,    0.28),
    (2_000_000, float("inf"), 0.30),
]

USER_COLUMNS = ["User_ID", "IC_Number"]

RECORD_COLUMNS = [
    "User_ID",
    "Test_Case_ID",
    "Year_of_Assessment",
    "Annual_Income",
    "Total_Tax_Relief",
    "Chargeable_Income",
    "Tax_Before_Rebate",
    "Tax_Rebate",
    "Final_Tax_Payable",
]

NOT_A_TEST = "N/A"   

TEST_CASES = [       
    ("T01", 9_000, 9_000),
    ("T02", 40_000, 9_000),
    ("T03", 65_000, 14_000),
    ("T04", 120_000, 18_000),
    ("T05", 83_000, 12_000),
]
TEST_USER_ID = "TEST"


# 2. VALIDATION

def validate_user_id(user_id):
    """Return (is_valid, message). ID: 3-20 chars, letters/digits/_ only."""
    if not isinstance(user_id, str) or not user_id.strip():
        return False, "User ID cannot be empty."
    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", user_id):
        return False, "User ID must be 3-20 characters (letters, digits, underscore only)."
    return True, "Valid User ID."


def validate_ic(ic_number):
    """Return (is_valid, message). IC must be exactly 12 digits (string)."""
    if isinstance(ic_number, str) and "-" in ic_number:
        return False, "Enter the IC number without dashes (12 digits only)."
    if not isinstance(ic_number, str) or not ic_number.isdigit() \
            or not ic_number.isascii():
        return False, "IC number must contain digits only."
    if len(ic_number) != 12:
        return False, "IC number must be exactly 12 digits."
    return True, "Valid IC number."


def get_valid_number(prompt, allow_zero=True):
    while True:
        raw = input(prompt).strip().replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            print("  Invalid input: please enter a number (e.g. 40000).")
            continue
        if not math.isfinite(value):      
            print("  Invalid input: please enter a real number.")
            continue
        if value < 0:
            print("  Invalid input: value cannot be negative.")
            continue
        if value == 0 and not allow_zero:
            print("  Invalid input: value must be greater than zero.")
            continue
        return value


# 3. USER REGISTRATION & AUTHENTICATION  (users.csv)

def load_users(file_path=USERS_FILE):
    try:
        return pd.read_csv(file_path, dtype=str, keep_default_na=False,
                           encoding="utf-8-sig")[USER_COLUMNS]
    except FileNotFoundError:
        return pd.DataFrame(columns=USER_COLUMNS)
    except (pd.errors.EmptyDataError, KeyError):
        print("  Warning: users file is empty or has wrong columns.")
        return pd.DataFrame(columns=USER_COLUMNS)
    except (UnicodeDecodeError, pd.errors.ParserError):
        print("  Error: users file is not valid UTF-8 CSV text. "
              "Re-save it as 'CSV UTF-8'.")
        return pd.DataFrame(columns=USER_COLUMNS)
    except OSError as err:
        print(f"  Error reading users file: {err}")
        return pd.DataFrame(columns=USER_COLUMNS)


def user_exists(user_id, file_path=USERS_FILE):
    users = load_users(file_path)
    return user_id.lower() in users["User_ID"].str.lower().values


def register_user(user_id, ic_number, file_path=USERS_FILE):
    ok, msg = validate_user_id(user_id)
    if not ok:
        return False, msg
    ok, msg = validate_ic(ic_number)
    if not ok:
        return False, msg
    if user_exists(user_id, file_path):
        return False, "User ID already registered. Please choose another."

    users = load_users(file_path)
    new_user = {"User_ID": user_id, "IC_Number": ic_number}
    users = pd.concat([users, pd.DataFrame([new_user])], ignore_index=True)
    try:
        users.to_csv(file_path, index=False)
    except OSError as err:
        return False, f"Could not save user: {err}"
    return True, "Registration successful."


def authenticate_user(user_id, password, file_path=USERS_FILE):
    users = load_users(file_path)
    match = users[users["User_ID"].str.lower() == user_id.strip().lower()]
    if match.empty:
        return False, "Invalid User ID or password."
    stored_ic = match.iloc[0]["IC_Number"]
    if password.strip() == stored_ic[-4:]:
        return True, "Login successful."
    return False, "Invalid User ID or password."


# 4. TAX CALCULATION

def calculate_chargeable_income(annual_income, total_relief):
    return round(max(0.0, annual_income - total_relief), 2)


def calculate_tax_before_rebate(chargeable_income):
    tax = 0.0
    for lower, upper, rate in TAX_BANDS:
        if chargeable_income > lower:
            income_in_band = min(chargeable_income, upper) - lower
            tax += income_in_band * rate
    return round(tax, 2)


def calculate_rebate(chargeable_income, tax_before_rebate):
    if chargeable_income <= REBATE_LIMIT:
        return REBATE_AMOUNT
    return 0.0


def calculate_final_tax(tax_before_rebate, rebate):
    return round(max(0.0, tax_before_rebate - rebate), 2)


def calculate_tax(annual_income, total_relief):
    chargeable = calculate_chargeable_income(annual_income, total_relief)
    tax_before = calculate_tax_before_rebate(chargeable)
    rebate = calculate_rebate(chargeable, tax_before)
    final_tax = calculate_final_tax(tax_before, rebate)
    return {
        "Chargeable_Income": chargeable,
        "Tax_Before_Rebate": tax_before,
        "Tax_Rebate": rebate,
        "Final_Tax_Payable": final_tax,
    }

# 5. DATA STRUCTURES: list -> dictionary -> list of dicts -> DataFrame

def build_record_list(user_id, annual_income, total_relief,
                      test_case_id=NOT_A_TEST):
    result = calculate_tax(annual_income, total_relief)
    return [
        user_id,
        test_case_id,
        YEAR_OF_ASSESSMENT,
        round(annual_income, 2),
        round(total_relief, 2),
        result["Chargeable_Income"],
        result["Tax_Before_Rebate"],
        result["Tax_Rebate"],
        result["Final_Tax_Payable"],
    ]


def record_list_to_dict(record_list):
    if len(record_list) != len(RECORD_COLUMNS):
        raise ValueError("Record list length does not match the column names.")
    return dict(zip(RECORD_COLUMNS, record_list))


def records_to_dataframe(list_of_dicts):
    return pd.DataFrame(list_of_dicts, columns=RECORD_COLUMNS)

# 6. CSV STORAGE & RETRIEVAL  (tax_records.csv)

def load_records(file_path=RECORDS_FILE):
    try:
        df = pd.read_csv(file_path, dtype={"User_ID": str, "Test_Case_ID": str},
                         keep_default_na=False, encoding="utf-8-sig")
        return df[RECORD_COLUMNS]
    except FileNotFoundError:
        return pd.DataFrame(columns=RECORD_COLUMNS)
    except (pd.errors.EmptyDataError, KeyError):
        print("Warning: records file is empty or has wrong columns.")
        return pd.DataFrame(columns=RECORD_COLUMNS)
    except (UnicodeDecodeError, pd.errors.ParserError):
        print("Error: records file is not valid UTF-8 CSV text.")
        return pd.DataFrame(columns=RECORD_COLUMNS)
    except OSError as err:
        print(f"Error reading records file: {err}")
        return pd.DataFrame(columns=RECORD_COLUMNS)


def save_records(list_of_dicts, file_path=RECORDS_FILE):
    new_df = records_to_dataframe(list_of_dicts)
    old_df = load_records(file_path)

    for _, row in new_df.iterrows():
        if row["Test_Case_ID"] != NOT_A_TEST:
            same = (old_df["User_ID"] == row["User_ID"]) & \
                   (old_df["Test_Case_ID"] == row["Test_Case_ID"])
            old_df = old_df[~same]

    combined = pd.concat([old_df, new_df], ignore_index=True)
    try:
        combined.to_csv(file_path, index=False)
        return True
    except OSError as err:          
        print(f"Error saving records:{err}")
        return False


def run_test_cases(file_path=RECORDS_FILE):
    records = []
    for test_id, income, relief in TEST_CASES:
        record_list = build_record_list(TEST_USER_ID, income, relief, test_id)
        records.append(record_list_to_dict(record_list))
    save_records(records, file_path)
    return records


# 7. DISPLAY

def format_rm(value):
    return f"RM{float(value):,.2f}"


def display_result(record):
    print("\n" + "=" * 44)
    print("  TAX CALCULATION RESULT (YA {})".format(record["Year_of_Assessment"]))
    print("=" * 44)
    print(f"  Annual Income      : {format_rm(record['Annual_Income'])}")
    print(f"  Total Tax Relief   : {format_rm(record['Total_Tax_Relief'])}")
    print(f"  Chargeable Income  : {format_rm(record['Chargeable_Income'])}")
    print(f"  Tax Before Rebate  : {format_rm(record['Tax_Before_Rebate'])}")
    print(f"  Tax Rebate         : {format_rm(record['Tax_Rebate'])}")
    print(f"  FINAL TAX PAYABLE  : {format_rm(record['Final_Tax_Payable'])}")
    print("=" * 44)


def display_records(df):
    if df.empty:
        print("\n  No records found.")
        return
    shown = df.copy()
    money_cols = ["Annual_Income", "Total_Tax_Relief", "Chargeable_Income",
                  "Tax_Before_Rebate", "Tax_Rebate", "Final_Tax_Payable"]
    for col in money_cols:
        shown[col] = shown[col].map(format_rm)
    print("\n" + shown.to_string(index=False))


def get_user_records(user_id, file_path=RECORDS_FILE):
    df = load_records(file_path)
    return df[df["User_ID"].str.lower() == user_id.lower()]