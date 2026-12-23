import random
import math
import datetime

# ==========================================
# SHAKTIKAVACH
# ONLINE HARASSMENT REPORTING SYSTEM
# ==========================================

users = []
complaints = []

admin_username = "admin"
admin_password = "admin123"


# 1. USER REGISTRATION

def register():

    print("\n--- USER REGISTRATION ---")

    username = input("Enter username: ")

    for user in users:
        if user["username"] == username:
            print("Username already exists!")
            return

    name = input("Enter your name: ")
    password = input("Create password: ")

    user = {
        "username": username,
        "name": name,
        "password": password
    }

    users.append(user)

    print("\nRegistration successful!")


# 2. USER LOGIN

def login():

    print("\n--- USER LOGIN ---")

    username = input("Enter username: ")
    password = input("Enter password: ")

    for user in users:

        if user["username"] == username and user["password"] == password:

            print("\nLogin successful!")
            print("Welcome", user["name"])

            return user

    print("\nInvalid username or password!")

    return None


# 3. GENERATE UNIQUE REPORT ID

def generate_id():

    while True:

        report_id = random.randint(10000000, 99999999)

        if not any(c["report_id"] == report_id for c in complaints):

            return report_id


# 4. SUBMIT HARASSMENT COMPLAINT

def submit_complaint(user=None):

    print("\n--- SHAKTIKAVACH REPORT FORM ---")

    if user is None:

        choice = input("Submit anonymously? (yes/no): ")

        if choice.lower() == "yes":
            reporter = "Anonymous"
        else:
            reporter = input("Enter your name: ")

    else:

        choice = input("Submit anonymously? (yes/no): ")

        if choice.lower() == "yes":
            reporter = "Anonymous"
        else:
            reporter = user["name"]

    print("\n--- INCIDENT CATEGORIES ---")

    print("1. Verbal Harassment")
    print("2. Cyber Harassment")
    print("3. Physical Harassment")
    print("4. Workplace/College Harassment")
    print("5. Other")

    category_choice = input("Select category: ")

    categories = {
        "1": "Verbal Harassment",
        "2": "Cyber Harassment",
        "3": "Physical Harassment",
        "4": "Workplace/College Harassment",
        "5": "Other"
    }

    if category_choice not in categories:
        print("Invalid category!")
        return

    category = categories[category_choice]

    date = input("Enter incident date: ")
    location = input("Enter incident location: ")

    description = input("Describe the incident: ")

    evidence = input("Enter evidence file path or type none: ")

    # Generate unique Report ID
    report_id = generate_id()

    # Automatically record submission date
    today = datetime.date.today()

    complaint = {

        "report_id": report_id,
        "reporter": reporter,
        "category": category,
        "date": date,
        "location": location,
        "description": description,
        "evidence": evidence,
        "status": "Pending",
        "submitted_date": today,
        "escalated": False

    }

    complaints.append(complaint)

    # DISPLAY REPORT ID
    print("\n================================")
    print("   COMPLAINT SUBMITTED SUCCESSFULLY")
    print("================================")

    print("Your Report ID is:", report_id)

    print("Reporter:", reporter)
    print("Category:", category)
    print("Status: Pending")

    print("\nIMPORTANT: Save your Report ID!")
    print("You will need it to track your complaint.")


# 5. TRACK COMPLAINT

def track_complaint():

    print("\n--- COMPLAINT TRACKING ---")

    report_id = input("Enter your Report ID: ")

    for complaint in complaints:

        if str(complaint["report_id"]) == report_id:

            print("\n--- COMPLAINT FOUND ---")

            print("Report ID:", complaint["report_id"])
            print("Category:", complaint["category"])
            print("Incident Date:", complaint["date"])
            print("Status:", complaint["status"])
            print("Submitted On:", complaint["submitted_date"])

            if complaint["escalated"]:
                print("Escalation: Yes")

            return

    print("\nComplaint not found!")


# 6. COMPLAINT ESCALATION

def escalate_complaint():

    print("\n--- COMPLAINT ESCALATION ---")

    report_id = input("Enter your Report ID: ")

    for complaint in complaints:

        if str(complaint["report_id"]) == report_id:

            today = datetime.date.today()

            submitted = complaint["submitted_date"]

            days = (today - submitted).days

            print("Days since complaint:", days)

            if complaint["status"] in ["Resolved", "Rejected"]:

                print("Complaint is already closed.")
                return

            elif complaint["escalated"]:

                print("Complaint is already escalated.")
                return

            elif days >= 30:

                complaint["escalated"] = True

                complaint["status"] = "Escalated to Investigation Team"

                print("\nComplaint successfully escalated!")

                print("Your complaint has been flagged for")
                print("Investigation Team review.")

            else:

                remaining = 30 - days

                print("\n30 days have not been completed.")

                print("Remaining days:", remaining)

            return

    print("\nInvalid Report ID!")


