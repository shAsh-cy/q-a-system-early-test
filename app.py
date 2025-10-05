from transformers import pipeline  # type: ignore
from database import PolicyDatabase
import os
import PyPDF2 # type: ignore

class PolicyQASystem:
    def __init__(self):
        self.qa_pipeline = pipeline("question-answering", model="deepset/roberta-base-squad2")
        self.db = PolicyDatabase()

    def answer_question(self, context, question):
        result = self.qa_pipeline(question=question, context=context)
        return result['answer']

    def add_policies(self, policies):
        self.db.add_policies(policies)

    def add_policies_from_file(self, file_path):
        self.db.add_policies_from_file(file_path)

    def remove_policy(self, policy_description):
        self.db.remove_policy(policy_description)

    def view_policies(self):
        return self.db.view_policies()

def main():
    qa_system = PolicyQASystem()

    while True:
        print("\nOptions:")
        print("1. Add new policies")
        print("2. Add policies from a file")
        print("3. Ask a question")
        print("4. Remove a policy")
        print("5. View all policies")
        print("6. Exit")
        option = input("Choose an option: ").strip()

        if option == '1':
            print("Enter new policies, each starting with ~ and a description:")
            policies = []
            while True:
                policy = input().strip()
                if not policy:
                    break
                policies.append(policy)
            qa_system.add_policies(policies)
            print("Policies added.")
        elif option == '2':
            file_path = input("Enter the file path: ").strip()
            if os.path.isfile(file_path):
                qa_system.add_policies_from_file(file_path)
                print("Policies added from file.")
            else:
                print("Invalid file path. Please try again.")
        elif option == '3':
            context = "\n".join(qa_system.view_policies())
            question = input("Enter your question: ").strip()
            if not context:
                print("No policies available to search.")
            else:
                answer = qa_system.answer_question(context, question)
                print(f"Answer: {answer}")
        elif option == '4':
            policy_description = input("Enter the policy description or ID to remove: ").strip()
            qa_system.remove_policy(policy_description)
        elif option == '5':
            policies = qa_system.view_policies()
            if not policies:
                print("No policies available.")
            else:
                print("\nExisting Policies:\n")
                for policy in policies:
                    print(policy)
        elif option == '6':
            break
        else:
            print("Invalid choice. Please choose a valid option.")

if __name__ == "__main__":
    main()
