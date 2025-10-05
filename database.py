import sqlite3
from fuzzywuzzy import fuzz, process  # type: ignore
import PyPDF2 # type: ignore

class PolicyDatabase:
    def __init__(self):
        self.conn = sqlite3.connect(':memory:')
        self.create_table()

    def create_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE policies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL
                )
            """)

    def add_policies(self, policies):
        with self.conn:
            existing_policies = self.view_policies(raw=True)
            for policy in policies:
                if policy.startswith('~'):
                    policy = policy[1:].strip()
                    if self.is_duplicate(policy, existing_policies):
                        print(f"Duplicate policy found and skipped: {policy}")
                    else:
                        self.conn.execute("INSERT INTO policies (description) VALUES (?)", (policy,))
            self.adjust_policy_numbers()

    def add_policies_from_file(self, file_path):
        policies = self.extract_policies_from_file(file_path)
        self.add_policies(policies)

    def extract_policies_from_file(self, file_path):
        policies = []
        if file_path.endswith('.pdf'):
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfFileReader(file)
                for page_num in range(reader.numPages):
                    page = reader.getPage(page_num)
                    text = page.extract_text()
                    policies.extend([f"~ {line.strip()}" for line in text.split('\n') if line.strip()])
        else:
            with open(file_path, 'r') as file:
                policies.extend([f"~ {line.strip()}" for line in file if line.strip()])
        return policies

    def is_duplicate(self, new_policy, existing_policies):
        if not existing_policies:
            return False
        match = process.extractOne(new_policy, existing_policies, scorer=fuzz.ratio)
        return match and match[1] >= 90

    def remove_policy(self, policy_identifier):
        with self.conn:
            cur = self.conn.cursor()
            cur.execute("SELECT id, description FROM policies")
            policies = cur.fetchall()

            # Check if the policy_identifier is a number (ID)
            if policy_identifier.isdigit():
                policy_id = int(policy_identifier)
                cur.execute("DELETE FROM policies WHERE id = ?", (policy_id,))
                self.adjust_policy_numbers()
                print(f"Policy with ID {policy_id} removed.")
                return

            # Convert to lowercase for case-insensitive comparison
            policy_identifier_lower = policy_identifier.lower()

            # Remove all policies if requested
            if policy_identifier_lower == "remove all policies":
                self.conn.execute("DELETE FROM policies")
                print("All policies removed.")
                return

            # Remove by partial description match
            descriptions = [policy[1] for policy in policies]
            matches = process.extract(policy_identifier_lower, descriptions, limit=1, scorer=fuzz.partial_ratio)
            if matches and matches[0][1] >= 80:
                match_description = matches[0][0]
                policy_to_remove = [policy for policy in policies if policy[1].lower() == match_description.lower()][0]
                self.conn.execute("DELETE FROM policies WHERE id = ?", (policy_to_remove[0],))
                self.adjust_policy_numbers()
                print(f"Policy removed: {policy_to_remove[1]}")
            else:
                print(f"No matching policy found for description: {policy_identifier}")

    def view_policies(self, raw=False):
        cur = self.conn.cursor()
        cur.execute("SELECT id, description FROM policies ORDER BY id")
        policies = cur.fetchall()
        if raw:
            return [policy[1] for policy in policies]
        return [f"{policy[0]}. ~ {policy[1]}" for policy in policies]

    def adjust_policy_numbers(self):
        with self.conn:
            cur = self.conn.cursor()
            cur.execute("SELECT id, description FROM policies ORDER BY id")
            policies = cur.fetchall()
            self.conn.execute("DELETE FROM policies")
            for index, policy in enumerate(policies, start=1):
                self.conn.execute("INSERT INTO policies (id, description) VALUES (?, ?)", (index, policy[1]))
