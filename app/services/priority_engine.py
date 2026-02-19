def assign_priority(category, text):
    text = text.lower()

    high_keywords = ["urgent", "asap", "deadline", "interview", "due today"]
    medium_keywords = ["meeting", "payment", "bill", "transaction"]

    if category in ["Career", "Finance", "Academic"]:
        return "High"

    for word in high_keywords:
        if word in text:
            return "High"

    for word in medium_keywords:
        if word in text:
            return "Medium"

    return "Low"
