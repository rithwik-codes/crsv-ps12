import re
import json
import sys

# Temporary shared database
lessons = [
    {
        "id": "L001",
        "source_agent": "agent_a",
        "status": "approved",
        "tags": ["distribution", "negative_distribution"],
        "rule": "Multiply the outside negative by every term inside the brackets.",
        "example": "-2(x-3) = -2x+6"
    },
    {
        "id": "L002",
        "status": "pending",
        "tags": ["negative_distribution"],
        "rule": "A negative times a negative is negative."
    },
    {
        "id": "L003",
        "status": "rejected",
        "tags": ["negative_distribution"],
        "rule": "Ignore negative signs."
    }
]


# Step 1: Identify the topic
def get_topic_tags(question):
    question = question.replace(" ", "")
    question = question.replace("−", "-")

    if re.search(r"-\d*\(", question):
        return ["distribution", "negative_distribution"]

    elif re.search(r"\d+\(", question):
        return ["distribution"]

    return []


# Step 2: Retrieve relevant approved lessons
def retrieve_lessons(tags):
    results = []

    for lesson in lessons:

        if lesson["status"] != "approved":
            continue

        lesson_tags = set(lesson["tags"])

        if lesson_tags and lesson_tags.issubset(set(tags)):
            results.append(lesson)

    return results[:3]


# Step 3: Agent B with memory ON/OFF
def agent_b(question, student_answer, memory_enabled=True):

    tags = get_topic_tags(question)

    retrieved = (
        retrieve_lessons(tags) if memory_enabled else []
    )

    return {
        "agent": "agent_b",
        "question": question,
        "student_answer": student_answer,
        "memory_enabled": memory_enabled,
        "topic_tags": tags,
        "retrieved_lessons": retrieved
    }


# Step 4: Automated testing
def run_tests():

    result = agent_b("-3(2x-5)", "-6x-15", True)
    assert len(result["retrieved_lessons"]) == 1
    assert result["retrieved_lessons"][0]["id"] == "L001"

    result = agent_b("-3(2x-5)", "-6x-15", False)
    assert result["retrieved_lessons"] == []

    result = agent_b("4+5", "9", True)
    assert result["retrieved_lessons"] == []

    result = agent_b("3(x+5)", "3x+15", True)
    assert result["retrieved_lessons"] == []

    print("All 4 tests passed successfully!")


# Run the program
if __name__ == "__main__":

    if "--test" in sys.argv:
        run_tests()

    else:
        question = input("Enter algebra question: ")
        answer = input("Enter student answer: ")
        memory = input("Enable memory? (yes/no): ")

        result = agent_b(
            question,
            answer,
            memory.lower() == "yes"
        )

        from grader import grade_answer

        result["grading"] = grade_answer(
            question,
            answer,
            result["retrieved_lessons"]
            )

        print(json.dumps(result, indent=4))