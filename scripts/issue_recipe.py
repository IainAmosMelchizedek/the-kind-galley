"""Convert an owner-authorized issue form into a stable recipe, or ask for details."""

import json
import os
from pathlib import Path
import re
import urllib.request

COLLECTIONS = {"Quiches", "Soups & Stews", "Indian-Inspired", "Bowls", "Beyond the Pot"}
CONFIRMATION = "These ingredients, quantities, and directions describe what I cooked and are complete."


def fields(body):
    """Extract issue form fields as plain text, without evaluating their contents."""
    matches = re.findall(r"^### ([^\n]+)\n+([\s\S]*?)(?=^### |\Z)", body or "", re.MULTILINE)
    return {name.strip(): value.strip() for name, value in matches}


def value(data, name):
    """Return a form field, treating GitHub's unanswered marker as empty."""
    result = data.get(name, "").strip()
    return "" if result == "_No response_" else result


def lines(text):
    """Convert one ingredient or step per line into a list of plain strings."""
    return [re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+)", "", line).strip()
            for line in text.splitlines() if line.strip()]


def make_recipe(data, number):
    """Return recipe data and questions; do not infer missing cooking details."""
    title = value(data, "Recipe title")
    recipe_yield = value(data, "Yield")
    ingredients = lines(value(data, "Ingredients"))
    directions = lines(value(data, "Directions"))
    checked = re.findall(r"^- \[[xX]\] (.+)$", value(data, "Collections"), re.MULTILINE)
    notes = value(data, "Kitchen notes")
    next_time = value(data, "Next time")
    image = value(data, "Photo path")
    image_alt = value(data, "Photo description")
    equipment = value(data, "Equipment")
    questions = []
    if not title:
        questions.append("What is the recipe title?")
    if not ingredients:
        questions.append("What ingredients and quantities did you use?")
    if not directions:
        questions.append("What are the complete, ordered cooking directions?")
    if not checked or any(item not in COLLECTIONS for item in checked):
        questions.append("Which listed collections should contain this recipe?")
    if "Indian-Inspired" in checked and not notes:
        questions.append("What in the kitchen notes supports the Indian-Inspired collection?")
    if image and not image_alt:
        questions.append("What description should accompany the real photo?")
    if image:
        if not re.fullmatch(r"/images/[a-zA-Z0-9/_-]+\.(?:jpg|jpeg|png|webp)", image) or not Path(image.lstrip("/")).is_file():
            questions.append("Which existing real photo under /images/ should be used?")
    confirmation = value(data, "Publication confirmation")
    if f"- [x] {CONFIRMATION}".lower() not in confirmation.lower():
        questions.append("Are the ingredients, quantities, and directions complete and what you actually cooked? Check the publication confirmation.")
    recipe = {"title": title, "permalink": f"/recipes/galley-issue-{number}/", "collections": checked,
              "ingredients": ingredients, "directions": directions}
    if recipe_yield:
        recipe["yield"] = recipe_yield
    for key, item in (("notes", notes), ("next_time", next_time), ("image", image), ("image_alt", image_alt),
                      ("equipment", equipment)):
        if item:
            recipe[key] = item
    return recipe, questions


def comment(number, body):
    """Post a clarification request to the source issue using the workflow token."""
    repo = os.environ["GITHUB_REPOSITORY"]
    token = os.environ["GITHUB_TOKEN"]
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues/{number}/comments",
        data=json.dumps({"body": body}).encode(),
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json", "User-Agent": "The-Kind-Galley"})
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 201:
            raise RuntimeError(f"Issue {number}: comment returned HTTP {response.status}")


def main():
    """Read the event, hold incomplete recipes, and write complete recipe front matter."""
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as file:
        event = json.load(file)
    issue = event["issue"]
    number = issue["number"]
    recipe, questions = make_recipe(fields(issue.get("body")), number)
    if questions:
        comment(number, "Please edit the issue to clarify the following before publication:\n\n" +
                "\n".join(f"- {question}" for question in questions))
        return
    path = Path(f"_recipes/issue-{number}.md")
    # JSON values are valid YAML and prevent issue text from becoming YAML structure.
    content = "---\n" + "\n".join(f"{key}: {json.dumps(item, ensure_ascii=False)}" for key, item in recipe.items()) + "\n---\n"
    path.write_text(content, encoding="utf-8")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"publish=true\nurl=https://iainamosmelchizedek.github.io/the-kind-galley{recipe['permalink']}\n")


if __name__ == "__main__":
    main()