# 7. ADMIN LOGIN

def admin_login():

    print("\n--- ADMIN LOGIN ---")

    username = input("Enter admin username: ")
    password = input("Enter admin password: ")

    if username == admin_username and password == admin_password:

        print("\nAdmin login successful!")

        admin_dashboard()

    else:

        print("\nInvalid admin credentials!")


# 8. ADMIN DASHBOARD

def admin_dashboard():

    while True:

        print("\n====== SHAKTIKAVACH ADMIN DASHBOARD ======")

        print("1. View All Complaints")
        print("2. Update Complaint Status")
        print("3. View Complaint Statistics")
        print("4. View Escalated Complaints")
        print("5. Logout")

        choice = input("Enter your choice: ")

        # VIEW COMPLAINTS

        if choice == "1":

            if len(complaints) == 0:
                print("No complaints available.")

            for complaint in complaints:

                print("\n------------------------")

                print("Report ID:", complaint["report_id"])
                print("Reporter:", complaint["reporter"])
                print("Category:", complaint["category"])
                print("Date:", complaint["date"])
                print("Location:", complaint["location"])
                print("Description:", complaint["description"])
                print("Evidence:", complaint["evidence"])
                print("Status:", complaint["status"])
                print("Escalated:", complaint["escalated"])

        # UPDATE STATUS

        elif choice == "2":

            report_id = input("Enter Report ID: ")

            found = False

            for complaint in complaints:

                if str(complaint["report_id"]) == report_id:

                    print("\n1. Pending")
                    print("2. Under Review")
                    print("3. Resolved")
                    print("4. Rejected")

                    status_choice = input("Select status: ")

                    statuses = {
                        "1": "Pending",
                        "2": "Under Review",
                        "3": "Resolved",
                        "4": "Rejected"
                    }

                    if status_choice in statuses:

                        complaint["status"] = statuses[status_choice]

                        print("Complaint status updated!")

                    else:

                        print("Invalid status!")

                    found = True
                    break

            if not found:
                print("Complaint not found!")

        # STATISTICS

        elif choice == "3":

            total = len(complaints)

            pending = 0
            total_length = 0

            for complaint in complaints:

                total_length += len(complaint["description"])

                if complaint["status"] == "Pending":
                    pending += 1

            print("\n--- COMPLAINT STATISTICS ---")

            print("Total Complaints:", total)
            print("Pending Complaints:", pending)

            if total > 0:

                average = math.ceil(total_length / total)

                print("Average Description Length:",
                      average, "characters")

        # ESCALATED COMPLAINTS

        elif choice == "4":

            found = False

            print("\n--- ESCALATED COMPLAINTS ---")

            for complaint in complaints:

                if complaint["escalated"]:

                    print("\nReport ID:", complaint["report_id"])
                    print("Reporter:", complaint["reporter"])
                    print("Category:", complaint["category"])
                    print("Status:", complaint["status"])

                    found = True

            if not found:
                print("No escalated complaints available.")

        # LOGOUT

        elif choice == "5":

            print("Admin logged out!")
            break

        else:

            print("Invalid choice!")


# 9. MAIN MENU

def main():

    while True:

        print("\n======================================")
        print("           SHAKTIKAVACH")
        print("   ONLINE HARASSMENT REPORTING SYSTEM")
        print("======================================")

        print("\n1. User Registration")
        print("2. User Login")
        print("3. Anonymous Complaint")
        print("4. Track Complaint")
        print("5. Escalate Complaint")
        print("6. Admin Login")
        print("7. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":

            register()

        elif choice == "2":

            user = login()

            if user is not None:
                submit_complaint(user)

        elif choice == "3":

            submit_complaint()

        elif choice == "4":

            track_complaint()

        elif choice == "5":

            escalate_complaint()

        elif choice == "6":

            admin_login()

        elif choice == "7":

            print("\nThank you for using SHAKTIKAVACH!")
            break

        else:

            print("\nInvalid choice! Try again.")


# START PROGRAM

if __name__ == "__main__":
    main()